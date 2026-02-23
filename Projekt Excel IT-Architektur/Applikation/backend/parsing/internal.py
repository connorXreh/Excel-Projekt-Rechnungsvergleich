from pathlib import Path
import pandas as pd
from .utils import extract_email, parse_date_any
 
def load_internal_preview(xlsx_path: Path, sheet_name: str | None = None) -> pd.DataFrame:
    """
    Rückgabe: DataFrame mit Spalten:
      email, start_date, end_date, price, source_file
    """
    xlsx_path = Path(xlsx_path)
    xl = pd.ExcelFile(xlsx_path, engine="openpyxl")
    if sheet_name is None:
        cand = [s for s in xl.sheet_names if str(s).lower().startswith("preview_invoice")]
        if not cand:
            raise ValueError("Kein Sheet gefunden, das mit 'preview_invoice' beginnt.")
        sheet_name = cand[0]
 
    df = pd.read_excel(xlsx_path, sheet_name=sheet_name, engine="openpyxl")
 
    # E-Mail aus 'Product' extrahieren
    if "Product" not in df.columns:
        raise ValueError("Spalte 'Product' fehlt im preview_invoice-Sheet.")
    df["email"] = df["Product"].astype(str).map(extract_email)
 
    # Zeitraum
    for col in ("Date From", "Date To"):
        if col not in df.columns:
            raise ValueError(f"Spalte '{col}' fehlt im preview_invoice-Sheet.")
    df["start_date"] = df["Date From"].map(parse_date_any)
    df["end_date"]   = df["Date To"].map(parse_date_any)
 
    # Preis
    price_col = "Invoice Recipient Total"
    if price_col not in df.columns:
        raise ValueError("Spalte 'Invoice Recipient Total' fehlt im preview_invoice-Sheet.")
    df["price"] = pd.to_numeric(df[price_col], errors="coerce")
 
    # Quelle & Selektion
    df["source_file"] = xlsx_path.name
    out = df[["email", "start_date", "end_date", "price", "source_file"]].dropna(subset=["email"])
    return out.reset_index(drop=True)
 