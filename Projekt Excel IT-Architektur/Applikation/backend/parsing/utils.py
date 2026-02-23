import re
from typing import Optional
import pandas as pd
from dateutil import parser as dateparser
 
EMAIL_RE = re.compile(r'\b[\w\.-]+@[\w\.-]+\.\w+\b', re.IGNORECASE)
 
def extract_email(text: str) -> Optional[str]:
    if not text:
        return None
    m = EMAIL_RE.search(str(text))
    return m.group(0).lower() if m else None
 
def parse_decimal(s: str) -> Optional[float]:
    """ '39,96', '319,00', '3.199,50', '319' → float """
    if s is None:
        return None
    t = str(s).strip()
    if not t:
        return None
    t = re.sub(r'[^\d,.\-]', '', t)  # Währung/Whitespace raus
    if ',' in t and '.' in t:
        t = t.replace('.', '').replace(',', '.')
    elif ',' in t:
        t = t.replace(',', '.')
    try:
        return float(t)
    except:
        return None
 
def is_probably_dayfirst(s: str) -> bool:
    return bool(re.search(r'\b\d{1,2}\.\d{1,2}\.\d{4}\b', s or ''))
 
def parse_date_any(value) -> Optional[pd.Timestamp]:
    """ Robustes Datums-Parsing (Strings & Excel-Seriennummern) """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
 
    # Excel-Seriennummern (float/int)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return pd.to_datetime(value, unit='D', origin='1899-12-30').normalize()
        except Exception:
            pass
 
    s = str(value).strip().replace('–', '-').replace('—', '-')
    if not s:
        return None
    try:
        dt = dateparser.parse(s, dayfirst=is_probably_dayfirst(s))
        return pd.Timestamp(dt.date())
    except Exception:
        return None
 