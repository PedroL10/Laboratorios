"""Formatação de números e frases que dependem do resultado da análise."""

import math

from .config import ALFA, MIN_RODADAS_POR_PERIODO


def vazio(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


def num(x, casas: int = 0) -> str:
    if vazio(x):
        return "—"
    texto = f"{x:,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, casas: int = 0) -> str:
    return "—" if vazio(x) else f"{num(x * 100, casas)}%"


def ms(x) -> str:
    return "—" if vazio(x) else f"{num(x)} ms"


def p_txt(p) -> str:
    if vazio(p):
        return "não calculado (dados insuficientes)"
    if p < 0.001:
        return "p < 0,001"
    return f"p = {num(p, 3)}"


def variacao(razao) -> str:
    """'24% mais alta' ou '10% mais baixa' a partir da razão comercial ÷ fora."""
    if vazio(razao):
        return "indefinida"
    if razao >= 1:
        return f"{num((razao - 1) * 100)}% mais alta"
    return f"{num((1 - razao) * 100)}% mais baixa"


def intervalo(ic, formato=num) -> str:
    if ic is None or any(vazio(v) for v in ic):
        return "não calculado"
    return f"{formato(ic[0])} a {formato(ic[1])}"


def eh_parcial(r: dict) -> bool:
    p = r["principal"]
    return p["n_comercial"] < MIN_RODADAS_POR_PERIODO or p["n_fora"] < MIN_RODADAS_POR_PERIODO


def frase_resultado(r: dict) -> str:
    p = r["principal"]
    if vazio(p["p_valor"]):
        return ("Ainda não há rodadas suficientes nos dois períodos para aplicar o teste. "
                "A comparação fica para quando a coleta avançar.")
    base = (f"No horário comercial, a mediana das rodadas foi {ms(p['mediana_comercial_ms'])}, "
            f"contra {ms(p['mediana_fora_ms'])} fora dele: {variacao(p['razao_medianas'])}")
    if p["rejeita_h0"]:
        return (f"{base}. O Mann-Whitney rejeitou H0 ({p_txt(p['p_valor'])}, α = 0,05): as rodadas do "
                f"horário comercial tendem a ser mais {'lentas' if p['razao_medianas'] > 1 else 'rápidas'}.")
    emd = p["efeito_minimo_detectavel"]
    return (f"{base}. O Mann-Whitney não rejeitou H0 ({p_txt(p['p_valor'])}, α = 0,05): a diferença "
            f"pode ser acaso. Com {p['n_comercial']} e {p['n_fora']} rodadas, o estudo só detectaria, com "
            f"80% de poder, uma diferença de pelo menos {num((emd - 1) * 100)}%.")


def frase_curta(r: dict) -> str:
    p = r["principal"]
    if vazio(p["p_valor"]):
        return "Dados insuficientes para o teste"
    if p["rejeita_h0"]:
        return (f"Diferença significativa: horário comercial {variacao(p['razao_medianas'])} "
                f"({p_txt(p['p_valor'])})")
    return f"Sem diferença significativa ({p_txt(p['p_valor'])})"


def avaliar_expectativa(r: dict) -> list[tuple[str, str, str]]:
    """Compara o resultado com a expectativa registrada em 26/11/2026."""
    p, s = r["principal"], r["secundarias"]
    linhas = []
    razao = p["razao_medianas"]
    if vazio(razao):
        sentido = "Inconclusivo"
    elif not p["rejeita_h0"]:
        sentido = "Inconclusivo: mesma direção, mas sem significância" if razao > 1 else "Não confirmado: direção oposta e sem significância"
    else:
        sentido = "Confirmado" if razao > 1 else "Não confirmado: o horário comercial foi mais rápido"
    linhas.append(("Horário comercial mais lento", f"Razão das medianas: {num(razao, 2)}", sentido))
    if vazio(razao):
        tamanho = "Inconclusivo"
    else:
        tamanho = "Confirmado" if abs(razao - 1) <= 0.2 else "Não confirmado: diferença maior que 20%"
    linhas.append(("Diferença de mediana de até 20%", f"Diferença: {variacao(razao)}", tamanho))
    dif_p95 = s["p95_comercial_ms"] - s["p95_fora_ms"] if not vazio(s["p95_comercial_ms"]) and not vazio(s["p95_fora_ms"]) else math.nan
    cauda = "Inconclusivo" if vazio(dif_p95) else (
        "Confirmado" if dif_p95 > p["diferenca_ms"] else "Não confirmado")
    linhas.append(("Diferença maior no p95 do que na mediana",
                   f"p95: {ms(dif_p95)} × mediana: {ms(p['diferenca_ms'])}", cauda))
    taxa = {d["periodo"]: d["taxa_sucesso"] for d in r["descritiva"]}
    fisher = s["fisher"]
    if fisher["testado"]:
        sucesso = "Confirmado" if fisher["p_valor"] >= ALFA else "Não confirmado"
    else:
        sucesso = "Confirmado (menos de 5 respostas diferentes de 200)"
    linhas.append(("Taxa de sucesso igual, perto de 100%",
                   f"{pct(taxa.get('comercial'), 1)} × {pct(taxa.get('fora_comercial'), 1)}", sucesso))
    return linhas
