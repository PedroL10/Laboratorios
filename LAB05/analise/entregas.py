"""Relatório, apresentação e roteiro em PDF, montados com os números da análise.

Os textos que dependem do resultado (significância, direção, expectativa) são escritos a
partir de resultados/resultados.json. Rodar `python -m analise` de novo, com mais dados,
atualiza os três documentos.
"""

import datetime as dt
import shutil
import subprocess

import markdown
import pandas as pd

from .config import (
    ARQUIVO_COLETA,
    DATA_FIM_COLETA,
    MIN_RODADAS_POR_PERIODO,
    NOMES_PERIODOS,
    PASTA_ENTREGAS,
)
from .estatistica import classificar_r
from .textos import (
    avaliar_expectativa,
    eh_parcial,
    frase_curta,
    frase_resultado,
    intervalo,
    ms,
    num,
    p_txt,
    pct,
    variacao,
)

INICIO_COLETA_CONTINUA = "2026-12-02T12:00"
LINK_REPOSITORIO = "https://github.com/PedroL10/Laboratorios/tree/master/LAB05"


# ---------------------------------------------------------------------------- dados extras

def _cobertura_antes_depois() -> dict:
    dados = pd.read_csv(ARQUIVO_COLETA)
    rodadas = dados.groupby("rodada")["data"].first().reset_index()
    antes = rodadas[rodadas["rodada"] < INICIO_COLETA_CONTINUA]
    depois = rodadas[rodadas["rodada"] >= INICIO_COLETA_CONTINUA]
    dias_antes = max(antes["data"].nunique(), 1)
    return {
        "rodadas_antes": len(antes),
        "dias_antes": antes["data"].nunique(),
        "por_dia_antes": len(antes) / dias_antes,
        "rodadas_depois": len(depois),
    }


def _texto_depois(cob: dict) -> str:
    if cob["rodadas_depois"]:
        return f"Depois da correção vieram {cob['rodadas_depois']} rodadas."
    return "Com a correção, a coleta passa a fazer 144 rodadas por dia."


def _por_periodo(r: dict) -> dict:
    return {d["periodo"]: d for d in r["descritiva"]}


def _data_br(texto: str) -> str:
    return dt.date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")


# ---------------------------------------------------------------------------- relatório

def montar_relatorio(r: dict) -> str:
    p, w, s, imp = r["principal"], r["welch_log"], r["secundarias"], r["impacto"]
    per = _por_periodo(r)
    com, fora = per["comercial"], per["fora_comercial"]
    cob = _cobertura_antes_depois()
    inicio, fim = (_data_br(d) for d in r["periodo_coleta"])
    parcial = eh_parcial(r)
    hoje = dt.date.today().strftime("%d/%m/%Y")
    texto_depois = _texto_depois(cob)

    aviso = ""
    if parcial:
        aviso = f"""
> **Resultado preliminar.** Esta versão usa os dados coletados até {fim}: {p['n_comercial']}
> rodadas no horário comercial e {p['n_fora']} fora dele, em dias úteis. O plano pede pelo menos
> {MIN_RODADAS_POR_PERIODO} rodadas em cada período. A coleta continua até
> {DATA_FIM_COLETA:%d/%m/%Y}, e o comando `python -m analise --atualizar` refaz a análise e este
> relatório com os dados novos.
"""

    linhas_limpeza = "\n".join(f"| {l['etapa']} | {num(l['quantidade'])} |" for l in r["limpeza"])
    linhas_sens = "\n".join(
        f"| {l['cenario']} | {l['teste']} | {l['n_comercial']} × {l['n_fora']} | "
        f"{num(l['razao_medianas'], 2)} | {p_txt(l['p_valor'])} |" for l in r["sensibilidade"])
    linhas_expect = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in avaliar_expectativa(r))
    status = ", ".join(f"{v} com status {k}" for k, v in r["status"].items())
    holm = s["holm"]
    fisher = s["fisher"]
    texto_fisher = (f"teste exato de Fisher, {p_txt(fisher['p_valor'])}; ajustado por Holm, "
                    f"{p_txt(holm['sucesso'])}" if fisher["testado"]
                    else f"só {fisher['falhas']} respostas diferentes de 200, então a taxa é só descrita")

    return f"""# Latência da API de dados do Banco Central ao longo do dia

**LAB05 — Experimento em software real** · Laboratório de Experimentação de Software ·
Engenharia de Software, 6º período · Prof. Danilo Maia

**Grupo:** Pedro (Planejamento e Método), Enrico Bessa (Instrumentação e Operação) e Péricles
Pires (Análise e Impacto) · Versão de {hoje} · Repositório: {LINK_REPOSITORIO}
{aviso}
## Resumo

Medimos de fora, como um usuário comum, o tempo de resposta da API SGS do Banco Central, usada
para consultar a cotação do dólar, a Selic e outros indicadores. A pergunta era se a API fica
mais lenta no horário comercial (09h–18h) do que fora dele, em dias úteis. Uma automação no
GitHub Actions fez rodadas de 5 requisições ao longo do dia, entre {inicio} e {fim}, somando
{num(r['rodadas_total'])} rodadas e {num(r['requisicoes_total'])} requisições. {frase_resultado(r)}
A taxa de sucesso foi de {pct(com['taxa_sucesso'], 1)} no horário comercial e
{pct(fora['taxa_sucesso'], 1)} fora dele. O estudo é observacional: mostra associação com o
horário, não a causa.

## 1. O software: real, em operação e de alto impacto

O SGS (Sistema Gerenciador de Séries Temporais) é o sistema oficial do Banco Central do Brasil
(BCB) para publicar séries econômicas. A API REST responde em
`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{{codigo}}/dados`. Todas as fontes abaixo foram
acessadas em 19/11/2026.

| Critério | Evidência | Fonte |
| --- | --- | --- |
| Real | API oficial do BCB, documentada no Portal de Dados Abertos. O Plano de Dados Abertos 2025–2027 cita o SGS como sistema de publicação das bases do banco. | dadosabertos.bcb.gov.br; Plano de Dados Abertos do BCB |
| Em operação | Em 19/11/2026 a API devolveu a PTAX do próprio dia (R$ 5,8889). O portal tem 4.261 conjuntos de dados, e o BCB mudou as regras de consulta em 26/03/2025. | api.bcb.gov.br; API do portal (CKAN) |
| Alto impacto | As bibliotecas que consomem os dados do BCB somam {num(imp['downloads_pypi_mes'])} downloads por mês no PyPI ({num(imp['downloads_python_bcb_mes'])} da `python-bcb`) e {num(imp['downloads_cran_ano'])} por ano no CRAN. A PTAX, série 1, é a referência da B3 para liquidar contratos futuros de moedas. | pypistats.org; cranlogs; Ofício B3 022/2025 |

Downloads não são usuários, e o BCB não publica quantas requisições a API recebe. Os números
mostram uso amplo, mas não contam pessoas nem empresas.

## 2. Pergunta, GQM e hipóteses

**Pergunta de pesquisa:** o tempo de resposta da API SGS varia entre o horário comercial
(09h–18h) e fora dele, em dias úteis?

**Objetivo (GQM, template de Basili):** analisar a API SGS em operação, com o propósito de
caracterizar e comparar, com respeito ao tempo de resposta e à disponibilidade, do ponto de vista
de quem desenvolve sistemas que a consomem, no contexto de requisições feitas de uma máquina na
nuvem, em dias úteis, dentro e fora do horário comercial.

| Questão | Métricas |
| --- | --- |
| Q1. Qual é o tempo de resposta típico em cada período? | M1, M3 |
| Q2. Qual é o tempo de resposta nos piores casos? | M1, M4 |
| Q3. A API responde com sucesso na mesma proporção nos dois períodos? | M2, M5 |
| Q4. A diferença é estatisticamente significativa e de que tamanho? | M3, M6 |

| Métrica | Definição | Tipo | Escala |
| --- | --- | --- | --- |
| M1. Latência da requisição | Tempo entre enviar a requisição e receber a resposta completa (ms) | Direta | Razão |
| M2. Resultado da requisição | Status HTTP ou falha de rede | Direta | Nominal |
| M3. Mediana da rodada | Mediana de M1 nas requisições com status 200 de uma rodada | Derivada | Razão |
| M4. p95 do período | Percentil 95 de M1 no período | Derivada | Razão |
| M5. Taxa de sucesso | Requisições com status 200 ÷ total | Derivada | Razão |
| M6. Tamanho do efeito | Razão e diferença das medianas de M3, com IC; probabilidade de superioridade | Derivada | Razão |

A entidade é um produto, a API em operação. Tempo de resposta e disponibilidade são atributos
externos, que correspondem a *comportamento temporal* e *disponibilidade* na ISO/IEC 25010. A
métrica não gera incentivo para ninguém "jogar" com ela (Goodhart e Campbell), mas também não é
toda a qualidade da API (falácia de McNamara): não medimos se os dados estão corretos.

**Hipótese principal (bicaudal, α = 0,05, unidade = rodada):**

- **H0:** a mediana das rodadas tem a mesma distribuição nos dois períodos.
- **H1:** as rodadas de um dos períodos tendem a ser mais lentas.

É bicaudal porque o horário comercial pode ser mais lento (mais consultas) ou mais rápido (cache
"quente" ou mais capacidade reservada). As hipóteses secundárias, exploratórias e corrigidas por
Holm, tratam do p95 (Q2) e da taxa de sucesso (Q3).

**Expectativa registrada em 26/11/2026, antes da coleta completa:** horário comercial um pouco
mais lento, com diferença de mediana de até 20%; diferença maior no p95 do que na mediana; taxa
de sucesso igual, perto de 100%.

## 3. Método

**Caminho escolhido:** medir o serviço de fora (seção 2b do enunciado). Não acessamos a
infraestrutura do BCB: observamos a API como um sistema cliente qualquer.

**Instrumento:** um script em Python puro envia requisições GET ao último valor da série 1 (dólar
PTAX) e mede a latência ponta a ponta, com no mínimo 1 segundo entre requisições. Cada execução é
uma **rodada** de 5 requisições. A unidade de análise é a rodada, resumida pela mediana, porque
requisições do mesmo minuto medem o mesmo estado da rede e não são independentes.

**Operação:** a coleta roda no GitHub Actions, e não em casa, para que a internet doméstica (mais
lenta à noite) não se confunda com o horário. Na primeira semana, o agendamento do GitHub pulou a
maior parte das execuções: foram {cob['rodadas_antes']} rodadas em {cob['dias_antes']} dias, cerca
de {num(cob['por_dia_antes'], 1)} por dia, em vez de 24. Em 02/12/2026 a coleta passou a usar
execuções longas, de até 5h40, com uma rodada a cada 10 minutos, e cada execução dispara a
seguinte. {texto_depois}

**Ética:** no máximo 1 requisição por segundo e só 30 por hora; nenhum dado pessoal (a série é um
indicador público); o domínio `api.bcb.gov.br` não tem `robots.txt` (resposta HTTP 404).

**Limpeza dos dados**, na ordem do plano de análise:

| Etapa | Quantidade |
| --- | --- |
{linhas_limpeza}

Entre todas as requisições na nuvem: {status}. O status 304 ("não modificado") apareceu numa
rodada inteira, sem que o cliente tivesse pedido cache. É uma resposta sem corpo, então fica fora
da latência e conta como resposta diferente de 200 na taxa de sucesso.

**Análise:** Mann-Whitney bicaudal sobre as medianas das rodadas (escolhido no plano por combinar
com H0 e resistir a picos, como aprendemos no LAB04); t de Welch sobre o log como verificação;
razão e diferença das medianas com IC de 95% por bootstrap que sorteia dias inteiros;
probabilidade de superioridade e r de rank-biserial; permutação para o p95; teste exato de
Fisher para a taxa de sucesso; correção de Holm nas secundárias; e quatro análises de
sensibilidade. Semente fixa 42.

### 3.1 Classificação da pesquisa (versão revisada)

| Categoria | Classificação | Justificativa |
| --- | --- | --- |
| Natureza | Aplicada | Responde a uma pergunta prática de quem consome a API, sem propor teoria. |
| Objetivos | Descritiva, com comparação entre grupos | Descreve a latência e compara dois períodos, mas não explica a causa: não temos acesso à infraestrutura do BCB. |
| Abordagem | Quantitativa | Latência em ms (escala de razão) e status HTTP (nominal), com estatística descritiva e testes. |
| Procedimentos | Pesquisa de campo com medição instrumentada | Mede o software real em produção, com coleta automatizada e versionada. |
| Tempo | Longitudinal, de curta duração | Medições repetidas de {inicio} a {fim}; não capta sazonalidade nem fim de mês. |
| Controle | Observacional | O período do dia não pode ser manipulado nem sorteado. Controlamos o instrumento, o endpoint e a máquina de coleta. |
| Nível de evidência | Baixo a moderado | Medição direta e reprodutível, mas observacional, com um único ponto de rede e um endpoint. Mostra associação, não causa. |

A revisão manteve as classificações da Sprint 1 e acrescentou dois pontos: a coleta passou a ser
feita de uma única rede estável, o que fortalece a validade interna; e o problema de agendamento
encurtou o período útil de coleta, o que reforça a classificação de curta duração.

### 3.2 O que reaproveitamos dos laboratórios anteriores

| Laboratório | Reaproveitado | Feito de novo |
| --- | --- | --- |
| LAB01 | Coleta automatizada via API e quadro no GitHub Projects | A coleta agora mede um serviço em produção, e não metadados de repositórios |
| LAB02 | Desenho de estudo com hipóteses e variáveis | Estudo observacional, sem participantes |
| LAB03 | GitHub Actions e conceitos de operação (disponibilidade, SLI) | O próprio Actions virou o instrumento de medição |
| LAB04 | Escolha entre Welch e Mann-Whitney, simulação de poder, semente fixa, um comando para tudo | Unidade de análise por rodada, bootstrap por dia e análises de sensibilidade |

## 4. Resultados

### 4.1 Dados coletados

![Rodadas por dia](../resultados/figuras/cobertura.png)

O gráfico mostra o problema de agendamento da primeira semana e a coleta contínua depois da
correção. Fins de semana entram na série, mas não no teste.

| Medida (dias úteis) | {NOMES_PERIODOS['comercial']} | {NOMES_PERIODOS['fora_comercial']} |
| --- | --- | --- |
| Rodadas | {com['rodadas']} | {fora['rodadas']} |
| Requisições | {com['requisicoes']} | {fora['requisicoes']} |
| Taxa de sucesso (status 200) | {pct(com['taxa_sucesso'], 1)} | {pct(fora['taxa_sucesso'], 1)} |
| Mediana da latência | {ms(com['mediana_ms'])} | {ms(fora['mediana_ms'])} |
| Média da latência | {ms(com['media_ms'])} | {ms(fora['media_ms'])} |
| p95 da latência | {ms(com['p95_ms'])} | {ms(fora['p95_ms'])} |
| Máximo | {ms(com['maximo_ms'])} | {ms(fora['maximo_ms'])} |
| Requisições acima de 1 s | {pct(com['acima_1s'], 1)} | {pct(fora['acima_1s'], 1)} |
| Mediana das rodadas (M3) | {ms(com['mediana_das_rodadas_ms'])} | {ms(fora['mediana_das_rodadas_ms'])} |

A média fica acima da mediana nos dois períodos: a latência é assimétrica à direita, como no
piloto. Isso confirma a escolha da mediana e do p95.

### 4.2 Latência ao longo do dia

![Perfil hora a hora](../resultados/figuras/perfil_horario.png)

Cada ponto é uma rodada de dia útil, e a linha liga as medianas de cada hora. A faixa clara marca
o horário comercial. O perfil mostra se o corte 09h–18h faz sentido e se as 13h, horário de
divulgação da PTAX, se destacam.

![Distribuição acumulada](../resultados/figuras/ecdf.png)

A curva mais à direita é a do período mais lento. A distância horizontal na linha de 0,5 é a
diferença de mediana; na linha de 0,95, é a diferença na cauda.

### 4.3 Teste da hipótese principal (Q4)

{frase_resultado(r)}

| Medida | Valor |
| --- | --- |
| Rodadas (comercial × fora) | {p['n_comercial']} × {p['n_fora']} |
| Mann-Whitney | U = {num(p['u'], 1)}, {p_txt(p['p_valor'])} |
| Razão das medianas (comercial ÷ fora) | {num(p['razao_medianas'], 2)} (IC 95%: {intervalo(p['razao_ic'], lambda v: num(v, 2))}) |
| Diferença das medianas | {ms(p['diferenca_ms'])} (IC 95%: {intervalo(p['diferenca_ic'], ms)}) |
| Probabilidade de superioridade | {pct(p['prob_superioridade'])} das comparações têm a rodada comercial mais lenta |
| r de rank-biserial | {num(p['r_rank_biserial'], 2)} ({classificar_r(p['r_rank_biserial'])}) |
| Verificação: t de Welch no log | {p_txt(w['p_valor'])}; razão das médias geométricas {num(w['razao_medias_geometricas'], 2)} |
| Efeito mínimo detectável (80% de poder) | {variacao(p['efeito_minimo_detectavel'])} |

O efeito mínimo detectável usa a variação real entre as rodadas coletadas. No plano de análise, a
simulação calibrada com o piloto previa detectar 20% com cerca de 80% de poder usando 90 e 150
rodadas.

### 4.4 Cauda, disponibilidade e sensibilidade (Q2 e Q3)

- **p95:** {ms(s['p95_comercial_ms'])} no horário comercial e {ms(s['p95_fora_ms'])} fora dele.
  Diferença com IC 95% de {intervalo(s['p95_diferenca_ic'], ms)}; permutação,
  {p_txt(s['p95_p_valor'])}; ajustado por Holm, {p_txt(holm['p95'])}.
- **Taxa de sucesso:** {pct(com['taxa_sucesso'], 1)} × {pct(fora['taxa_sucesso'], 1)}
  ({texto_fisher}).

| Cenário | Teste | Rodadas | Razão das medianas | p-valor |
| --- | --- | --- | --- | --- |
{linhas_sens}

A conclusão é mais confiável quando a razão e a decisão se mantêm nos cenários. Com poucos dados,
alguns cenários ainda não têm rodadas suficientes para o teste.

### 4.5 A expectativa do grupo se confirmou?

| Expectativa (26/11/2026) | Resultado | Avaliação |
| --- | --- | --- |
{linhas_expect}

## 5. Ameaças à validade (revisadas com os dados)

| Tipo | Ameaça | Mitigação | Situação depois da coleta |
| --- | --- | --- | --- |
| Conclusão | Requisições da mesma rodada não são independentes | Rodada como unidade de análise | Mitigada |
| Conclusão | Rodadas do mesmo dia se parecem | Bootstrap por dia e Wilcoxon pareado por dia | Parcial |
| Conclusão | Pouco poder | Coleta contínua; efeito mínimo detectável relatado | {('Ainda presente: só ' + str(p['n_comercial']) + ' rodadas comerciais') if parcial else 'Mitigada'} |
| Conclusão | Múltiplas comparações | Uma hipótese principal; Holm nas secundárias | Mitigada |
| Interna | Rede de casa mais lenta à noite | Coleta no GitHub Actions | Mitigada |
| Interna | Carga da nuvem também varia com o horário | Declarada; não há como separar | Aceita |
| Interna | Divulgação da PTAX por volta das 13h | Cenário sem 12h e 13h | Verificada na sensibilidade |
| Interna | Agendamento irregular do GitHub | Contagem de rodadas por dia; execuções longas desde 02/12 | **Ocorreu**: {cob['rodadas_antes']} rodadas em {cob['dias_antes']} dias; corrigido |
| Interna | Respostas anômalas da API | Registro do status; status 304 fora da latência | Ocorreu uma rodada com 304 |
| Construto | Latência no cliente inclui rede, DNS e TLS | Declarado: medimos a experiência de quem consome | Aceita |
| Construto | Um único endpoint leve (40 bytes) | Declarado como limite | Aceita |
| Construto | Corte 09h–18h arbitrário | Perfil hora a hora e corte 08h–19h | Verificada na sensibilidade |
| Externa | Um único ponto de rede, fora do Brasil | Declarado; ver comparação com o piloto | Aceita |
| Externa | Poucas semanas no fim do ano | Declarado | Aceita |

## 6. Impacto para quem usa a API

- **Por consulta:** no horário comercial, cada consulta esperou, em mediana,
  {ms(abs(p['diferenca_ms']))} a {'mais' if p['diferenca_ms'] > 0 else 'menos'} que fora dele.
- **Para um sistema típico:** um sistema que atualiza uma cotação uma vez por minuto faz
  {imp['consultas_por_dia']} consultas no horário comercial de um dia útil. Com essa diferença,
  ele esperaria {num(abs(imp['segundos_extras_por_dia']))} segundos a
  {'mais' if p['diferenca_ms'] > 0 else 'menos'} por dia, cerca de
  {num(abs(imp['minutos_extras_por_mes']))} minutos por mês.
- **Consultas lentas:** a cada 1.000 consultas, {num(imp['acima_1s_por_mil_comercial'])} passaram de
  1 s no horário comercial e {num(imp['acima_1s_por_mil_fora'])} fora dele. Um segundo é o limite
  em que a espera deixa de parecer imediata para quem está usando um sistema.
- **A origem da consulta pesou mais que o horário:** o piloto, feito de uma rede doméstica no
  Brasil, teve mediana de {ms(imp['mediana_piloto_ms'])}; a coleta na nuvem do GitHub, fora do
  Brasil, ficou em {ms(imp['mediana_nuvem_ms'])}. A comparação é só indicativa (outro dia, outra
  rede, 10 requisições), mas sugere que hospedar o sistema perto da API importa mais do que evitar
  o horário comercial.

**Recomendação prática:** quem integra a API deve configurar timeout e novas tentativas pensando
no p95 ({ms(max(s['p95_comercial_ms'] or 0, s['p95_fora_ms'] or 0))}), e não na mediana, e guardar
em cache valores que mudam uma vez por dia, como a PTAX.

**O que não é possível afirmar:**

- que o horário **causa** a diferença: o estudo é observacional, e a carga da própria nuvem também
  muda com o horário;
- que os valores absolutos valem para um usuário no Brasil: medimos de um único ponto, fora do
  país;
- quantas pessoas ou empresas são afetadas: o BCB não publica o número de requisições, e
  downloads de bibliotecas não são usuários;
- que o resultado vale para consultas pesadas, como 10 anos de uma série, ou para outros meses
  do ano.

## 7. Conclusões e limitações

**O que o estudo mostrou:** {frase_resultado(r)} A API respondeu com sucesso em
{pct(com['taxa_sucesso'], 1)} e {pct(fora['taxa_sucesso'], 1)} das requisições, e a latência é
assimétrica, com uma cauda que chega a {ms(max(com['maximo_ms'] or 0, fora['maximo_ms'] or 0))}.

**O que isso significa para quem usa:** {('a diferença entre os períodos é pequena perto da variação de uma consulta para outra e da distância até o servidor. Planejar timeout, cache e localização do sistema traz mais ganho do que evitar o horário comercial.') if not p['rejeita_h0'] else ('vale considerar o horário comercial ao dimensionar timeouts e agendar rotinas pesadas, mas a localização do sistema e o cache continuam sendo os fatores de maior ganho.')}

**Limitações:** estudo observacional; um único ponto de rede; um único endpoint leve; coleta curta,
no fim do ano; e, nesta versão, {'poucas rodadas por período, porque o agendamento do GitHub pulou a maior parte das execuções da primeira semana' if parcial else 'a primeira semana com poucas rodadas por causa do agendamento do GitHub'}.

**Trabalhos futuros:** medir também de uma rede no Brasil para separar o efeito da rede do efeito
do servidor; incluir consultas pesadas; e coletar por alguns meses para captar fim de mês e
sazonalidade.

## Referências

- Banco Central do Brasil. Portal de Dados Abertos. https://dadosabertos.bcb.gov.br/ (acesso em 19/11/2026).
- Banco Central do Brasil. Plano de Dados Abertos 2025–2027. https://www.bcb.gov.br/content/acessoinformacao/acesso_informacao_docs/Plano_Dados_Abertos_BC.pdf
- B3. Ofício Circular 022/2025-VPC: alteração nos contratos futuros de moedas estrangeiras.
- pypistats.org (python-bcb e sgs) e cranlogs (rbcb e GetBCBData), acesso em 19/11/2026.
- Basili, V.; Caldiera, G.; Rombach, H. D. The Goal Question Metric Approach. 1994.
- Wohlin, C. et al. Experimentation in Software Engineering. Springer, 2012.
- ISO/IEC 25010:2023. Product quality model.

## Como reproduzir

Dentro de `LAB05`: `pip install -r requirements.txt` e `python -m analise --atualizar`. O comando
copia os dados do branch `lab05-dados`, refaz a análise e gera este relatório, a apresentação e o
roteiro em `entregas/`.
"""


# ---------------------------------------------------------------------------- apresentação

ESTILO_SLIDES = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif; color: #212529; }
.slide { width: 1280px; height: 720px; padding: 56px 72px 48px; position: relative;
  page-break-after: always; break-after: page; overflow: hidden; background: #ffffff; }
.slide:last-child { page-break-after: auto; }
.slide h1 { font-size: 40px; margin: 0 0 8px; color: #1864ab; line-height: 1.15; }
.slide h2 { font-size: 34px; margin: 0 0 22px; color: #1864ab; line-height: 1.2; }
.slide p, .slide li { font-size: 27px; line-height: 1.45; }
.slide ul { margin: 0; padding-left: 28px; }
.slide li { margin-bottom: 10px; }
.rodape { position: absolute; bottom: 20px; left: 72px; right: 72px; font-size: 14px;
  color: #868e96; display: flex; justify-content: space-between; }
.capa { background: #1864ab; color: #fff; display: flex; flex-direction: column;
  justify-content: center; }
.capa h1 { color: #fff; font-size: 52px; }
.capa p { font-size: 26px; color: #e7f5ff; }
.capa .rodape { color: #a5d8ff; }
.duas { display: grid; grid-template-columns: 1fr 1fr; gap: 40px; }
.destaque { background: #e7f5ff; border-left: 6px solid #1864ab; padding: 16px 22px;
  font-size: 26px; margin-top: 22px; }
.aviso { background: #fff4e6; border-left: 6px solid #d9480f; padding: 10px 18px;
  font-size: 18px; margin-top: 12px; }
.numero { font-size: 54px; font-weight: 700; color: #1864ab; line-height: 1; }
.rotulo { font-size: 21px; color: #495057; margin-top: 6px; }
.cartoes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin-top: 10px; }
.cartao { background: #f8f9fa; border-radius: 10px; padding: 22px; }
table { border-collapse: collapse; width: 100%; font-size: 22px; }
th, td { border-bottom: 1px solid #dee2e6; padding: 8px 10px; text-align: left; vertical-align: top; }
th { color: #495057; background: #f1f3f5; }
img.grafico { width: 100%; max-height: 470px; object-fit: contain; display: block; }
"""


def _slide(conteudo: str, numero: int, total: int, classe: str = "") -> str:
    return (f'<section class="slide {classe}">{conteudo}'
            f'<div class="rodape"><span>LAB05 · Latência da API SGS do Banco Central</span>'
            f'<span>{numero}/{total}</span></div></section>')


def montar_slides(r: dict) -> list[str]:
    p, s, imp = r["principal"], r["secundarias"], r["impacto"]
    per = _por_periodo(r)
    com, fora = per["comercial"], per["fora_comercial"]
    cob = _cobertura_antes_depois()
    inicio, fim = (_data_br(d) for d in r["periodo_coleta"])
    parcial = eh_parcial(r)
    cartao_depois = (
        f'<div class="cartao"><div class="numero">{cob["rodadas_depois"]}</div><div class="rotulo">'
        f'rodadas depois da correção, feita em 02/12</div></div>' if cob["rodadas_depois"] else
        '<div class="cartao"><div class="numero">144</div><div class="rotulo">rodadas por dia '
        'esperadas com a correção, feita em 02/12</div></div>')
    aviso = (f'<div class="aviso">Resultado preliminar: {p["n_comercial"]} rodadas comerciais e '
             f'{p["n_fora"]} fora do horário. A coleta segue até {DATA_FIM_COLETA:%d/%m}.</div>'
             if parcial else "")
    sens = "".join(
        f"<tr><td>{l['cenario']}</td><td>{l['n_comercial']} × {l['n_fora']}</td>"
        f"<td>{num(l['razao_medianas'], 2)}</td><td>{p_txt(l['p_valor'])}</td></tr>"
        for l in r["sensibilidade"])
    expect = "".join(f"<tr><td>{a}</td><td>{c}</td></tr>" for a, _, c in avaliar_expectativa(r))

    return [
        """<h1>A API do Banco Central fica mais lenta no horário comercial?</h1>
<p>LAB05 — Experimento em software real</p>
<p>Pedro · Enrico Bessa · Péricles Pires<br>Laboratório de Experimentação de Software · Prof. Danilo Maia</p>""",

        f"""<h2>O software: API SGS do Banco Central</h2>
<p>Serviço oficial para consultar séries econômicas: dólar PTAX, Selic, inflação, crédito.</p>
<div class="cartoes">
<div class="cartao"><div class="numero">4.261</div><div class="rotulo">conjuntos de dados no portal; respondeu com a PTAX do dia em 19/11</div></div>
<div class="cartao"><div class="numero">{num(imp['downloads_pypi_mes'] / 1000)} mil</div><div class="rotulo">downloads por mês das bibliotecas Python que consomem a API</div></div>
<div class="cartao"><div class="numero">B3</div><div class="rotulo">liquida contratos futuros de moedas pela PTAX, a série 1 da API</div></div>
</div>
<div class="destaque">Real, em operação e de alto impacto. Limite: downloads não são usuários, e o BCB não publica o número de requisições.</div>""",

        """<h2>Pergunta e GQM</h2>
<div class="destaque" style="margin-top:0">O tempo de resposta da API varia entre o horário comercial (09h–18h) e fora dele, em dias úteis?</div>
<div class="duas" style="margin-top:22px">
<ul><li><b>Q1</b> tempo típico → mediana</li><li><b>Q2</b> piores casos → p95</li>
<li><b>Q3</b> disponibilidade → taxa de sucesso</li><li><b>Q4</b> diferença significativa? → teste e efeito</li></ul>
<ul><li><b>H0:</b> mesma distribuição nos dois períodos</li><li><b>H1:</b> um período tende a ser mais lento</li>
<li>Bicaudal, α = 0,05</li><li>Latência em escala de razão; status HTTP nominal</li></ul></div>""",

        """<h2>Como medimos: de fora, como um usuário</h2>
<div class="duas"><ul>
<li>Script em Python mede o tempo de cada requisição ao <b>último valor do dólar PTAX</b></li>
<li><b>Rodada</b> = 5 requisições, 1 por segundo; a rodada é a unidade de análise</li>
<li>Roda no <b>GitHub Actions</b>: mesma rede sempre, sem depender da internet de casa</li></ul>
<ul><li>Dados num branch separado, <code>lab05-dados</code></li>
<li>Ética: no máximo 1 req/s e 30 por hora, sem dados pessoais, sem <code>robots.txt</code> restritivo</li>
<li>Tudo versionado e reproduzível com um comando</li></ul></div>""",

        f"""<h2>Um problema real na operação da coleta</h2>
<div class="cartoes">
<div class="cartao"><div class="numero">{cob['rodadas_antes']}</div><div class="rotulo">rodadas em {cob['dias_antes']} dias, em vez de cerca de {24 * cob['dias_antes']}: o GitHub pulou a maioria dos agendamentos</div></div>
<div class="cartao"><div class="numero">5h40</div><div class="rotulo">nova execução: fica ativa por horas, uma rodada a cada 10 minutos, e dispara a próxima</div></div>
{cartao_depois}
</div>
<div class="destaque">Achado de validade interna: o próprio instrumento falhou. Detectamos contando rodadas por dia, e a correção está documentada.</div>""",

        f"""<h2>Classificação da pesquisa</h2>
<table><tr><th>Categoria</th><th>Classificação</th></tr>
<tr><td>Natureza</td><td>Aplicada</td></tr><tr><td>Objetivos</td><td>Descritiva, comparando dois períodos</td></tr>
<tr><td>Abordagem</td><td>Quantitativa</td></tr><tr><td>Procedimentos</td><td>Pesquisa de campo com medição instrumentada</td></tr>
<tr><td>Tempo</td><td>Longitudinal, de curta duração ({inicio} a {fim})</td></tr>
<tr><td>Controle</td><td>Observacional: não dá para sortear o horário</td></tr>
<tr><td>Nível de evidência</td><td>Baixo a moderado: associação, não causa</td></tr></table>""",

        """<h2>O que reaproveitamos dos labs anteriores</h2>
<table><tr><th>Lab</th><th>Reaproveitado</th><th>Novo no LAB05</th></tr>
<tr><td>LAB01</td><td>Coleta automatizada via API; GitHub Projects</td><td>Mede um serviço em produção</td></tr>
<tr><td>LAB02</td><td>Desenho com hipóteses e variáveis</td><td>Estudo observacional, sem participantes</td></tr>
<tr><td>LAB03</td><td>GitHub Actions; disponibilidade e SLI</td><td>O Actions virou o instrumento</td></tr>
<tr><td>LAB04</td><td>Welch × Mann-Whitney; simulação de poder; semente fixa</td><td>Rodada como unidade; bootstrap por dia; sensibilidades</td></tr></table>""",

        f"""<h2>Dados coletados</h2>
<img class="grafico" style="max-height:300px" src="../resultados/figuras/cobertura.png">
<table style="margin-top:10px"><tr><th></th><th>Rodadas</th><th>Taxa de sucesso</th><th>Mediana</th><th>p95</th><th>Acima de 1 s</th></tr>
<tr><td>Horário comercial</td><td>{com['rodadas']}</td><td>{pct(com['taxa_sucesso'], 1)}</td><td>{ms(com['mediana_ms'])}</td><td>{ms(com['p95_ms'])}</td><td>{pct(com['acima_1s'], 1)}</td></tr>
<tr><td>Fora do horário</td><td>{fora['rodadas']}</td><td>{pct(fora['taxa_sucesso'], 1)}</td><td>{ms(fora['mediana_ms'])}</td><td>{ms(fora['p95_ms'])}</td><td>{pct(fora['acima_1s'], 1)}</td></tr></table>{aviso}""",

        """<h2>Latência ao longo do dia</h2>
<img class="grafico" src="../resultados/figuras/perfil_horario.png">""",

        f"""<h2>Teste da hipótese principal</h2>
<div class="cartoes">
<div class="cartao"><div class="numero">{num(p['razao_medianas'], 2)}</div><div class="rotulo">razão das medianas (comercial ÷ fora); IC 95%: {intervalo(p['razao_ic'], lambda v: num(v, 2))}</div></div>
<div class="cartao"><div class="numero">{p_txt(p['p_valor']).replace('p = ', '')}</div><div class="rotulo">p-valor do Mann-Whitney sobre as medianas das rodadas</div></div>
<div class="cartao"><div class="numero">{pct(p['prob_superioridade'])}</div><div class="rotulo">das comparações com a rodada comercial mais lenta (r = {num(p['r_rank_biserial'], 2)})</div></div>
</div>
<div class="destaque">{frase_curta(r)}. Efeito mínimo detectável com estes dados: {variacao(p['efeito_minimo_detectavel'])}.</div>{aviso}""",

        f"""<h2>Cauda, disponibilidade e sensibilidade</h2>
<p>p95: {ms(s['p95_comercial_ms'])} × {ms(s['p95_fora_ms'])} ({p_txt(s['holm']['p95'])}, Holm) · Sucesso: {pct(com['taxa_sucesso'], 1)} × {pct(fora['taxa_sucesso'], 1)}</p>
<table><tr><th>Cenário</th><th>Rodadas</th><th>Razão</th><th>p-valor</th></tr>{sens}</table>""",

        """<h2>Ameaças à validade</h2>
<table><tr><th>Tipo</th><th>Principal ameaça</th><th>O que fizemos</th></tr>
<tr><td>Conclusão</td><td>Requisições da mesma rodada e do mesmo dia não são independentes</td><td>Rodada como unidade; bootstrap por dia</td></tr>
<tr><td>Interna</td><td>Rede do coletor e carga da nuvem variam com o horário; agendamento falhou</td><td>Coleta na nuvem; execuções longas; declarado</td></tr>
<tr><td>Construto</td><td>Latência no cliente inclui rede; um endpoint leve; corte 09h–18h</td><td>Declarado; corte 08h–19h na sensibilidade</td></tr>
<tr><td>Externa</td><td>Um ponto de rede fora do Brasil; poucas semanas</td><td>Declarado como limite</td></tr></table>""",

        f"""<h2>Impacto para quem usa a API</h2>
<div class="cartoes">
<div class="cartao"><div class="numero">{num(abs(p['diferenca_ms']))} ms</div><div class="rotulo">a {'mais' if p['diferenca_ms'] > 0 else 'menos'} por consulta no horário comercial (mediana)</div></div>
<div class="cartao"><div class="numero">{num(abs(imp['minutos_extras_por_mes']))} min</div><div class="rotulo">por mês para um sistema que consulta 1 vez por minuto no horário comercial</div></div>
<div class="cartao"><div class="numero">{ms(imp['mediana_nuvem_ms'])}</div><div class="rotulo">mediana na nuvem, fora do Brasil, contra {ms(imp['mediana_piloto_ms'])} no piloto feito no Brasil</div></div>
</div>
<div class="destaque">Timeout pensado no p95, cache da PTAX e servidor perto da API trazem mais ganho que evitar o horário. Não dá para afirmar causa nem número de usuários afetados.</div>{aviso}""",

        f"""<h2>Conclusões</h2>
<ul><li>{frase_curta(r)}</li>
<li>Respostas com status 200: {pct(com['taxa_sucesso'], 1)} no horário comercial e {pct(fora['taxa_sucesso'], 1)} fora dele</li><li>Latência assimétrica, por isso mediana e p95</li>
<li>Expectativa do grupo:</li></ul>
<table style="font-size:17px">{expect}</table>
<p style="font-size:21px;margin-top:12px">Limites: observacional, um ponto de rede, um endpoint, coleta curta.</p>{aviso}""",
    ]


def montar_apresentacao(r: dict) -> str:
    slides = montar_slides(r)
    total = len(slides)
    corpo = "".join(_slide(c, i + 1, total, "capa" if i == 0 else "") for i, c in enumerate(slides))
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<title>Apresentação LAB05</title><style>{ESTILO_SLIDES}</style></head>'
            f'<body>{corpo}</body></html>')


# ---------------------------------------------------------------------------- roteiro

def montar_roteiro(r: dict) -> str:
    p, s, imp = r["principal"], r["secundarias"], r["impacto"]
    per = _por_periodo(r)
    com, fora = per["comercial"], per["fora_comercial"]
    cob = _cobertura_antes_depois()
    inicio, fim = (_data_br(d) for d in r["periodo_coleta"])
    parcial = eh_parcial(r)
    texto_depois = _texto_depois(cob)
    sentido = "mais lento" if (p["razao_medianas"] or 1) > 1 else "mais rápido"
    sobre_teste = (
        f"O Mann-Whitney deu {p_txt(p['p_valor'])}. Como é menor que 0,05, rejeitamos H0: as rodadas "
        f"do horário comercial tendem a ser {sentido}s." if p["rejeita_h0"] else
        f"O Mann-Whitney deu {p_txt(p['p_valor'])}. Como é maior que 0,05, não rejeitamos H0: essa "
        f"diferença pode ser acaso. E isso não quer dizer que não existe diferença: com esses dados, só "
        f"detectaríamos uma diferença de pelo menos {num((p['efeito_minimo_detectavel'] - 1) * 100)}%.")
    preliminar = (
        f" Um aviso: estes números ainda são preliminares, com {p['n_comercial']} rodadas comerciais "
        f"e {p['n_fora']} fora do horário, porque a coleta segue até {DATA_FIM_COLETA:%d/%m}."
        if parcial else "")

    falas = [
        ("Pedro", "Capa", "20 s",
         "Boa noite. Somos o Pedro, o Enrico e o Péricles. No LAB05, a gente quis responder a uma "
         "pergunta simples: a API de dados do Banco Central fica mais lenta no horário comercial?"),
        ("Pedro", "O software", "45 s",
         "A API SGS é o serviço oficial do Banco Central para consultar séries econômicas, como o dólar "
         "PTAX e a Selic. Ela é real e está em operação: em 19 de novembro respondeu com a cotação do "
         f"próprio dia. E tem alto impacto: as bibliotecas Python que consomem esses dados têm cerca de "
         f"{num(imp['downloads_pypi_mes'] / 1000)} mil downloads por mês, e a B3 liquida contratos "
         "futuros de moedas pela PTAX. O limite é que downloads não são usuários, e o Banco Central "
         "não publica quantas requisições a API recebe."),
        ("Pedro", "Pergunta e GQM", "45 s",
         "A pergunta é se o tempo de resposta muda entre o horário comercial, das 9h às 18h, e fora "
         "dele, em dias úteis. No GQM, abrimos isso em quatro questões: o tempo típico, medido pela "
         "mediana; os piores casos, pelo p95; a disponibilidade, pela taxa de sucesso; e se a diferença "
         "é significativa. A hipótese nula diz que os dois períodos têm a mesma distribuição. O teste é "
         "bicaudal porque o horário comercial pode ser mais lento, pela carga, ou mais rápido, pelo cache."),
        ("Enrico", "Como medimos", "45 s",
         "A gente mediu de fora, como um usuário comum. Um script em Python consulta o último valor do "
         "dólar e mede quanto tempo a resposta leva. Cada execução é uma rodada de 5 requisições, uma "
         "por segundo, e a rodada é a nossa unidade de análise, porque requisições do mesmo minuto não "
         "são independentes. A coleta roda no GitHub Actions, então a rede é sempre a mesma e a internet "
         "de casa não atrapalha. Respeitamos o limite de uma requisição por segundo e não coletamos "
         "dados pessoais."),
        ("Enrico", "Problema na coleta", "45 s",
         f"Aqui tivemos um problema real. Na primeira semana, o GitHub pulou a maior parte dos "
         f"agendamentos: vieram só {cob['rodadas_antes']} rodadas em {cob['dias_antes']} dias, quando "
         f"esperávamos cerca de 24 por dia. A gente percebeu contando as rodadas por dia. A correção foi "
         f"deixar cada execução ativa por quase 6 horas, com uma rodada a cada 10 minutos, e fazer cada "
         f"uma disparar a próxima. {texto_depois} Isso entra como "
         f"ameaça à validade interna, e está documentado."),
        ("Pedro", "Classificação", "40 s",
         "Classificamos o estudo como pesquisa aplicada, descritiva e quantitativa, feita em campo com "
         "medição instrumentada e longitudinal de curta duração. O ponto principal é o controle: é "
         "observacional, porque não dá para sortear o horário do dia. Por isso o nível de evidência é "
         "baixo a moderado: o estudo mostra associação com o horário, mas não a causa."),
        ("Péricles", "Reaproveitamento", "35 s",
         "Reaproveitamos bastante dos labs anteriores: a coleta automatizada via API e o GitHub "
         "Projects do LAB01, o GitHub Actions do LAB03, que aqui virou o próprio instrumento de medição, "
         "e principalmente o LAB04: a escolha entre Welch e Mann-Whitney e a simulação de poder. O que é "
         "novo é usar a rodada como unidade, o bootstrap por dia e as análises de sensibilidade."),
        ("Enrico", "Dados coletados", "40 s",
         f"Coletamos de {inicio} a {fim}. Nos dias úteis, ficaram {com['rodadas']} rodadas no horário "
         f"comercial e {fora['rodadas']} fora dele. A taxa de sucesso foi de {pct(com['taxa_sucesso'], 1)} "
         f"e {pct(fora['taxa_sucesso'], 1)}. Uma rodada inteira voltou com status 304, sem corpo, que "
         f"tiramos da latência. A mediana foi de {ms(com['mediana_ms'])} no horário comercial e "
         f"{ms(fora['mediana_ms'])} fora dele, e a média fica acima da mediana: a latência é assimétrica."),
        ("Péricles", "Latência ao longo do dia", "40 s",
         "Esse gráfico mostra cada rodada por hora do dia, e a linha liga as medianas. A faixa clara é o "
         "horário comercial. Ele serve para duas coisas: ver se o corte das 9h às 18h faz sentido e ver "
         "se as 13h, quando o Banco Central divulga a PTAX, se destacam. "
         "Apontar no gráfico as horas mais altas e mais baixas."),
        ("Péricles", "Teste", "50 s",
         f"Usamos o Mann-Whitney sobre as medianas das rodadas, escolhido no plano porque combina com a "
         f"nossa H0 e resiste a picos, como vimos no LAB04. A mediana das rodadas foi "
         f"{variacao(p['razao_medianas'])} no horário comercial, uma razão de {num(p['razao_medianas'], 2)}. "
         f"{sobre_teste}{preliminar}"),
        ("Péricles", "Cauda e sensibilidade", "40 s",
         f"Nas secundárias, o p95 foi de {ms(s['p95_comercial_ms'])} no horário comercial e "
         f"{ms(s['p95_fora_ms'])} fora dele, e a taxa de sucesso foi parecida. A tabela mostra se a "
         f"conclusão muda quando tiramos as 12h e 13h da PTAX, os dias com falha, quando mudamos o corte "
         f"para 8h às 19h, ou quando usamos um valor por dia. Se a razão se mantém, o resultado é mais "
         f"confiável."),
        ("Pedro", "Ameaças", "45 s",
         "Revisamos as ameaças com os dados. De conclusão: requisições da mesma rodada e do mesmo dia "
         "não são independentes, por isso a rodada e o bootstrap por dia. Interna: a carga da própria "
         "nuvem também muda com o horário, e o agendamento falhou, o que corrigimos. De construto: a "
         "latência no cliente inclui a rede, e medimos um único endpoint leve. Externa: medimos de um "
         "único ponto, fora do Brasil, por poucas semanas."),
        ("Péricles", "Impacto", "45 s",
         f"Para quem usa: no horário comercial, cada consulta esperou, em mediana, "
         f"{ms(abs(p['diferenca_ms']))} a {'mais' if p['diferenca_ms'] > 0 else 'menos'}. Para um sistema "
         f"que consulta uma vez por minuto, isso dá cerca de {num(abs(imp['minutos_extras_por_mes']))} "
         f"minutos por mês. Mas o dado mais interessante é outro: da nuvem, fora do Brasil, a mediana foi "
         f"{ms(imp['mediana_nuvem_ms'])}; no piloto, feito daqui, foi {ms(imp['mediana_piloto_ms'])}. A "
         f"localização do sistema parece pesar mais que o horário. O que não dá para afirmar é a causa "
         f"e quantos usuários são afetados."),
        ("Pedro", "Conclusões", "40 s",
         f"Resumindo: {frase_curta(r).lower()}. A API respondeu com status 200 em "
         f"{pct(com['taxa_sucesso'], 1)} e {pct(fora['taxa_sucesso'], 1)} das requisições, e a latência é "
         f"assimétrica, por isso mediana e p95. Comparamos com a expectativa que registramos antes da coleta, que está na "
         f"tabela. As limitações são o desenho observacional, um único ponto de rede, um endpoint e a "
         f"coleta curta. Obrigado."),
    ]
    tempo_total = sum(int(t.split()[0]) for _, _, t, _ in falas)
    tempos = {}
    for pessoa, _, t, _ in falas:
        tempos[pessoa] = tempos.get(pessoa, 0) + int(t.split()[0])
    tabela_tempos = "\n".join(f"| {pessoa} | {', '.join(str(i + 1) for i, f in enumerate(falas) if f[0] == pessoa)} "
                              f"| {seg // 60} min {seg % 60:02d} s |" for pessoa, seg in tempos.items())
    blocos = "\n\n".join(
        f"## Slide {i + 1}: {titulo}\n**{pessoa}** · cerca de {tempo}\n\n{fala}"
        for i, (pessoa, titulo, tempo, fala) in enumerate(falas))
    return f"""# Roteiro da apresentação — LAB05

**A API do Banco Central fica mais lenta no horário comercial?** · {len(falas)} slides ·
cerca de {tempo_total // 60} min {tempo_total % 60:02d} s, dentro dos 10 minutos.

- **Divisão:** a divisão segue o papel de cada um no projeto: Pedro (planejamento e método),
  Enrico (coleta) e Péricles (análise e impacto). Ela pode ser trocada à vontade.
- **Preparo:** o professor pode pedir a qualquer integrante que explique qualquer parte, então
  todos devem ler o roteiro inteiro.
- **Como usar:** as falas são um guia. Falem com as próprias palavras, mas mantenham os números.

| Quem | Slides | Tempo |
| --- | --- | --- |
{tabela_tempos}

---

{blocos}

---

## Se o professor perguntar

- **Por que a rodada é a unidade, e não a requisição?** As 5 requisições de uma rodada são feitas
  no mesmo minuto e medem o mesmo estado da rede. Contá-las como 5 amostras aumentaria o poder
  artificialmente. É a pseudorreplicação.
- **Por que Mann-Whitney, e não t de Welch?** A latência tem picos. No LAB04 vimos que, com cauda
  pesada, o Welch perde quase todo o poder. Na nossa simulação, o Mann-Whitney perdeu no máximo 2
  pontos de poder em relação ao melhor teste. O Welch no log entra como verificação.
- **Por que não é um experimento?** Não dá para manipular nem sortear o horário do dia. Só
  observamos o serviço como ele está.
- **O que é o 304?** É uma resposta "não modificado", sem corpo. Ela veio numa rodada inteira sem
  que pedíssemos cache. Tiramos da latência e contamos como resposta diferente de 200.
- **Por que medir da nuvem e não de casa?** A internet de casa fica mais lenta à noite, que é
  justamente o período "fora do comercial". Os dois efeitos se misturariam.
"""


# ---------------------------------------------------------------------------- PDF

ESTILO_DOCUMENTO = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif; font-size: 10.5pt;
  line-height: 1.5; color: #212529; }
h1 { font-size: 19pt; color: #1864ab; border-bottom: 2px solid #1864ab; padding-bottom: 6px; margin-top: 0; }
h2 { font-size: 14pt; color: #1864ab; margin-top: 22px; break-after: avoid; }
h3 { font-size: 11.5pt; margin-top: 16px; break-after: avoid; }
p, li { text-align: justify; }
blockquote { background: #fff4e6; border-left: 5px solid #d9480f; margin: 10px 0; padding: 6px 14px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9pt; break-inside: avoid; }
th, td { border: 1px solid #ced4da; padding: 4px 6px; text-align: left; vertical-align: top; }
th { background: #f1f3f5; }
img { width: 100%; break-inside: avoid; margin: 6px 0; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.8pt; background: #f1f3f5; padding: 0 3px; }
.bloco { break-inside: avoid; }
"""


def _markdown_para_html(texto: str, titulo: str, agrupar: bool = False) -> str:
    corpo = markdown.markdown(texto, extensions=["tables", "sane_lists"])
    if agrupar:
        partes = corpo.split("<h2>")
        corpo = partes[0] + "".join(f'<div class="bloco"><h2>{x}</div>' for x in partes[1:])
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo}</title>'
            f'<style>{ESTILO_DOCUMENTO}</style></head><body>{corpo}</body></html>')


def _navegador() -> str | None:
    for nome in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None


def _imprimir_pdf(html, pdf) -> bool:
    navegador = _navegador()
    if not navegador:
        print(f"Chromium não encontrado: {pdf.name} não foi gerado (o HTML está em {html.name}).")
        return False
    subprocess.run(
        [navegador, "--headless", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf}", html.as_uri()],
        check=True, capture_output=True, timeout=120)
    return True


def gerar(r: dict) -> None:
    PASTA_ENTREGAS.mkdir(exist_ok=True)
    relatorio = montar_relatorio(r)
    roteiro = montar_roteiro(r)
    arquivos = {
        "relatorio": (relatorio, _markdown_para_html(relatorio, "Relatório LAB05")),
        "roteiro": (roteiro, _markdown_para_html(roteiro, "Roteiro LAB05", agrupar=True)),
        "apresentacao": (None, montar_apresentacao(r)),
    }
    for nome, (texto_md, html) in arquivos.items():
        if texto_md is not None:
            (PASTA_ENTREGAS / f"{nome}.md").write_text(texto_md, encoding="utf-8")
        caminho_html = PASTA_ENTREGAS / f"{nome}.html"
        caminho_html.write_text(html, encoding="utf-8")
        if _imprimir_pdf(caminho_html, PASTA_ENTREGAS / f"{nome}.pdf"):
            caminho_html.unlink()
    print(f"Entregas geradas em {PASTA_ENTREGAS}.")
