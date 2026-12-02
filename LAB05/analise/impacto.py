"""Tradução do resultado para quem consome a API (seção 5 do enunciado)."""

import math

import pandas as pd

# Números públicos levantados em 19/11/2026 (docs/evidencias_criterios.md).
DOWNLOADS_PYTHON_BCB_MES = 78_019
DOWNLOADS_PYPI_MES = 82_232  # python-bcb + sgs
DOWNLOADS_CRAN_ANO = 23_529  # rbcb + GetBCBData

# Cenário de uso típico: um sistema que atualiza uma cotação uma vez por minuto.
CONSULTAS_POR_HORA = 60
HORAS_COMERCIAIS_POR_DIA = 9
DIAS_UTEIS_POR_MES = 21


def calcular_impacto(principal: dict, descritiva: pd.DataFrame, mediana_piloto_ms: float) -> dict:
    diferenca = principal["diferenca_ms"]
    consultas_dia = CONSULTAS_POR_HORA * HORAS_COMERCIAIS_POR_DIA
    por_periodo = descritiva.set_index("periodo")
    acima_com = por_periodo.loc["comercial", "acima_1s"]
    acima_fora = por_periodo.loc["fora_comercial", "acima_1s"]
    return {
        "consultas_por_dia": consultas_dia,
        "segundos_extras_por_dia": diferenca * consultas_dia / 1000 if not math.isnan(diferenca) else math.nan,
        "minutos_extras_por_mes": diferenca * consultas_dia * DIAS_UTEIS_POR_MES / 60_000
        if not math.isnan(diferenca) else math.nan,
        "acima_1s_por_mil_comercial": acima_com * 1000,
        "acima_1s_por_mil_fora": acima_fora * 1000,
        "mediana_piloto_ms": mediana_piloto_ms,
        "mediana_nuvem_ms": float(por_periodo["mediana_ms"].median()),
        "downloads_python_bcb_mes": DOWNLOADS_PYTHON_BCB_MES,
        "downloads_pypi_mes": DOWNLOADS_PYPI_MES,
        "downloads_cran_ano": DOWNLOADS_CRAN_ANO,
    }
