"""CSV reader and row-level validation for sales data."""

import csv
import io
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from dataflow.domain.linha_venda import SalesLine

REQUIRED_COLUMNS = (
    "sale_id",
    "order_id",
    "occurred_at",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
)
MAX_FIELD_LENGTHS = {
    "sale_id": 128,
    "order_id": 128,
    "product_id": 128,
    "product_name": 255,
    "category": 255,
}


class SalesCsvError(ValueError):
    """Raised when the CSV cannot be interpreted as a sales file."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """One validation issue associated with a physical CSV row."""

    row_number: int | None
    field: str | None
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class SalesCsvReport:
    """Validated records and row-level issues from a CSV upload."""

    lines: tuple[SalesLine, ...]
    issues: tuple[ValidationIssue, ...]
    rows_seen: int
    rejected_rows: int

    @property
    def accepted_rows(self) -> int:
        return len(self.lines)


def read_sales_csv(content: bytes) -> SalesCsvReport:
    """Decode and validate a UTF-8, comma-separated sales CSV.

    Blank rows are ignored. A structurally invalid file raises SalesCsvError;
    invalid data rows are reported while valid rows remain available.
    """
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise SalesCsvError("invalid_encoding", "O arquivo deve usar UTF-8.") from error

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        raw_headers = next(reader)
    except StopIteration as error:
        raise SalesCsvError("empty_file", "O arquivo CSV está vazio.") from error
    except csv.Error as error:
        raise SalesCsvError("malformed_csv", "Não foi possível ler o cabeçalho CSV.") from error

    headers = [header.strip() for header in raw_headers]
    if not headers or all(not header for header in headers):
        raise SalesCsvError("missing_header", "O arquivo deve conter um cabeçalho.")
    if len(headers) != len(set(headers)):
        raise SalesCsvError("duplicate_column", "O cabeçalho contém colunas duplicadas.")

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(headers))
    extra_columns = sorted(set(headers) - set(REQUIRED_COLUMNS))
    if missing_columns or extra_columns:
        details: list[str] = []
        if missing_columns:
            details.append(f"colunas obrigatórias ausentes: {', '.join(missing_columns)}")
        if extra_columns:
            details.append(f"colunas não reconhecidas: {', '.join(extra_columns)}")
        raise SalesCsvError("invalid_header", "; ".join(details))

    positions = {name: headers.index(name) for name in REQUIRED_COLUMNS}
    lines: list[SalesLine] = []
    issues: list[ValidationIssue] = []
    seen_sale_ids: set[str] = set()
    rows_seen = 0
    rejected_rows = 0

    try:
        for values in reader:
            row_number = reader.line_num
            if not values or all(not value.strip() for value in values):
                continue

            rows_seen += 1
            row_issues: list[ValidationIssue] = []
            if len(values) > len(headers):
                issues.append(
                    ValidationIssue(
                        row_number,
                        None,
                        "too_many_values",
                        "A linha contém mais valores que o número de colunas do cabeçalho.",
                    )
                )
                rejected_rows += 1
                continue

            normalized = {
                name: (values[index].strip() if index < len(values) else "")
                for name, index in positions.items()
            }
            line = _parse_line(normalized, row_number, row_issues)
            if line is not None and line.sale_id in seen_sale_ids:
                row_issues.append(
                    ValidationIssue(
                        row_number,
                        "sale_id",
                        "duplicate_sale_id",
                        f"O sale_id '{line.sale_id}' já apareceu em uma linha válida anterior.",
                    )
                )

            if row_issues:
                issues.extend(row_issues)
                rejected_rows += 1
                continue

            assert line is not None
            seen_sale_ids.add(line.sale_id)
            lines.append(line)
    except csv.Error as error:
        raise SalesCsvError(
            "malformed_csv",
            f"CSV malformado próximo à linha {reader.line_num}.",
        ) from error

    return SalesCsvReport(
        lines=tuple(lines),
        issues=tuple(issues),
        rows_seen=rows_seen,
        rejected_rows=rejected_rows,
    )


def _parse_line(
    values: dict[str, str], row_number: int, issues: list[ValidationIssue]
) -> SalesLine | None:
    for field in ("sale_id", "order_id", "occurred_at", "product_id", "product_name", "category"):
        if not values[field]:
            issues.append(
                ValidationIssue(row_number, field, "required", f"O campo {field} é obrigatório.")
            )
        elif field in MAX_FIELD_LENGTHS and len(values[field]) > MAX_FIELD_LENGTHS[field]:
            issues.append(
                ValidationIssue(
                    row_number,
                    field,
                    "too_long",
                    f"O campo {field} deve ter no máximo {MAX_FIELD_LENGTHS[field]} caracteres.",
                )
            )

    occurred_at: datetime | None = None
    if values["occurred_at"]:
        try:
            occurred_at = datetime.fromisoformat(values["occurred_at"])
            if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
                raise ValueError("timestamp without timezone")
        except ValueError:
            issues.append(
                ValidationIssue(
                    row_number,
                    "occurred_at",
                    "invalid_datetime",
                    "Use data e hora ISO 8601 com fuso horário, por exemplo 2026-01-15T10:30:00-03:00.",
                )
            )

    quantity = _parse_positive_decimal(values["quantity"], "quantity", row_number, issues)
    unit_price = _parse_positive_decimal(values["unit_price"], "unit_price", row_number, issues)

    if issues or occurred_at is None or quantity is None or unit_price is None:
        return None

    return SalesLine(
        row_number=row_number,
        sale_id=values["sale_id"],
        order_id=values["order_id"],
        occurred_at=occurred_at,
        product_id=values["product_id"],
        product_name=values["product_name"],
        category=values["category"],
        quantity=quantity,
        unit_price=unit_price,
    )


def _parse_positive_decimal(
    raw_value: str, field: str, row_number: int, issues: list[ValidationIssue]
) -> Decimal | None:
    if not raw_value:
        issues.append(ValidationIssue(row_number, field, "required", f"O campo {field} é obrigatório."))
        return None

    try:
        parsed = Decimal(raw_value)
    except InvalidOperation:
        issues.append(
            ValidationIssue(row_number, field, "invalid_number", f"O campo {field} deve ser numérico.")
        )
        return None

    if not parsed.is_finite() or parsed <= 0:
        issues.append(
            ValidationIssue(
                row_number,
                field,
                "out_of_range",
                f"O campo {field} deve ser um número finito maior que zero.",
            )
        )
        return None

    return parsed
