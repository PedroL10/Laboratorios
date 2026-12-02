"""Atualização, carga e limpeza dos dados da coleta (docs/plano_analise.md, seção 7)."""

import datetime as dt
import subprocess

import pandas as pd

from .config import (
    ARQUIVO_COLETA,
    FERIADOS_NACIONAIS,
    MIN_REQUISICOES_POR_RODADA,
    PASTA,
)


def atualizar_coleta() -> bool:
    """Copia o CSV do branch lab05-dados para dados/coleta.csv. Devolve True se conseguiu."""
    try:
        subprocess.run(
            ["git", "fetch", "-q", "origin", "lab05-dados"], cwd=PASTA, check=True, timeout=60
        )
        conteudo = subprocess.run(
            ["git", "show", "origin/lab05-dados:LAB05/dados/coleta.csv"],
            cwd=PASTA,
            check=True,
            capture_output=True,
            timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Não foi possível atualizar a coleta ({exc}); usando {ARQUIVO_COLETA.name} local.")
        return False
    ARQUIVO_COLETA.write_bytes(conteudo)
    return True


def carregar() -> pd.DataFrame:
    dados = pd.read_csv(ARQUIVO_COLETA, dtype={"erro": "string"})
    dados["data"] = pd.to_datetime(dados["data"]).dt.date
    dados["sucesso"] = dados["status_http"] == 200
    return dados


def eh_dia_util(data: dt.date) -> bool:
    return data.weekday() < 5 and data not in FERIADOS_NACIONAIS


def limpar(dados: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Aplica as regras do plano de análise.

    Devolve (requisicoes_dias_uteis, rodadas, registro_da_limpeza). As requisições incluem
    as falhas, para a taxa de sucesso; as rodadas usam só as requisições com status 200.
    """
    registro = [("Linhas no CSV", len(dados))]
    nuvem = dados[dados["origem"] == "github-actions"]
    registro.append(("Coletadas no GitHub Actions", len(nuvem)))
    uteis = nuvem[nuvem["data"].map(eh_dia_util)].copy()
    registro.append(("Em dias úteis", len(uteis)))
    validas = uteis[uteis["sucesso"]]
    registro.append(("Com status 200 (usadas na latência)", len(validas)))

    rodadas = (
        validas.groupby("rodada")
        .agg(
            data=("data", "first"),
            hora=("hora", "first"),
            periodo=("periodo", "first"),
            mediana_ms=("latencia_ms", "median"),
            n_validas=("latencia_ms", "size"),
        )
        .reset_index()
    )
    rodadas_todas = uteis["rodada"].nunique()
    rodadas = rodadas[rodadas["n_validas"] >= MIN_REQUISICOES_POR_RODADA].reset_index(drop=True)
    registro.append(("Rodadas em dias úteis", rodadas_todas))
    registro.append(
        (f"Rodadas com pelo menos {MIN_REQUISICOES_POR_RODADA} respostas 200 (unidade de análise)", len(rodadas))
    )
    return uteis, rodadas, pd.DataFrame(registro, columns=["etapa", "quantidade"])


def rodadas_fim_de_semana(dados: pd.DataFrame) -> pd.DataFrame:
    """Medianas das rodadas de sábado, domingo e feriados (só para descrição)."""
    nuvem = dados[(dados["origem"] == "github-actions") & dados["sucesso"]]
    fds = nuvem[~nuvem["data"].map(eh_dia_util)]
    return fds.groupby("rodada")["latencia_ms"].median()
