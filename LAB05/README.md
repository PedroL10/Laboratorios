# LAB05 — Experimento em Software Real

Laboratório mais aberto do semestre: o trio escolhe o software real, a pergunta de
pesquisa, o caminho do estudo e o formato final do documento e da apresentação.

Enunciado completo: [enunciado_lab05.md](enunciado_lab05.md).

Divisão de tarefas da Sprint 1 (Lab05S01): [DIVISAO_SPRINT1.md](DIVISAO_SPRINT1.md).

## Decisão do grupo

- **Software:** API SGS do Banco Central do Brasil (dados abertos — real, em operação,
  alto impacto; ver evidências com números e fontes em
  [docs/evidencias_criterios.md](docs/evidencias_criterios.md)).
- **Caminho:** medir o serviço de fora, coletando a latência de requisições HTTP à API,
  no máximo 1 por segundo.
- **Pergunta de pesquisa:** o tempo de resposta da API varia entre horário comercial
  (09h–18h) e fora do horário comercial, em dias úteis?

> A decisão original (PostgreSQL 15×17 com `pgbench` em Docker) foi trocada em
> 2026-11-19 por falta de Docker/permissão de admin na máquina de coleta — ver o
> histórico em [docs/decisao_software_caminho.md](docs/decisao_software_caminho.md).

Detalhes: [docs/decisao_software_caminho.md](docs/decisao_software_caminho.md) (decisão e ética) e
[docs/gqm_hipoteses_ameacas.md](docs/gqm_hipoteses_ameacas.md) (GQM, hipóteses e ameaças à validade).

## Entregas

- **Relatório:** [entregas/relatorio.pdf](entregas/relatorio.pdf) (fonte em [relatorio.md](entregas/relatorio.md))
- **Apresentação (10 min):** [entregas/apresentacao.pdf](entregas/apresentacao.pdf)
- **Roteiro da apresentação:** [entregas/roteiro.pdf](entregas/roteiro.pdf) (fonte em [roteiro.md](entregas/roteiro.md))

Os três documentos são gerados pelo código, com os números da análise. Se houver menos de 30
rodadas em algum período, eles saem marcados como **preliminares**.

## Como rodar

Dentro de `LAB05`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m analise --atualizar
```

O comando copia os dados mais recentes do branch `lab05-dados` para
[dados/coleta.csv](dados/coleta.csv), limpa os dados, roda os testes, gera os gráficos e as tabelas
em [resultados/](resultados/) e monta o relatório, a apresentação e o roteiro em
[entregas/](entregas/). Sem `--atualizar`, usa o `dados/coleta.csv` que já está na pasta. Os PDFs
precisam do Chromium instalado; sem ele, o comando deixa os arquivos em HTML.

## Status

- [x] Software escolhido, com evidências dos 3 critérios ([docs/evidencias_criterios.md](docs/evidencias_criterios.md))
- [x] Pergunta de pesquisa, GQM, hipóteses e ameaças ([docs/gqm_hipoteses_ameacas.md](docs/gqm_hipoteses_ameacas.md))
- [x] 7 categorias de pesquisa ([docs/categorias_pesquisa.md](docs/categorias_pesquisa.md); versão revisada no relatório)
- [x] Plano de coleta e coleta piloto ([docs/plano_coleta.md](docs/plano_coleta.md))
- [x] Plano de análise e simulação de poder ([docs/plano_analise.md](docs/plano_analise.md))
- [x] Análise, impacto, conclusões, relatório, apresentação e roteiro ([entregas/](entregas/))
- [ ] Coleta completa: contínua no GitHub Actions até 03/12/2026
  ([lab05-coleta.yml](../.github/workflows/lab05-coleta.yml)); depois, rodar
  `python -m analise --atualizar` para gerar a versão final

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| [analise/](analise/) | Análise completa: limpeza, testes, gráficos, impacto e geração das entregas |
| [dados/](dados/) | Coleta piloto e cópia da coleta completa (a original fica no branch `lab05-dados`) |
| [docs/](docs/) | Decisões, evidências, GQM, categorias, planos de coleta e de análise |
| [entregas/](entregas/) | Relatório, apresentação e roteiro (PDF) |
| [resultados/](resultados/) | Tabelas, `resultados.json` e figuras geradas pela análise |
| [scripts/](scripts/) | Coleta (`coletar_latencia_bcb.py`) e análise do piloto (`analisar_piloto.py`) |

Link do repositório/GitHub Projects: `<preencher>`
