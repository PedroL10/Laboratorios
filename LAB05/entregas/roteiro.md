# Roteiro da apresentação — LAB05

**A API do Banco Central fica mais lenta no horário comercial?** · 14 slides ·
cerca de 9 min 35 s, dentro dos 10 minutos.

- **Divisão:** a divisão segue o papel de cada um no projeto: Pedro (planejamento e método),
  Enrico (coleta) e Péricles (análise e impacto). Ela pode ser trocada à vontade.
- **Preparo:** o professor pode pedir a qualquer integrante que explique qualquer parte, então
  todos devem ler o roteiro inteiro.
- **Como usar:** as falas são um guia. Falem com as próprias palavras, mas mantenham os números.

| Quem | Slides | Tempo |
| --- | --- | --- |
| Pedro | 1, 2, 3, 6, 12, 14 | 3 min 55 s |
| Enrico | 4, 5, 8 | 2 min 10 s |
| Péricles | 7, 9, 10, 11, 13 | 3 min 30 s |

---

## Slide 1: Capa
**Pedro** · cerca de 20 s

Boa noite. Somos o Pedro, o Enrico e o Péricles. No LAB05, a gente quis responder a uma pergunta simples: a API de dados do Banco Central fica mais lenta no horário comercial?

## Slide 2: O software
**Pedro** · cerca de 45 s

A API SGS é o serviço oficial do Banco Central para consultar séries econômicas, como o dólar PTAX e a Selic. Ela é real e está em operação: em 19 de novembro respondeu com a cotação do próprio dia. E tem alto impacto: as bibliotecas Python que consomem esses dados têm cerca de 82 mil downloads por mês, e a B3 liquida contratos futuros de moedas pela PTAX. O limite é que downloads não são usuários, e o Banco Central não publica quantas requisições a API recebe.

## Slide 3: Pergunta e GQM
**Pedro** · cerca de 45 s

A pergunta é se o tempo de resposta muda entre o horário comercial, das 9h às 18h, e fora dele, em dias úteis. No GQM, abrimos isso em quatro questões: o tempo típico, medido pela mediana; os piores casos, pelo p95; a disponibilidade, pela taxa de sucesso; e se a diferença é significativa. A hipótese nula diz que os dois períodos têm a mesma distribuição. O teste é bicaudal porque o horário comercial pode ser mais lento, pela carga, ou mais rápido, pelo cache.

## Slide 4: Como medimos
**Enrico** · cerca de 45 s

A gente mediu de fora, como um usuário comum. Um script em Python consulta o último valor do dólar e mede quanto tempo a resposta leva. Cada execução é uma rodada de 5 requisições, uma por segundo, e a rodada é a nossa unidade de análise, porque requisições do mesmo minuto não são independentes. A coleta roda no GitHub Actions, então a rede é sempre a mesma e a internet de casa não atrapalha. Respeitamos o limite de uma requisição por segundo e não coletamos dados pessoais.

## Slide 5: Problema na coleta
**Enrico** · cerca de 45 s

Aqui tivemos um problema real. Na primeira semana, o GitHub pulou a maior parte dos agendamentos: vieram só 15 rodadas em 7 dias, quando esperávamos cerca de 24 por dia. A gente percebeu contando as rodadas por dia. A correção foi deixar cada execução ativa por quase 6 horas, com uma rodada a cada 10 minutos, e fazer cada uma disparar a próxima. Com a correção, a coleta passa a fazer 144 rodadas por dia. Isso entra como ameaça à validade interna, e está documentado.

## Slide 6: Classificação
**Pedro** · cerca de 40 s

Classificamos o estudo como pesquisa aplicada, descritiva e quantitativa, feita em campo com medição instrumentada e longitudinal de curta duração. O ponto principal é o controle: é observacional, porque não dá para sortear o horário do dia. Por isso o nível de evidência é baixo a moderado: o estudo mostra associação com o horário, mas não a causa.

## Slide 7: Reaproveitamento
**Péricles** · cerca de 35 s

Reaproveitamos bastante dos labs anteriores: a coleta automatizada via API e o GitHub Projects do LAB01, o GitHub Actions do LAB03, que aqui virou o próprio instrumento de medição, e principalmente o LAB04: a escolha entre Welch e Mann-Whitney e a simulação de poder. O que é novo é usar a rodada como unidade, o bootstrap por dia e as análises de sensibilidade.

## Slide 8: Dados coletados
**Enrico** · cerca de 40 s

Coletamos de 26/11/2026 a 02/12/2026. Nos dias úteis, ficaram 2 rodadas no horário comercial e 6 fora dele. A taxa de sucesso foi de 100,0% e 85,7%. Uma rodada inteira voltou com status 304, sem corpo, que tiramos da latência. A mediana foi de 791 ms no horário comercial e 645 ms fora dele, e a média fica acima da mediana: a latência é assimétrica.

## Slide 9: Latência ao longo do dia
**Péricles** · cerca de 40 s

Esse gráfico mostra cada rodada por hora do dia, e a linha liga as medianas. A faixa clara é o horário comercial. Ele serve para duas coisas: ver se o corte das 9h às 18h faz sentido e ver se as 13h, quando o Banco Central divulga a PTAX, se destacam. Apontar no gráfico as horas mais altas e mais baixas.

## Slide 10: Teste
**Péricles** · cerca de 50 s

Usamos o Mann-Whitney sobre as medianas das rodadas, escolhido no plano porque combina com a nossa H0 e resiste a picos, como vimos no LAB04. A mediana das rodadas foi 24% mais alta no horário comercial, uma razão de 1,24. O Mann-Whitney deu p = 0,286. Como é maior que 0,05, não rejeitamos H0: essa diferença pode ser acaso. E isso não quer dizer que não existe diferença: com esses dados, só detectaríamos uma diferença de pelo menos 62%. Um aviso: estes números ainda são preliminares, com 2 rodadas comerciais e 6 fora do horário, porque a coleta segue até 03/12.

## Slide 11: Cauda e sensibilidade
**Péricles** · cerca de 40 s

Nas secundárias, o p95 foi de 1.307 ms no horário comercial e 869 ms fora dele, e a taxa de sucesso foi parecida. A tabela mostra se a conclusão muda quando tiramos as 12h e 13h da PTAX, os dias com falha, quando mudamos o corte para 8h às 19h, ou quando usamos um valor por dia. Se a razão se mantém, o resultado é mais confiável.

## Slide 12: Ameaças
**Pedro** · cerca de 45 s

Revisamos as ameaças com os dados. De conclusão: requisições da mesma rodada e do mesmo dia não são independentes, por isso a rodada e o bootstrap por dia. Interna: a carga da própria nuvem também muda com o horário, e o agendamento falhou, o que corrigimos. De construto: a latência no cliente inclui a rede, e medimos um único endpoint leve. Externa: medimos de um único ponto, fora do Brasil, por poucas semanas.

## Slide 13: Impacto
**Péricles** · cerca de 45 s

Para quem usa: no horário comercial, cada consulta esperou, em mediana, 152 ms a mais. Para um sistema que consulta uma vez por minuto, isso dá cerca de 29 minutos por mês. Mas o dado mais interessante é outro: da nuvem, fora do Brasil, a mediana foi 718 ms; no piloto, feito daqui, foi 210 ms. A localização do sistema parece pesar mais que o horário. O que não dá para afirmar é a causa e quantos usuários são afetados.

## Slide 14: Conclusões
**Pedro** · cerca de 40 s

Resumindo: sem diferença significativa (p = 0,286). A API respondeu com status 200 em 100,0% e 85,7% das requisições, e a latência é assimétrica, por isso mediana e p95. Comparamos com a expectativa que registramos antes da coleta, que está na tabela. As limitações são o desenho observacional, um único ponto de rede, um endpoint e a coleta curta. Obrigado.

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
