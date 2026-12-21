# Monitoramento de Tarifas Hoteleiras em Niterói (Booking.com) — Observatório do Turismo

Pipeline em Python para coleta, consolidação e padronização de tarifas de hospedagem em Niterói (RJ) a partir do Booking.com, desenvolvido na DGI/SSAGI (SEPLAG Niterói) em apoio ao Observatório do Turismo de Niterói / Neltur.

## Por que eu fiz
Unifica os scripts de coleta e junção de períodos (`Junho`/`Julho` e `junção.py`) em uma estrutura reprodutível para acompanhar sazonalidade e oscilações mensais da rede hoteleira.

## Objetivo
Gerar bases organizadas de tarifas de hospedagem para subsidiar o painel temático do Observatório do Turismo, complementar ao painel de vínculos e empregos do setor.

## Estrutura
- `src/scraper_booking.py`: coleta com Playwright e BeautifulSoup.
- `src/consolidar_periodos.py`: consolidação de planilhas por período e deduplicação.
- `requirements.txt`: dependências Python.
