from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill


def ler_planilhas(arquivos: list[Path]) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for arq in arquivos:
        if not arq.exists():
            continue
        df = pd.read_excel(arq)
        df["arquivo_origem"] = arq.name
        frames.append(df)

    if not frames:
        raise FileNotFoundError("Nenhuma planilha válida encontrada para consolidar.")

    return pd.concat(frames, ignore_index=True)


def consolidar(df: pd.DataFrame) -> pd.DataFrame:
    if "preco_brl" in df.columns:
        df["preco_brl"] = pd.to_numeric(df["preco_brl"], errors="coerce")

    chaves = [c for c in ["hotel", "periodo", "checkin", "checkout", "preco_brl"] if c in df.columns]
    if chaves:
        df = df.drop_duplicates(subset=chaves, keep="last")

    ordenacao = [c for c in ["periodo", "checkin", "hotel"] if c in df.columns]
    if ordenacao:
        df = df.sort_values(ordenacao, na_position="last")

    return df.reset_index(drop=True)


def estilizar_xlsx(caminho: Path) -> None:
    wb = load_workbook(caminho)
    ws = wb.active
    ws.freeze_panes = "A2"

    cabecalho_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    cabecalho_fonte = Font(color="FFFFFF", bold=True)

    for cell in ws[1]:
        cell.fill = cabecalho_fill
        cell.font = cabecalho_fonte

    wb.save(caminho)


def main() -> None:
    parser = argparse.ArgumentParser(description="Consolida planilhas mensais/avulsas do Booking em base única.")
    parser.add_argument("arquivos", nargs="+", type=Path, help="Arquivos .xlsx (ex.: hoteis_fev.xlsx hoteis_marco.xlsx)")
    parser.add_argument("--saida", type=Path, default=Path("data/processed/hoteis_niteroi_consolidado.xlsx"))
    args = parser.parse_args()

    bruto = ler_planilhas(args.arquivos)
    limpo = consolidar(bruto)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    limpo.to_excel(args.saida, index=False)
    estilizar_xlsx(args.saida)
    print(f"Consolidado ({len(limpo)} linhas) em: {args.saida}")


if __name__ == "__main__":
    main()