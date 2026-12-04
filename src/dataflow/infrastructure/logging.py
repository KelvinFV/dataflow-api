"""Configuração de logs estruturados sem conteúdo de arquivos ou credenciais."""

import json
import logging
from datetime import UTC, datetime
from typing import Any


class FormatadorJson(logging.Formatter):
    """Formata registros de log como JSON para coleta em stdout ou stderr."""

    def format(self, registro: logging.LogRecord) -> str:
        campos: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(registro.created, tz=UTC).isoformat(),
            "nivel": registro.levelname,
            "registrador": registro.name,
            "mensagem": registro.getMessage(),
        }
        for campo in (
            "import_id",
            "status",
            "rows_seen",
            "accepted_rows",
            "rejected_rows",
            "duplicate",
        ):
            valor = getattr(registro, campo, None)
            if valor is not None:
                campos[campo] = valor
        return json.dumps(campos, ensure_ascii=False, default=str)


def configurar_logging() -> None:
    """Configura uma saída JSON única para os eventos do DataFlow."""
    registrador = logging.getLogger("dataflow")
    registrador.setLevel(logging.INFO)
    registrador.propagate = False
    if not any(manipulador.get_name() == "dataflow_json" for manipulador in registrador.handlers):
        manipulador = logging.StreamHandler()
        manipulador.set_name("dataflow_json")
        manipulador.setFormatter(FormatadorJson())
        registrador.addHandler(manipulador)
