"""Leitura de CSV e validação por linha dos dados de vendas."""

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
    """Exceção para arquivos CSV que não podem ser interpretados como vendas."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.code = codigo


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Um problema de validação associado a uma linha física do CSV."""

    row_number: int | None
    field: str | None
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class SalesCsvReport:
    """Registros validados e problemas por linha encontrados no CSV."""

    lines: tuple[SalesLine, ...]
    issues: tuple[ValidationIssue, ...]
    rows_seen: int
    rejected_rows: int

    @property
    def linhas_aceitas(self) -> int:
        return len(self.lines)


def ler_csv_vendas(conteudo: bytes) -> SalesCsvReport:
    """Decodifica e valida um CSV de vendas UTF-8 separado por vírgulas.

    Linhas vazias são ignoradas. Um arquivo estruturalmente inválido gera
    SalesCsvError; erros nos dados são reportados e as linhas válidas são mantidas.
    """
    try:
        text = conteudo.decode("utf-8-sig")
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
            line = _interpretar_linha(normalized, row_number, row_issues)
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


def _interpretar_linha(
    valores: dict[str, str], numero_linha: int, problemas: list[ValidationIssue]
) -> SalesLine | None:
    for field in ("sale_id", "order_id", "occurred_at", "product_id", "product_name", "category"):
        if not valores[field]:
            problemas.append(
                ValidationIssue(numero_linha, field, "required", f"O campo {field} é obrigatório.")
            )
        elif field in MAX_FIELD_LENGTHS and len(valores[field]) > MAX_FIELD_LENGTHS[field]:
            problemas.append(
                ValidationIssue(
                    numero_linha,
                    field,
                    "too_long",
                    f"O campo {field} deve ter no máximo {MAX_FIELD_LENGTHS[field]} caracteres.",
                )
            )

    occurred_at: datetime | None = None
    if valores["occurred_at"]:
        try:
            occurred_at = datetime.fromisoformat(valores["occurred_at"])
            if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
                raise ValueError("timestamp without timezone")
        except ValueError:
            problemas.append(
                ValidationIssue(
                    numero_linha,
                    "occurred_at",
                    "invalid_datetime",
                    "Use data e hora ISO 8601 com fuso horário, por exemplo "
                    "2026-01-15T10:30:00-03:00.",
                )
            )

    quantity = _interpretar_decimal_positivo(
        valores["quantity"], "quantity", numero_linha, problemas
    )
    unit_price = _interpretar_decimal_positivo(
        valores["unit_price"], "unit_price", numero_linha, problemas
    )

    if problemas or occurred_at is None or quantity is None or unit_price is None:
        return None

    return SalesLine(
        row_number=numero_linha,
        sale_id=valores["sale_id"],
        order_id=valores["order_id"],
        occurred_at=occurred_at,
        product_id=valores["product_id"],
        product_name=valores["product_name"],
        category=valores["category"],
        quantity=quantity,
        unit_price=unit_price,
    )


def _interpretar_decimal_positivo(
    valor_bruto: str, campo: str, numero_linha: int, problemas: list[ValidationIssue]
) -> Decimal | None:
    if not valor_bruto:
        problemas.append(
            ValidationIssue(numero_linha, campo, "required", f"O campo {campo} é obrigatório.")
        )
        return None

    try:
        parsed = Decimal(valor_bruto)
    except InvalidOperation:
        problemas.append(
            ValidationIssue(
                numero_linha, campo, "invalid_number", f"O campo {campo} deve ser numérico."
            )
        )
        return None

    if not parsed.is_finite() or parsed <= 0:
        problemas.append(
            ValidationIssue(
                numero_linha,
                campo,
                "out_of_range",
                f"O campo {campo} deve ser um número finito maior que zero.",
            )
        )
        return None

    return parsed
