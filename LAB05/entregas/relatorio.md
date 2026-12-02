# Latência da API de dados do Banco Central ao longo do dia

**LAB05 — Experimento em software real** · Laboratório de Experimentação de Software ·
Engenharia de Software, 6º período · Prof. Danilo Maia

**Grupo:** Pedro (Planejamento e Método), Enrico Bessa (Instrumentação e Operação) e Péricles
Pires (Análise e Impacto) · Versão de 02/12/2026 · Repositório: https://github.com/PedroL10/Laboratorios/tree/master/LAB05

> **Resultado preliminar.** Esta versão usa os dados coletados até 02/12/2026: 2
> rodadas no horário comercial e 6 fora dele, em dias úteis. O plano pede pelo menos
> 30 rodadas em cada período. A coleta continua até
> 03/12/2026, e o comando `python -m analise --atualizar` refaz a análise e este
> relatório com os dados novos.

## Resumo

Medimos de fora, como um usuário comum, o tempo de resposta da API SGS do Banco Central, usada
para consultar a cotação do dólar, a Selic e outros indicadores. A pergunta era se a API fica
mais lenta no horário comercial (09h–18h) do que fora dele, em dias úteis. Uma automação no
GitHub Actions fez rodadas de 5 requisições ao longo do dia, entre 26/11/2026 e 02/12/2026, somando
15 rodadas e 75 requisições. No horário comercial, a mediana das rodadas foi 784 ms, contra 632 ms fora dele: 24% mais alta. O Mann-Whitney não rejeitou H0 (p = 0,286, α = 0,05): a diferença pode ser acaso. Com 2 e 6 rodadas, o estudo só detectaria, com 80% de poder, uma diferença de pelo menos 62%.
A taxa de sucesso foi de 100,0% no horário comercial e
85,7% fora dele. O estudo é observacional: mostra associação com o
horário, não a causa.

## 1. O software: real, em operação e de alto impacto

O SGS (Sistema Gerenciador de Séries Temporais) é o sistema oficial do Banco Central do Brasil
(BCB) para publicar séries econômicas. A API REST responde em
`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados`. Todas as fontes abaixo foram
acessadas em 19/11/2026.

| Critério | Evidência | Fonte |
| --- | --- | --- |
| Real | API oficial do BCB, documentada no Portal de Dados Abertos. O Plano de Dados Abertos 2025–2027 cita o SGS como sistema de publicação das bases do banco. | dadosabertos.bcb.gov.br; Plano de Dados Abertos do BCB |
| Em operação | Em 19/11/2026 a API devolveu a PTAX do próprio dia (R$ 5,8889). O portal tem 4.261 conjuntos de dados, e o BCB mudou as regras de consulta em 26/03/2025. | api.bcb.gov.br; API do portal (CKAN) |
| Alto impacto | As bibliotecas que consomem os dados do BCB somam 82.232 downloads por mês no PyPI (78.019 da `python-bcb`) e 23.529 por ano no CRAN. A PTAX, série 1, é a referência da B3 para liquidar contratos futuros de moedas. | pypistats.org; cranlogs; Ofício B3 022/2025 |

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
maior parte das execuções: foram 15 rodadas em 7 dias, cerca
de 2,1 por dia, em vez de 24. Em 02/12/2026 a coleta passou a usar
execuções longas, de até 5h40, com uma rodada a cada 10 minutos, e cada execução dispara a
seguinte. Com a correção, a coleta passa a fazer 144 rodadas por dia.

**Ética:** no máximo 1 requisição por segundo e só 30 por hora; nenhum dado pessoal (a série é um
indicador público); o domínio `api.bcb.gov.br` não tem `robots.txt` (resposta HTTP 404).

**Limpeza dos dados**, na ordem do plano de análise:

| Etapa | Quantidade |
| --- | --- |
| Linhas no CSV | 75 |
| Coletadas no GitHub Actions | 75 |
| Em dias úteis | 45 |
| Com status 200 (usadas na latência) | 40 |
| Rodadas em dias úteis | 9 |
| Rodadas com pelo menos 3 respostas 200 (unidade de análise) | 8 |

Entre todas as requisições na nuvem: 70 com status 200, 5 com status 304. O status 304 ("não modificado") apareceu numa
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
| Tempo | Longitudinal, de curta duração | Medições repetidas de 26/11/2026 a 02/12/2026; não capta sazonalidade nem fim de mês. |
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

| Medida (dias úteis) | Horário comercial | Fora do horário comercial |
| --- | --- | --- |
| Rodadas | 2 | 6 |
| Requisições | 10 | 35 |
| Taxa de sucesso (status 200) | 100,0% | 85,7% |
| Mediana da latência | 791 ms | 645 ms |
| Média da latência | 811 ms | 639 ms |
| p95 da latência | 1.307 ms | 869 ms |
| Máximo | 1.631 ms | 1.227 ms |
| Requisições acima de 1 s | 10,0% | 3,3% |
| Mediana das rodadas (M3) | 784 ms | 632 ms |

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

No horário comercial, a mediana das rodadas foi 784 ms, contra 632 ms fora dele: 24% mais alta. O Mann-Whitney não rejeitou H0 (p = 0,286, α = 0,05): a diferença pode ser acaso. Com 2 e 6 rodadas, o estudo só detectaria, com 80% de poder, uma diferença de pelo menos 62%.

| Medida | Valor |
| --- | --- |
| Rodadas (comercial × fora) | 2 × 6 |
| Mann-Whitney | U = 10,0, p = 0,286 |
| Razão das medianas (comercial ÷ fora) | 1,24 (IC 95%: 1,00 a 1,53) |
| Diferença das medianas | 152 ms (IC 95%: -0 ms a 314 ms) |
| Probabilidade de superioridade | 83% das comparações têm a rodada comercial mais lenta |
| r de rank-biserial | 0,67 (grande) |
| Verificação: t de Welch no log | p = 0,291; razão das médias geométricas 1,31 |
| Efeito mínimo detectável (80% de poder) | 62% mais alta |

O efeito mínimo detectável usa a variação real entre as rodadas coletadas. No plano de análise, a
simulação calibrada com o piloto previa detectar 20% com cerca de 80% de poder usando 90 e 150
rodadas.

### 4.4 Cauda, disponibilidade e sensibilidade (Q2 e Q3)

- **p95:** 1.307 ms no horário comercial e 869 ms fora dele.
  Diferença com IC 95% de -253 ms a 825 ms; permutação,
  p = 0,259; ajustado por Holm, p = 0,519.
- **Taxa de sucesso:** 100,0% × 85,7%
  (teste exato de Fisher, p = 0,571; ajustado por Holm, p = 0,571).

| Cenário | Teste | Rodadas | Razão das medianas | p-valor |
| --- | --- | --- | --- | --- |
| Principal (todas as rodadas de dias úteis) | Mann-Whitney (rodadas) | 2 × 6 | 1,24 | p = 0,286 |
| Sem as rodadas das 12h e 13h (PTAX) | Mann-Whitney (rodadas) | 2 × 6 | 1,24 | p = 0,286 |
| Sem os dias com alguma falha | Mann-Whitney (rodadas) | 1 × 5 | 1,01 | não calculado (dados insuficientes) |
| Horário comercial de 08h a 19h | Mann-Whitney (rodadas) | 3 × 5 | 1,13 | p = 0,071 |
| Um valor por dia e período | Wilcoxon pareado por dia | 2 × 2 | 1,27 | não calculado (dados insuficientes) |

A conclusão é mais confiável quando a razão e a decisão se mantêm nos cenários. Com poucos dados,
alguns cenários ainda não têm rodadas suficientes para o teste.

### 4.5 A expectativa do grupo se confirmou?

| Expectativa (26/11/2026) | Resultado | Avaliação |
| --- | --- | --- |
| Horário comercial mais lento | Razão das medianas: 1,24 | Inconclusivo: mesma direção, mas sem significância |
| Diferença de mediana de até 20% | Diferença: 24% mais alta | Não confirmado: diferença maior que 20% |
| Diferença maior no p95 do que na mediana | p95: 439 ms × mediana: 152 ms | Confirmado |
| Taxa de sucesso igual, perto de 100% | 100,0% × 85,7% | Confirmado |

## 5. Ameaças à validade (revisadas com os dados)

| Tipo | Ameaça | Mitigação | Situação depois da coleta |
| --- | --- | --- | --- |
| Conclusão | Requisições da mesma rodada não são independentes | Rodada como unidade de análise | Mitigada |
| Conclusão | Rodadas do mesmo dia se parecem | Bootstrap por dia e Wilcoxon pareado por dia | Parcial |
| Conclusão | Pouco poder | Coleta contínua; efeito mínimo detectável relatado | Ainda presente: só 2 rodadas comerciais |
| Conclusão | Múltiplas comparações | Uma hipótese principal; Holm nas secundárias | Mitigada |
| Interna | Rede de casa mais lenta à noite | Coleta no GitHub Actions | Mitigada |
| Interna | Carga da nuvem também varia com o horário | Declarada; não há como separar | Aceita |
| Interna | Divulgação da PTAX por volta das 13h | Cenário sem 12h e 13h | Verificada na sensibilidade |
| Interna | Agendamento irregular do GitHub | Contagem de rodadas por dia; execuções longas desde 02/12 | **Ocorreu**: 15 rodadas em 7 dias; corrigido |
| Interna | Respostas anômalas da API | Registro do status; status 304 fora da latência | Ocorreu uma rodada com 304 |
| Construto | Latência no cliente inclui rede, DNS e TLS | Declarado: medimos a experiência de quem consome | Aceita |
| Construto | Um único endpoint leve (40 bytes) | Declarado como limite | Aceita |
| Construto | Corte 09h–18h arbitrário | Perfil hora a hora e corte 08h–19h | Verificada na sensibilidade |
| Externa | Um único ponto de rede, fora do Brasil | Declarado; ver comparação com o piloto | Aceita |
| Externa | Poucas semanas no fim do ano | Declarado | Aceita |

## 6. Impacto para quem usa a API

- **Por consulta:** no horário comercial, cada consulta esperou, em mediana,
  152 ms a mais que fora dele.
- **Para um sistema típico:** um sistema que atualiza uma cotação uma vez por minuto faz
  540 consultas no horário comercial de um dia útil. Com essa diferença,
  ele esperaria 82 segundos a
  mais por dia, cerca de
  29 minutos por mês.
- **Consultas lentas:** a cada 1.000 consultas, 100 passaram de
  1 s no horário comercial e 33 fora dele. Um segundo é o limite
  em que a espera deixa de parecer imediata para quem está usando um sistema.
- **A origem da consulta pesou mais que o horário:** o piloto, feito de uma rede doméstica no
  Brasil, teve mediana de 210 ms; a coleta na nuvem do GitHub, fora do
  Brasil, ficou em 718 ms. A comparação é só indicativa (outro dia, outra
  rede, 10 requisições), mas sugere que hospedar o sistema perto da API importa mais do que evitar
  o horário comercial.

**Recomendação prática:** quem integra a API deve configurar timeout e novas tentativas pensando
no p95 (1.307 ms), e não na mediana, e guardar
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

**O que o estudo mostrou:** No horário comercial, a mediana das rodadas foi 784 ms, contra 632 ms fora dele: 24% mais alta. O Mann-Whitney não rejeitou H0 (p = 0,286, α = 0,05): a diferença pode ser acaso. Com 2 e 6 rodadas, o estudo só detectaria, com 80% de poder, uma diferença de pelo menos 62%. A API respondeu com sucesso em
100,0% e 85,7% das requisições, e a latência é
assimétrica, com uma cauda que chega a 1.631 ms.

**O que isso significa para quem usa:** a diferença entre os períodos é pequena perto da variação de uma consulta para outra e da distância até o servidor. Planejar timeout, cache e localização do sistema traz mais ganho do que evitar o horário comercial.

**Limitações:** estudo observacional; um único ponto de rede; um único endpoint leve; coleta curta,
no fim do ano; e, nesta versão, poucas rodadas por período, porque o agendamento do GitHub pulou a maior parte das execuções da primeira semana.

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
