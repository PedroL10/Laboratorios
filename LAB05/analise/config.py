"""Parâmetros da análise do LAB05. Todo número aleatório vem de criar_rng()."""

import datetime as dt
import pathlib

import numpy as np

SEMENTE = 42
ALFA = 0.05
N_BOOTSTRAP = 2_000
N_PERMUTACOES = 2_000
MIN_REQUISICOES_POR_RODADA = 3
LIMITE_LENTO_MS = 1_000  # 1 s: limite em que o usuário deixa de sentir a resposta como fluida
DATA_FIM_COLETA = dt.date(2026, 12, 3)
MIN_RODADAS_POR_PERIODO = 30  # abaixo disso, o resultado é marcado como parcial

HORARIO_COMERCIAL = (9, 18)  # 09h00 até 17h59
HORARIO_COMERCIAL_AMPLO = (8, 19)  # análise de sensibilidade do corte
HORAS_PTAX = (12, 13)  # rodadas das 12h e 13h, perto da divulgação da PTAX
FERIADOS_NACIONAIS = {
    dt.date(2026, 11, 2),
    dt.date(2026, 11, 15),
    dt.date(2026, 11, 20),
    dt.date(2026, 12, 25),
    dt.date(2027, 1, 1),
}

PASTA = pathlib.Path(__file__).resolve().parent.parent
ARQUIVO_COLETA = PASTA / "dados" / "coleta.csv"
ARQUIVO_PILOTO = PASTA / "dados" / "coleta_piloto.csv"
PASTA_RESULTADOS = PASTA / "resultados"
PASTA_FIGURAS = PASTA_RESULTADOS / "figuras"
PASTA_ENTREGAS = PASTA / "entregas"

CORES = {"comercial": "#d9480f", "fora_comercial": "#1c7ed6"}
NOMES_PERIODOS = {"comercial": "Horário comercial", "fora_comercial": "Fora do horário comercial"}


def criar_rng() -> np.random.Generator:
    return np.random.default_rng(SEMENTE)
