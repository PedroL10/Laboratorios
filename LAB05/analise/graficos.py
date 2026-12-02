"""Gráficos da análise, salvos em PNG para o relatório e a apresentação."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import (  # noqa: E402
    CORES,
    HORARIO_COMERCIAL,
    LIMITE_LENTO_MS,
    NOMES_PERIODOS,
    PASTA_FIGURAS,
)

COR_TEXTO = "#343a40"
COR_GRADE = "#dee2e6"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": COR_GRADE,
    "axes.labelcolor": COR_TEXTO,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": COR_TEXTO,
    "ytick.color": COR_TEXTO,
    "legend.frameon": False,
    "figure.dpi": 150,
})


def _salvar(figura, nome: str):
    PASTA_FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_FIGURAS / nome
    figura.savefig(caminho, bbox_inches="tight", facecolor="white")
    plt.close(figura)
    return caminho


def grafico_cobertura(cobertura: pd.DataFrame):
    figura, eixo = plt.subplots(figsize=(10, 3.6))
    datas = pd.to_datetime(cobertura["data"])
    dias = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
    rotulos = [f"{d:%d/%m}\n{dias[d.weekday()]}" for d in datas]
    x = np.arange(len(cobertura))
    eixo.bar(x, cobertura["comercial"], color=CORES["comercial"], label=NOMES_PERIODOS["comercial"])
    eixo.bar(x, cobertura["fora_comercial"], bottom=cobertura["comercial"],
             color=CORES["fora_comercial"], label=NOMES_PERIODOS["fora_comercial"])
    for i, util in enumerate(cobertura["dia_util"]):
        if not util:
            eixo.axvspan(i - 0.5, i + 0.5, color="#f1f3f5", zorder=0)
    eixo.set_xticks(x, rotulos, fontsize=9)
    eixo.set_ylabel("Rodadas no dia")
    eixo.set_title("Rodadas coletadas por dia (fundo cinza: fim de semana)", pad=28)
    eixo.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, fontsize=10)
    eixo.grid(axis="y", color=COR_GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    return _salvar(figura, "cobertura.png")


def grafico_perfil_horario(rodadas: pd.DataFrame):
    figura, eixo = plt.subplots(figsize=(10, 4.2))
    eixo.axvspan(HORARIO_COMERCIAL[0] - 0.5, HORARIO_COMERCIAL[1] - 0.5, color="#fff4e6", zorder=0,
                 label="Horário comercial (09h–18h)")
    rng = np.random.default_rng(0)  # só para espalhar os pontos na horizontal
    for periodo, grupo in rodadas.groupby("periodo"):
        eixo.scatter(grupo["hora"] + rng.uniform(-0.18, 0.18, len(grupo)), grupo["mediana_ms"],
                     s=28, alpha=0.7, color=CORES[periodo], linewidths=0, zorder=3,
                     label=f"Rodada: {NOMES_PERIODOS[periodo].lower()}")
    mediana = rodadas.groupby("hora")["mediana_ms"].median()
    eixo.plot(mediana.index, mediana.values, color=COR_TEXTO, linewidth=1.5, alpha=0.7,
              label="Mediana da hora", zorder=2)
    eixo.set_xticks(range(0, 24, 2), [f"{h:02d}h" for h in range(0, 24, 2)])
    eixo.set_xlim(-0.6, 23.6)
    eixo.set_ylim(bottom=0)
    eixo.set_xlabel("Hora do dia (Brasília)")
    eixo.set_ylabel("Mediana da rodada (ms)")
    eixo.set_title("Latência ao longo do dia, em dias úteis (cada ponto é uma rodada)", pad=28)
    eixo.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=4, fontsize=9)
    eixo.grid(axis="y", color=COR_GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    return _salvar(figura, "perfil_horario.png")


def grafico_ecdf(requisicoes: pd.DataFrame):
    figura, eixo = plt.subplots(figsize=(10, 4.2))
    for periodo in ("comercial", "fora_comercial"):
        lat = np.sort(requisicoes.loc[(requisicoes["periodo"] == periodo) & requisicoes["sucesso"],
                                      "latencia_ms"].to_numpy())
        if not len(lat):
            continue
        y = np.arange(1, len(lat) + 1) / len(lat)
        eixo.step(lat, y, where="post", color=CORES[periodo], linewidth=2,
                  label=f"{NOMES_PERIODOS[periodo]} (n = {len(lat)})")
    eixo.axhline(0.5, color="#adb5bd", linestyle=":", linewidth=1)
    eixo.axhline(0.95, color="#adb5bd", linestyle=":", linewidth=1)
    eixo.text(eixo.get_xlim()[1], 0.5, " mediana", va="center", fontsize=9, color="#868e96")
    eixo.text(eixo.get_xlim()[1], 0.95, " p95", va="center", fontsize=9, color="#868e96")
    eixo.axvline(LIMITE_LENTO_MS, color="#868e96", linestyle="--", linewidth=1)
    eixo.text(LIMITE_LENTO_MS, 0.04, " 1 s", fontsize=9, color="#868e96")
    eixo.set_xlabel("Latência da requisição (ms)")
    eixo.set_ylabel("Proporção acumulada")
    eixo.set_title("Distribuição da latência por período, em dias úteis")
    eixo.legend(loc="lower right")
    eixo.grid(color=COR_GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    return _salvar(figura, "ecdf.png")


def grafico_serie_temporal(rodadas: pd.DataFrame, rodadas_todas: pd.DataFrame):
    figura, eixo = plt.subplots(figsize=(10, 3.8))
    for periodo, grupo in rodadas_todas.groupby("periodo"):
        eixo.scatter(grupo["momento"], grupo["mediana_ms"], s=14, alpha=0.6, color=CORES[periodo],
                     linewidths=0, label=NOMES_PERIODOS[periodo])
    eixo.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    eixo.xaxis.set_major_locator(mdates.DayLocator())
    eixo.set_ylim(bottom=0)
    eixo.set_ylabel("Mediana da rodada (ms)")
    eixo.set_title("Latência ao longo da coleta (todas as rodadas, incluindo fins de semana)", pad=28)
    eixo.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, fontsize=10)
    eixo.grid(axis="y", color=COR_GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    return _salvar(figura, "serie_temporal.png")


def gerar_graficos(dados, requisicoes, rodadas, cobertura):
    todas = (
        dados[(dados["origem"] == "github-actions") & dados["sucesso"]]
        .groupby("rodada")
        .agg(periodo=("periodo", "first"), mediana_ms=("latencia_ms", "median"))
        .reset_index()
    )
    todas["momento"] = pd.to_datetime(todas["rodada"].str.slice(0, 19))
    return {
        "cobertura": grafico_cobertura(cobertura),
        "perfil_horario": grafico_perfil_horario(rodadas),
        "ecdf": grafico_ecdf(requisicoes),
        "serie_temporal": grafico_serie_temporal(rodadas, todas),
    }
