"""Estatística descritiva, testes e tamanho do efeito (docs/plano_analise.md)."""

import math

import numpy as np
import pandas as pd
from scipy import stats

from .config import (
    ALFA,
    HORARIO_COMERCIAL_AMPLO,
    HORAS_PTAX,
    LIMITE_LENTO_MS,
    N_BOOTSTRAP,
    N_PERMUTACOES,
)

PERIODOS = ("comercial", "fora_comercial")


def _mediana_por_periodo(rodadas: pd.DataFrame) -> tuple[float, float]:
    com = rodadas.loc[rodadas["periodo"] == "comercial", "mediana_ms"]
    fora = rodadas.loc[rodadas["periodo"] == "fora_comercial", "mediana_ms"]
    if com.empty or fora.empty:
        return math.nan, math.nan
    return float(com.median()), float(fora.median())


def descrever_periodos(requisicoes: pd.DataFrame, rodadas: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for periodo in PERIODOS:
        req = requisicoes[requisicoes["periodo"] == periodo]
        ok = req.loc[req["sucesso"], "latencia_ms"]
        rod = rodadas.loc[rodadas["periodo"] == periodo, "mediana_ms"]
        linhas.append(
            {
                "periodo": periodo,
                "rodadas": len(rod),
                "requisicoes": len(req),
                "taxa_sucesso": req["sucesso"].mean() if len(req) else math.nan,
                "minimo_ms": ok.min(),
                "p25_ms": ok.quantile(0.25),
                "mediana_ms": ok.median(),
                "media_ms": ok.mean(),
                "p75_ms": ok.quantile(0.75),
                "p95_ms": ok.quantile(0.95),
                "maximo_ms": ok.max(),
                "acima_1s": (ok > LIMITE_LENTO_MS).mean() if len(ok) else math.nan,
                "mediana_das_rodadas_ms": rod.median(),
            }
        )
    return pd.DataFrame(linhas)


def perfil_horario(rodadas: pd.DataFrame) -> pd.DataFrame:
    perfil = (
        rodadas.groupby("hora")["mediana_ms"]
        .agg(rodadas="size", mediana_ms="median", p25_ms=lambda s: s.quantile(0.25),
             p75_ms=lambda s: s.quantile(0.75))
        .reindex(range(24))
        .reset_index()
    )
    perfil["rodadas"] = perfil["rodadas"].fillna(0).astype(int)
    return perfil


def cobertura(dados: pd.DataFrame) -> pd.DataFrame:
    nuvem = dados[dados["origem"] == "github-actions"]
    por_dia = nuvem.groupby(["data", "periodo"])["rodada"].nunique().unstack(fill_value=0)
    for periodo in PERIODOS:
        if periodo not in por_dia:
            por_dia[periodo] = 0
    por_dia = por_dia[list(PERIODOS)].reset_index()
    por_dia["dia_util"] = por_dia["data"].map(lambda d: d.weekday() < 5)
    return por_dia


def _bootstrap_por_dia(tabela: pd.DataFrame, funcao, rng: np.random.Generator) -> tuple[float, float]:
    """IC de 95% sorteando dias inteiros com reposição (respeita a dependência no dia)."""
    grupos = {dia: g for dia, g in tabela.groupby("data")}
    dias = list(grupos)
    if len(dias) < 2:
        return math.nan, math.nan
    valores = []
    for _ in range(N_BOOTSTRAP):
        sorteio = rng.choice(len(dias), size=len(dias), replace=True)
        amostra = pd.concat([grupos[dias[i]] for i in sorteio], ignore_index=True)
        valor = funcao(amostra)
        if not math.isnan(valor):
            valores.append(valor)
    if len(valores) < N_BOOTSTRAP / 2:
        return math.nan, math.nan
    return float(np.percentile(valores, 2.5)), float(np.percentile(valores, 97.5))


def _razao(rodadas: pd.DataFrame) -> float:
    com, fora = _mediana_por_periodo(rodadas)
    return com / fora


def _diferenca(rodadas: pd.DataFrame) -> float:
    com, fora = _mediana_por_periodo(rodadas)
    return com - fora


def _p95(requisicoes: pd.DataFrame, periodo: str) -> float:
    lat = requisicoes.loc[(requisicoes["periodo"] == periodo) & requisicoes["sucesso"], "latencia_ms"]
    return float(lat.quantile(0.95)) if len(lat) else math.nan


def _diferenca_p95(requisicoes: pd.DataFrame) -> float:
    return _p95(requisicoes, "comercial") - _p95(requisicoes, "fora_comercial")


def mann_whitney(rodadas: pd.DataFrame) -> dict:
    com = rodadas.loc[rodadas["periodo"] == "comercial", "mediana_ms"].to_numpy()
    fora = rodadas.loc[rodadas["periodo"] == "fora_comercial", "mediana_ms"].to_numpy()
    if len(com) < 2 or len(fora) < 2:
        return {"n_comercial": len(com), "n_fora": len(fora), "u": math.nan, "p_valor": math.nan,
                "prob_superioridade": math.nan, "r_rank_biserial": math.nan}
    teste = stats.mannwhitneyu(com, fora, alternative="two-sided")
    prob = teste.statistic / (len(com) * len(fora))
    return {
        "n_comercial": len(com),
        "n_fora": len(fora),
        "u": float(teste.statistic),
        "p_valor": float(teste.pvalue),
        "prob_superioridade": float(prob),
        "r_rank_biserial": float(2 * prob - 1),
    }


def welch_log(rodadas: pd.DataFrame) -> dict:
    com = np.log(rodadas.loc[rodadas["periodo"] == "comercial", "mediana_ms"].to_numpy())
    fora = np.log(rodadas.loc[rodadas["periodo"] == "fora_comercial", "mediana_ms"].to_numpy())
    if len(com) < 2 or len(fora) < 2:
        return {"t": math.nan, "p_valor": math.nan, "razao_medias_geometricas": math.nan}
    teste = stats.ttest_ind(com, fora, equal_var=False)
    return {
        "t": float(teste.statistic),
        "p_valor": float(teste.pvalue),
        "razao_medias_geometricas": float(math.exp(com.mean() - fora.mean())),
    }


def efeito_minimo_detectavel(rodadas: pd.DataFrame, poder: float = 0.8) -> float:
    """Razão mínima detectável com o poder pedido, pela aproximação normal no log."""
    com = np.log(rodadas.loc[rodadas["periodo"] == "comercial", "mediana_ms"])
    fora = np.log(rodadas.loc[rodadas["periodo"] == "fora_comercial", "mediana_ms"])
    if len(com) < 2 or len(fora) < 2:
        return math.nan
    desvio = math.sqrt(((len(com) - 1) * com.var() + (len(fora) - 1) * fora.var())
                       / (len(com) + len(fora) - 2))
    z = stats.norm.ppf(1 - ALFA / 2) + stats.norm.ppf(poder)
    return math.exp(z * desvio * math.sqrt(1 / len(com) + 1 / len(fora)))


def permutacao_p95(requisicoes: pd.DataFrame, rng: np.random.Generator) -> float:
    """p-valor bicaudal da diferença de p95, permutando o período entre as rodadas."""
    ok = requisicoes[requisicoes["sucesso"]]
    rotulos = ok.groupby("rodada")["periodo"].first()
    if rotulos.nunique() < 2:
        return math.nan
    indice = ok["rodada"].map({r: i for i, r in enumerate(rotulos.index)}).to_numpy()
    lat = ok["latencia_ms"].to_numpy()
    eh_com = (rotulos == "comercial").to_numpy()
    observada = abs(np.percentile(lat[eh_com[indice]], 95) - np.percentile(lat[~eh_com[indice]], 95))
    extremos = 0
    for _ in range(N_PERMUTACOES):
        perm = rng.permutation(eh_com)[indice]
        if perm.all() or not perm.any():
            continue
        diferenca = abs(np.percentile(lat[perm], 95) - np.percentile(lat[~perm], 95))
        extremos += diferenca >= observada
    return (extremos + 1) / (N_PERMUTACOES + 1)


def fisher_sucesso(requisicoes: pd.DataFrame) -> dict:
    tabela = []
    for periodo in PERIODOS:
        req = requisicoes[requisicoes["periodo"] == periodo]
        tabela.append([int(req["sucesso"].sum()), int((~req["sucesso"]).sum())])
    falhas = tabela[0][1] + tabela[1][1]
    if falhas < 5:
        return {"falhas": falhas, "p_valor": math.nan, "testado": False}
    return {"falhas": falhas, "p_valor": float(stats.fisher_exact(tabela).pvalue), "testado": True}


def holm(p_valores: dict) -> dict:
    validos = sorted(((p, nome) for nome, p in p_valores.items() if not math.isnan(p)))
    m = len(validos)
    ajustados, maximo = {}, 0.0
    for i, (p, nome) in enumerate(validos):
        maximo = max(maximo, min(1.0, (m - i) * p))
        ajustados[nome] = maximo
    return {nome: ajustados.get(nome, math.nan) for nome in p_valores}


def wilcoxon_por_dia(rodadas: pd.DataFrame) -> dict:
    por_dia = rodadas.groupby(["data", "periodo"])["mediana_ms"].median().unstack()
    if not set(PERIODOS) <= set(por_dia.columns):
        return {"dias_pareados": 0, "p_valor": math.nan, "razao": math.nan}
    pares = por_dia[list(PERIODOS)].dropna()
    n = len(pares)
    if n < 5:
        return {"dias_pareados": n, "p_valor": math.nan,
                "razao": float((pares["comercial"] / pares["fora_comercial"]).median()) if n else math.nan}
    teste = stats.wilcoxon(pares["comercial"], pares["fora_comercial"])
    return {"dias_pareados": n, "p_valor": float(teste.pvalue),
            "razao": float((pares["comercial"] / pares["fora_comercial"]).median())}


def sensibilidades(rodadas: pd.DataFrame, requisicoes: pd.DataFrame) -> pd.DataFrame:
    dias_com_falha = set(requisicoes.loc[~requisicoes["sucesso"], "data"])
    amplo = rodadas.copy()
    amplo["periodo"] = np.where(
        amplo["hora"].between(HORARIO_COMERCIAL_AMPLO[0], HORARIO_COMERCIAL_AMPLO[1] - 1),
        "comercial", "fora_comercial")
    cenarios = {
        "Principal (todas as rodadas de dias úteis)": rodadas,
        f"Sem as rodadas das {HORAS_PTAX[0]}h e {HORAS_PTAX[1]}h (PTAX)": rodadas[~rodadas["hora"].isin(HORAS_PTAX)],
        "Sem os dias com alguma falha": rodadas[~rodadas["data"].isin(dias_com_falha)],
        f"Horário comercial de {HORARIO_COMERCIAL_AMPLO[0]:02d}h a {HORARIO_COMERCIAL_AMPLO[1]:02d}h": amplo,
    }
    linhas = []
    for nome, tabela in cenarios.items():
        mw = mann_whitney(tabela)
        com, fora = _mediana_por_periodo(tabela)
        linhas.append({"cenario": nome, "teste": "Mann-Whitney (rodadas)",
                       "n_comercial": mw["n_comercial"], "n_fora": mw["n_fora"],
                       "razao_medianas": com / fora if fora else math.nan, "p_valor": mw["p_valor"]})
    pareado = wilcoxon_por_dia(rodadas)
    linhas.append({"cenario": "Um valor por dia e período", "teste": "Wilcoxon pareado por dia",
                   "n_comercial": pareado["dias_pareados"], "n_fora": pareado["dias_pareados"],
                   "razao_medianas": pareado["razao"], "p_valor": pareado["p_valor"]})
    return pd.DataFrame(linhas)


def analisar(requisicoes: pd.DataFrame, rodadas: pd.DataFrame, rng: np.random.Generator) -> dict:
    com, fora = _mediana_por_periodo(rodadas)
    principal = mann_whitney(rodadas)
    principal.update({
        "mediana_comercial_ms": com,
        "mediana_fora_ms": fora,
        "razao_medianas": com / fora if fora else math.nan,
        "diferenca_ms": com - fora,
    })
    principal["razao_ic"] = _bootstrap_por_dia(rodadas, _razao, rng)
    principal["diferenca_ic"] = _bootstrap_por_dia(rodadas, _diferenca, rng)
    principal["rejeita_h0"] = bool(principal["p_valor"] < ALFA) if not math.isnan(principal["p_valor"]) else False
    principal["efeito_minimo_detectavel"] = efeito_minimo_detectavel(rodadas)

    secundarias = {
        "p95_comercial_ms": _p95(requisicoes, "comercial"),
        "p95_fora_ms": _p95(requisicoes, "fora_comercial"),
        "p95_diferenca_ic": _bootstrap_por_dia(requisicoes, _diferenca_p95, rng),
        "p95_p_valor": permutacao_p95(requisicoes, rng),
    }
    fisher = fisher_sucesso(requisicoes)
    secundarias["fisher"] = fisher
    secundarias["holm"] = holm({"p95": secundarias["p95_p_valor"], "sucesso": fisher["p_valor"]})
    return {
        "principal": principal,
        "welch_log": welch_log(rodadas),
        "secundarias": secundarias,
    }


def classificar_r(r: float) -> str:
    valor = abs(r)
    if math.isnan(valor):
        return "indefinido"
    if valor < 0.1:
        return "desprezível"
    if valor < 0.3:
        return "pequeno"
    if valor < 0.5:
        return "médio"
    return "grande"
