import random
import re
import sys
import time
import openpyxl
import pandas as pd
import os
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from playwright.sync_api import sync_playwright

# Força o terminal a aceitar acentos e caracteres especiais no Windows
sys.stdout.reconfigure(encoding="utf-8")

# ─────────────────────────────────────────────
# CONFIGURAÇÃO DAS DATAS/PERÍODOS
# ─────────────────────────────────────────────
PERIODOS = [
    {
        "label": "Semana_Atual_17-18_Jul",
        "checkin": "2026-07-17",
        "checkout": "2026-07-18",
        "url_base": "https://www.booking.com/searchresults.pt-br.html?ss=Niter%C3%B3i&dest_id=-657134&dest_type=city&checkin=2026-07-17&checkout=2026-07-18&group_adults=1&no_rooms=1&group_children=0",
    },
    {
        "label": "Semana_Seguinte_24-25_Jul",
        "checkin": "2026-07-24",
        "checkout": "2026-07-25",
        "url_base": "https://www.booking.com/searchresults.pt-br.html?ss=Niter%C3%B3i&dest_id=-657134&dest_type=city&checkin=2026-07-24&checkout=2026-07-25&group_adults=1&no_rooms=1&group_children=0",
    },
    {
        "label": "3_Meses_20-21_Nov",
        "checkin": "2026-11-20",
        "checkout": "2026-11-21",
        "url_base": "https://www.booking.com/searchresults.pt-br.html?ss=Niter%C3%B3i&dest_id=-657134&dest_type=city&checkin=2026-11-20&checkout=2026-11-21&group_adults=1&no_rooms=1&group_children=0",
    },
]

PAGINAS_POR_PERIODO = 7


# ─────────────────────────────────────────────
# FUNÇÕES DE LIMPEZA
# ─────────────────────────────────────────────
def limpar_preco(texto):
    if not texto or "consulta" in texto.lower():
        return None
    numeros = re.sub(r"[^\d]", "", texto)
    return float(numeros) if numeros else None


def limpar_avaliacao(texto):
    if not texto or "Sem avaliação" in texto:
        return None
    try:
        # Procura o primeiro número decimal ou inteiro isolado (ex: 8.6 ou 8,6 ou 8)
        match = re.search(r"\d+([.,]\d+)?", texto)
        if match:
            nota = match.group().replace(",", ".")
            return float(nota)
        return None
    except Exception:
        return None


# ─────────────────────────────────────────────
# SCRAPER PRINCIPAL COM CLIQUE EXPANSIVO
# ─────────────────────────────────────────────
def raspar_periodo(page, periodo: dict, n_paginas: int = 5) -> list[dict]:
    hoteis = []
    label = periodo["label"]
    checkin = periodo["checkin"]
    checkout = periodo["checkout"]
    url_base = periodo["url_base"]

    print(f"\n[Acessando] {label}...")

    try:
        page.goto(url_base, wait_until="commit", timeout=60000)
        time.sleep(random.uniform(5.0, 7.0))
        page.wait_for_selector("body")

        cliques_realizados = 0
        max_cliques = n_paginas - 1
        tentativas_sem_botao = 0  # ← contador de falhas consecutivas

        while cliques_realizados < max_cliques:
            print(f"  [{label}] Scroll incremental (expansão {cliques_realizados + 1}/{max_cliques})...")

            for _ in range(15):  # mais scroll para garantir que o botão apareça
                page.evaluate("window.scrollBy(0, 400);")
                time.sleep(random.uniform(0.15, 0.3))

            # scroll até o fim absoluto da página
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight);")
            time.sleep(2.5)

            botao = page.locator(
                "button:has-text('Ver mais resultados'), "
                "button:has-text('ver mais'), "
                "button:has-text('Load more results')"  # fallback inglês
            ).first

            if botao.is_visible(timeout=5000):
                tentativas_sem_botao = 0  # reseta o contador
                print(f"    -> Botão detectado. Clicando (expansão {cliques_realizados + 1})...")
                try:
                    botao.scroll_into_view_if_needed()
                    time.sleep(random.uniform(0.5, 1.0))
                    botao.click(timeout=15000)
                    cliques_realizados += 1
                    # espera o AJAX do Booking terminar de injetar os novos cards
                    time.sleep(random.uniform(5.5, 8.0))
                except Exception as e:
                    print(f"    ⚠️ Falha no clique: {e}")
                    tentativas_sem_botao += 1
            else:
                tentativas_sem_botao += 1
                print(f"    ℹ️ Botão não visível (tentativa {tentativas_sem_botao}/3).")

            # só desiste se falhar 3 vezes CONSECUTIVAS
            if tentativas_sem_botao >= 3:
                print("    → Fim real da lista ou botão indisponível. Coletando...")
                break

        from bs4 import BeautifulSoup
        soup = BeautifulSoup(page.content(), "html.parser")
        cards = soup.find_all("div", {"data-testid": "property-card"})
        print(f"  🎉 Total de cards na tela: {len(cards)}")

        for card in cards:
            try:
                nome_el   = card.find("div",  {"data-testid": "title"})
                nota_el   = card.find("div",  {"data-testid": "review-score"})
                preco_el  = card.find("span", {"data-testid": "price-and-discounted-price"})
                loc_el    = card.find("span", {"data-testid": "address"})
                link_el   = card.find("a",    {"data-testid": "title-link"})

                nome       = nome_el.text.strip()  if nome_el  else "N/D"
                nota_txt   = nota_el.text.strip()  if nota_el  else "Sem avaliação"
                preco_txt  = preco_el.text.strip() if preco_el else "Preço sob consulta"
                localizacao = loc_el.text.strip()  if loc_el   else "Niterói"

                href = link_el["href"] if link_el and link_el.get("href") else ""
                link = href if href.startswith("http") else "https://www.booking.com" + href

                hoteis.append({
                    "Período":         label,
                    "Checkin":         checkin,
                    "Checkout":        checkout,
                    "Hotel":           nome,
                    "Avaliação_Texto": nota_txt,
                    "Nota":            limpar_avaliacao(nota_txt),
                    "Preço_Texto":     preco_txt,
                    "Preço_BRL":       limpar_preco(preco_txt),
                    "Localização":     localizacao,
                    "Link":            link,
                })
            except Exception:
                continue

    except Exception as e:
        print(f"  [Erro crítico no período {label}]: {e}")

    return hoteis


# ─────────────────────────────────────────────
# EXPORTAÇÃO EXCEL ESTILIZADA
# ─────────────────────────────────────────────
HEADER_FILL = PatternFill("solid", start_color="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Arial", size=10)
ALT_FILL = PatternFill("solid", start_color="DCE6F1")
BORDER = Border(
    bottom=Side(style="thin", color="AAAAAA"),
    right=Side(style="thin", color="DDDDDD"),
)


def formatar_aba(ws, df: pd.DataFrame):
    colunas = list(df.columns)

    for col_idx, col_name in enumerate(colunas, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_idx, row in enumerate(df.itertuples(index=False), start=2):
        for col_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = Font(name="Arial", size=9)
            cell.border = BORDER
            if row_idx % 2 == 0:
                cell.fill = ALT_FILL
            if colunas[col_idx - 1] == "Preço_BRL" and value:
                cell.number_format = "R$ #,##0"

    col_widths = {
        "Período": 28,
        "Checkin": 12,
        "Checkout": 12,
        "Hotel": 40,
        "Avaliação_Texto": 20,
        "Nota": 8,
        "Preço_Texto": 18,
        "Preço_BRL": 12,
        "Localização": 30,
        "Link": 50,
    }
    for col_idx, col_name in enumerate(colunas, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(
            col_name, 15
        )

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def salvar_excel(todos_dados: list[dict], caminho: str):
    df_all = pd.DataFrame(todos_dados)
    wb = openpyxl.Workbook()

    # Aba Geral
    ws_all = wb.active
    ws_all.title = "Todos_os_Períodos"
    formatar_aba(ws_all, df_all)

    # Abas por período
    for periodo in PERIODOS:
        label = periodo["label"]
        df_p = df_all[df_all["Período"] == label].reset_index(drop=True)
        if df_p.empty:
            continue
        ws = wb.create_sheet(title=label[:31])
        formatar_aba(ws, df_p)

    # Aba de Resumo
    ws_res = wb.create_sheet(title="Resumo_Comparativo")
    resumo_header = [
        "Período",
        "Checkin",
        "Checkout",
        "Total_Hotéis",
        "Preço_Mínimo_BRL",
        "Preço_Médio_BRL",
        "Preço_Máximo_BRL",
        "Nota_Média",
        "Hotéis_com_Preço",
    ]

    for col_idx, h in enumerate(resumo_header, start=1):
        cell = ws_res.cell(row=1, column=col_idx, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for row_idx, periodo in enumerate(PERIODOS, start=2):
        label = periodo["label"]
        df_p = df_all[df_all["Período"] == label]
        precos = df_p["Preço_BRL"].dropna()
        notas = df_p["Nota"].dropna()

        dados = [
            label,
            periodo["checkin"],
            periodo["checkout"],
            len(df_p),
            round(precos.min(), 2) if not precos.empty else None,
            round(precos.mean(), 2) if not precos.empty else None,
            round(precos.max(), 2) if not precos.empty else None,
            round(notas.mean(), 2) if not notas.empty else None,
            len(precos),
        ]
        for col_idx, val in enumerate(dados, start=1):
            cell = ws_res.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name="Arial", size=9)
            cell.border = BORDER
            if row_idx % 2 == 0:
                cell.fill = ALT_FILL

    for col_idx in range(1, len(resumo_header) + 1):
        ws_res.column_dimensions[get_column_letter(col_idx)].width = 22

    wb.save(caminho)
    print(f"\nExcel gerado com sucesso em: {caminho}")


# ─────────────────────────────────────────────
# GATILHO DE EXECUÇÃO
# ─────────────────────────────────────────────
def main():
    todos_dados = []
    print("Iniciando scraper Booking - Niteroi (Modo Temporizador Ativo)\n")

    with sync_playwright() as p:
        user_data_dir = os.path.join(os.getcwd(), "perfil_playwright_temp")
        print("Abrindo o navegador diretamente no Booking...")

        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized",
                "--ignore-certificate-errors",
                "--allow-running-insecure-content",
            ],
            viewport={"width": 1440, "height": 900},
            locale="pt-BR",
            timezone_id="America/Sao_Paulo",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        )

        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.set_default_navigation_timeout(90000)

        # 🚀 CORREÇÃO CRÍTICA: Força a navegação IMEDIATA antes do temporizador começar
        # Isso faz o aviso do Proxy saltar com o site real ao fundo, eliminando o about:blank
        try:
            print("Disparando rota inicial...")
            page.goto(PERIODOS[0]["url_base"], wait_until="commit")
        except Exception as e:
            # Ignora o erro inicial de rede porque sabemos que o proxy vai segurar a página até autenticar
            pass

        tempo_espera = 120
        print("\n" + "=" * 60)
        print(" 🛑 CRONÔMETRO ATIVADO: COLOQUE SEU LOGIN/SENHA NA TELA DO CHROME")
        print(f" Você tem {tempo_espera} segundos para se autenticar no Proxy.")
        print(" O script começará a raspar automaticamente assim que o tempo acabar.")
        print("=" * 60)

        # Contagem regressiva visual no terminal do VS Code
        for segundos_restantes in range(tempo_espera, 0, -1):
            if segundos_restantes % 10 == 0 or segundos_restantes <= 5:
                print(
                    f" ⏳ Tempo restante para autenticação: {segundos_restantes} segundos..."
                )
            time.sleep(1)

        print("\nTempo esgotado! Iniciando extração de dados em Niterói...")

        for i, periodo in enumerate(PERIODOS):
            print(f"\n{'='*55}")
            print(f"📅 Processando: {periodo['label']}")
            print(f"{'='*55}")

            dados = raspar_periodo(page, periodo, n_paginas=PAGINAS_POR_PERIODO)
            todos_dados.extend(dados)
            print(f"  -> Sucesso: {len(dados)} hoteis catalogados")

            if i < len(PERIODOS) - 1:
                time.sleep(random.uniform(6.0, 10.0))

        context.close()

    if todos_dados:
        print(f"\n📊 Total Geral Coletado: {len(todos_dados)} registros")
        salvar_excel(todos_dados, "hoteis_niteroi_booking.xlsx")
    else:
        print("\n⚠️ Nenhuma informacao foi capturada.")
        
if __name__ == "__main__":
    main()

