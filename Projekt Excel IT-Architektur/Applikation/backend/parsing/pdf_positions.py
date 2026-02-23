from pathlib import Path
from typing import Iterable, List
import re
import pdfplumber
import pandas as pd
from .utils import extract_email, parse_date_any, parse_decimal
 
DATE_RE = re.compile(r'\b(\d{1,2}[./-]\d{1,2}[./-]\d{4})\b')
MONEY_RE = re.compile(r'[-+]?\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:\.\d+)?')
 
def _record_from_line(line: str, source_name: str) -> dict | None:
    email = extract_email(line)
    if not email:
        return None
 
    # zwei Datumsangaben (Start/Ende) erwarten
    dates = DATE_RE.findall(line.replace('–', '-').replace('—', '-'))
    if len(dates) < 2:
        return None
 
    # Betrag (letzte Zahl in der Zeile)
    price = None
    mm = MONEY_RE.findall(line)
    if mm:
        price = parse_decimal(mm[-1])
 
    return {
        "email": email,
        "start_date": parse_date_any(dates[0]),
        "end_date":   parse_date_any(dates[1]),
        "price":      price,
        "source_file": source_name
    }
 
def parse_pdfs(pdf_paths: Iterable[Path]) -> pd.DataFrame:
    rows: List[dict] = []
    for p in map(Path, pdf_paths):
        if not p.exists():
            continue
        with pdfplumber.open(p) as pdf:
            for page in pdf.pages:
                # 1) Tabellen
                tables = page.extract_tables() or []
                for tbl in tables:
                    for r in tbl:
                        if not r:
                            continue
                        line = " ".join([str(c) for c in r if c is not None])
                        rec = _record_from_line(line, p.name)
                        if rec and rec["email"] and rec["start_date"] and rec["end_date"]:
                            rows.append(rec)
 
                # 2) Fallback: Zeilentext
                text = page.extract_text() or ""
                for ln in text.splitlines():
                    rec = _record_from_line(ln, p.name)
                    if rec and rec["email"] and rec["start_date"] and rec["end_date"]:
                        rows.append(rec)
 
    if rows:
        df = pd.DataFrame(rows).drop_duplicates(
            subset=["email", "start_date", "end_date", "price", "source_file"]
        ).reset_index(drop=True)
    else:
        df = pd.DataFrame(columns=["email", "start_date", "end_date", "price", "source_file"])
    return df
 