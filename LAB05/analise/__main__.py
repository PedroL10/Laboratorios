"""Roda a análise completa do LAB05 e gera o relatório, a apresentação e o roteiro.

Uso, de dentro de LAB05:
    python -m analise              # usa dados/coleta.csv como está
    python -m analise --atualizar  # antes, copia os dados mais recentes do branch lab05-dados
"""

import argparse
import json
import math

import pandas as pd

from . import dados as modulo_dados
from . import estatistica, graficos, impacto
from .config import ARQUIVO_PILOTO, PASTA_RESULTADOS, criar_rng


def _limpar_json(valor):
    if isinstance(valor, dict):
        return {k: _limpar_json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_limpar_json(v) for v in valor]
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if hasattr(valor, "item"):
        return _limpar_json(valor.item())
    return valor


def executar(atualizar: bool = False, gerar_entregas: bool = True) -> dict:
    if atualizar:
        modulo_dados.atualizar_coleta()
    dados = modulo_dados.carregar()
    requisicoes, rodadas, limpeza = modulo_dados.limpar(dados)
    rng = criar_rng()

    descritiva = estatistica.descrever_periodos(requisicoes, rodadas)
    perfil = estatistica.perfil_horario(rodadas)
    cobertura = estatistica.cobertura(dados)
    resultado = estatistica.analisar(requisicoes, rodadas, rng)
    sensibilidade = estatistica.sensibilidades(rodadas, requisicoes)
    piloto = pd.read_csv(ARQUIVO_PILOTO)
    efeito = impacto.calcular_impacto(resultado["principal"], descritiva,
                                      float(piloto["latencia_ms"].median()))
    figuras = graficos.gerar_graficos(dados, requisicoes, rodadas, cobertura)
    fds = modulo_dados.rodadas_fim_de_semana(dados)

    PASTA_RESULTADOS.mkdir(exist_ok=True)
    limpeza.to_csv(PASTA_RESULTADOS / "limpeza.csv", index=False)
    descritiva.round(4).to_csv(PASTA_RESULTADOS / "descritiva_periodos.csv", index=False)
    perfil.round(2).to_csv(PASTA_RESULTADOS / "perfil_horario.csv", index=False)
    cobertura.to_csv(PASTA_RESULTADOS / "cobertura.csv", index=False)
    sensibilidade.round(4).to_csv(PASTA_RESULTADOS / "sensibilidade.csv", index=False)
    rodadas.to_csv(PASTA_RESULTADOS / "rodadas.csv", index=False)

    status = dados.loc[dados["origem"] == "github-actions", "status_http"].value_counts(dropna=False)
    resumo = {
        "periodo_coleta": [str(dados["data"].min()), str(dados["data"].max())],
        "ultima_rodada": str(dados["rodada"].max()),
        "dias_coletados": int(dados["data"].nunique()),
        "dias_uteis": int(requisicoes["data"].nunique()),
        "rodadas_total": int(dados["rodada"].nunique()),
        "requisicoes_total": int(len(dados)),
        "status": {str(k): int(v) for k, v in status.items()},
        "mediana_fim_de_semana_ms": float(fds.median()) if len(fds) else math.nan,
        "rodadas_fim_de_semana": int(len(fds)),
        "limpeza": limpeza.to_dict("records"),
        "descritiva": descritiva.to_dict("records"),
        "sensibilidade": sensibilidade.to_dict("records"),
        "perfil_horario": perfil.to_dict("records"),
        "impacto": efeito,
        "figuras": {k: str(v.relative_to(PASTA_RESULTADOS.parent)) for k, v in figuras.items()},
        **resultado,
    }
    resumo = _limpar_json(resumo)
    (PASTA_RESULTADOS / "resultados.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    if gerar_entregas:
        from . import entregas
        entregas.gerar(resumo)
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atualizar", action="store_true",
                        help="Copia os dados mais recentes do branch lab05-dados antes da análise")
    parser.add_argument("--sem-entregas", action="store_true",
                        help="Só roda a análise, sem gerar os PDFs")
    args = parser.parse_args()
    resumo = executar(atualizar=args.atualizar, gerar_entregas=not args.sem_entregas)
    p = resumo["principal"]
    print(f"Rodadas: {p['n_comercial']} no horário comercial e {p['n_fora']} fora dele.")
    print(f"Mann-Whitney: p = {p['p_valor']}; razão das medianas = {p['razao_medianas']}.")


if __name__ == "__main__":
    main()
