# Monitoramento de Tarifas Hoteleiras em Niterói (Booking.com) — Observatório do Turismo

Pipeline em Python para coleta, consolidação e padronização de tarifas de hospedagem em Niterói (RJ) a partir do Booking.com, desenvolvido no âmbito da Diretoria de Gestão de Inteligência (DGI/SSAGI — SEPLAG Niterói) em apoio ao Observatório do Turismo de Niterói / Neltur.

## Painel Interativo (Power BI)

- **Acesso ao painel:** [Abrir Observatório do Turismo — Hotéis e Hostels (Power BI)](https://app.powerbi.com/view?r=eyJrIjoiMmU0YTAyYzYtM2MyOS00NWNmLWE2OGUtYzcxNDg4ZWFmNDg1IiwidCI6ImRiM2MxYzY5LWUyOGMtNDNkNy04ZTFhLTk1ODNlOWU5OGE1MSJ9)
- *Última coleta exibida no painel:* 18/11/2026

![Painel Observatório do Turismo — Hotéis e Hostels em Niterói](docs/painel_tarifas_niteroi.png)

### O que o painel monitora
- **Média de Preço por Período (ago/2026 – abr/2027):** comparação entre diárias de **terça-feira** e **sábado**, evidenciando oscilações mensais e picos sazonais (como a média de R$ 490 na terça de fevereiro/2027).
- **Valor Médio por Tipo de Hospedagem:** Hotel (R$ 369), Pousada (R$ 226) e Hostel (R$ 101).
- **Mínimo e Máximo de Preço por Estabelecimento:** rankings interativos com filtros por *Nome do Hotel*, *Tipo de Hospedagem* e *Período Analisado*.

## Por que eu fiz
Durante o estágio na DGI/SSAGI, o acompanhamento da rede hoteleira dependia de consultas pontuais e difíceis de comparar entre meses. Este projeto transforma coletas avulsas em uma base histórica estruturada e comparável, unificando os scripts de raspagem (`Junho`/`Julho`) e a junção de períodos (`junção.py`).

## Objetivo
Gerar séries organizadas de preços de hospedagem ao longo do ano para identificar sazonalidade, oscilações mensais e diferenças entre dias úteis e fins de semana, fortalecendo a produção de evidências para o planejamento público do turismo em Niterói.

## Estrutura do repositório
- `src/scraper_booking.py`: coleta automatizada com Playwright e BeautifulSoup.
- `src/consolidar_periodos.py`: unificação de planilhas por período, tratamento de duplicidades e exportação estilizada em Excel.
- `docs/painel_tarifas_niteroi.png`: captura de referência do painel publicado no Power BI.
- `requirements.txt`: dependências Python.

## Limitações e boas práticas
- A estrutura HTML do Booking.com pode sofrer alterações, exigindo ajuste pontual de seletores CSS.
- Arquivos brutos, perfis temporários de navegador e cache ficam fora do versionamento via `.gitignore`.
- Uso voltado a pesquisa e apoio ao planejamento público.
