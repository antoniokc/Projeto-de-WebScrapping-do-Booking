from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


@dataclass(frozen=True)
class JanelaColeta:
    periodo: str
    tipo_dia: str  # ex.: "util", "fds"
    checkin: str
    checkout: str
    url: str


def limpar_preco(texto: str | None) -> float | None:
    if not texto:
        return None
    digitos = re.sub(r"[^\d,]", "", texto).replace(",", ".")
    try:
        return float(digitos) if digitos else None
    except ValueError:
        return None


def parsear_html_booking(html: str, janela: JanelaColeta) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select('[data-testid="property-card"]')
    registros: list[dict] = []

    for card in cards:
        nome_el = card.select_one('[data-testid="title"]')
        preco_el = card.select_one('[data-testid="price-and-discounted-price"]')
        nota_el = card.select_one('[data-testid="review-score"]')

        registros.append(
            {
                "municipio": "Niterói",
                "periodo": janela.periodo,
                "tipo_dia": janela.tipo_dia,
                "checkin": janela.checkin,
                "checkout": janela.checkout,
                "hotel": nome_el.get_text(strip=True) if nome_el else None,
                "preco_raw": preco_el.get_text(strip=True) if preco_el else None,
                "preco_brl": limpar_preco(preco_el.get_text(" ", strip=True) if preco_el else None),
                "avaliacao_raw": nota_el.get_text(" ", strip=True) if nota_el else None,
                "coletado_em": datetime.now().isoformat(timespec="seconds"),
                "url_origem": janela.url,
            }
        )

    return registros


def coletar_janela(janela: JanelaColeta, user_data_dir: Path, headless: bool = True) -> pd.DataFrame:
    user_data_dir.mkdir(parents=True, exist_ok=True)
    registros: list[dict] = []

    with sync_playwright() as p:
        contexto = p.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=headless,
            locale="pt-BR",
        )
        pagina = contexto.new_page()
        pagina.goto(janela.url, wait_until="domcontentloaded", timeout=60000)
        pagina.wait_for_timeout(4000)

        # Rolagem simples para carregar cards lazy-loaded
        for _ in range(5):
            pagina.mouse.wheel(0, 2500)
            pagina.wait_for_timeout(1200)

        html = pagina.content()
        registros = parsear_html_booking(html, janela)
        contexto.close()

    return pd.DataFrame(registros)


def carregar_janelas_csv(caminho_csv: Path) -> list[JanelaColeta]:
    df = pd.read_csv(caminho_csv)
    colunas = {"periodo", "tipo_dia", "checkin", "checkout", "url"}
    faltantes = colunas - set(df.columns)
    if faltantes:
        raise ValueError(f"CSV sem colunas obrigatórias: {sorted(faltantes)}")

    return [
        JanelaColeta(
            periodo=str(row["periodo"]).strip(),
            tipo_dia=str(row["tipo_dia"]).strip(),
            checkin=str(row["checkin"]).strip(),
            checkout=str(row["checkout"]).strip(),
            url=str(row["url"]).strip(),
        )
        for _, row in df.iterrows()
    ]


def executar_coleta(janelas: Iterable[JanelaColeta], saida_dir: Path, user_data_dir: Path, headless: bool) -> Path:
    saida_dir.mkdir(parents=True, exist_ok=True)
    frames: list[pd.DataFrame] = []

    for janela in janelas:
        df = coletar_janela(janela, user_data_dir=user_data_dir, headless=headless)
        frames.append(df)

    consolidado = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    arquivo_saida = saida_dir / f"booking_niteroi_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    consolidado.to_excel(arquivo_saida, index=False)
    return arquivo_saida


def main() -> None:
    parser = argparse.ArgumentParser(description="Coletor unificado de tarifas do Booking.com para Niterói.")
    parser.add_argument("--janelas", type=Path, required=True, help="CSV com periodo, tipo_dia, checkin, checkout, url")
    parser.add_argument("--saida", type=Path, default=Path("data/processed"), help="Pasta de saída")
    parser.add_argument("--perfil", type=Path, default=Path(".playwright_profile"), help="Perfil temporário fora do Git")
    parser.add_argument("--visivel", action="store_true", help="Abre o navegador (não-headless)")
    args = parser.parse_args()

    janelas = carregar_janelas_csv(args.janelas)
    destino = executar_coleta(janelas, args.saida, args.perfil, headless=not args.visivel)
    print(f"Salvo em: {destino}")


if __name__ == "__main__":
    main()