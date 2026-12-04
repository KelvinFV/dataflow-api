import json
import logging

from dataflow.infrastructure.logging import FormatadorJson


def teste_formata_log_da_importacao_com_identificador_e_sem_dados_do_arquivo() -> None:
    registro = logging.LogRecord(
        name="dataflow.importacao",
        level=logging.INFO,
        pathname="processamento_importacao.py",
        lineno=1,
        msg="importacao_processada",
        args=(),
        exc_info=None,
    )
    registro.import_id = "00000000-0000-0000-0000-000000000001"
    registro.status = "COMPLETED"
    registro.rows_seen = 5
    registro.accepted_rows = 5
    registro.rejected_rows = 0
    registro.duplicate = False

    dados = json.loads(FormatadorJson().format(registro))

    assert dados["mensagem"] == "importacao_processada"
    assert dados["import_id"] == "00000000-0000-0000-0000-000000000001"
    assert dados["status"] == "COMPLETED"
    assert dados["rows_seen"] == 5
    assert dados["accepted_rows"] == 5
    assert dados["rejected_rows"] == 0
    assert dados["duplicate"] is False
    assert "filename" not in dados
    assert "content" not in dados
