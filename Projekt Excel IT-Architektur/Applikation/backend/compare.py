from typing import Tuple, Dict
import pandas as pd
 
def compare_internal_vs_external(
    df_internal: pd.DataFrame,
    df_external: pd.DataFrame,
    price_epsilon: float = 0.01,
    warn_on_duplicates: bool = True
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    int_map = {row["email"]: row for _, row in df_internal.iterrows()}
 
    results = []
    seen = set()
 
    for _, ext in df_external.iterrows():
        key = (ext["email"], ext["start_date"], ext["end_date"], ext.get("source_file", ""))
        if warn_on_duplicates and key in seen:
            results.append({
                "email": ext["email"],
                "zeitraum_intern_von": None,
                "zeitraum_intern_bis": None,
                "zeitraum_extern_von": ext["start_date"],
                "zeitraum_extern_bis": ext["end_date"],
                "preis_intern": None,
                "preis_extern": ext["price"],
                "status": "HINWEIS_DUPLIKAT",
                "beschreibung": "Gleiche E-Mail & Zeitraum mehrfach gefunden.",
                "quelle_datei": ext.get("source_file", "")
            })
            continue
        seen.add(key)
 
        if ext["email"] not in int_map:
            results.append({
                "email": ext["email"],
                "zeitraum_intern_von": None,
                "zeitraum_intern_bis": None,
                "zeitraum_extern_von": ext["start_date"],
                "zeitraum_extern_bis": ext["end_date"],
                "preis_intern": None,
                "preis_extern": ext["price"],
                "status": "NEUER_NUTZER",
                "beschreibung": "Extern vorhanden, intern nicht gelistet.",
                "quelle_datei": ext.get("source_file", "")
            })
            continue
 
        irow = int_map[ext["email"]]
        i_from, i_to, i_price = irow["start_date"], irow["end_date"], irow["price"]
 
        # Zeitraum: extern ⊆ intern
        if not (i_from <= ext["start_date"] <= i_to and i_from <= ext["end_date"] <= i_to):
            results.append({
                "email": ext["email"],
                "zeitraum_intern_von": i_from,
                "zeitraum_intern_bis": i_to,
                "zeitraum_extern_von": ext["start_date"],
                "zeitraum_extern_bis": ext["end_date"],
                "preis_intern": i_price,
                "preis_extern": ext["price"],
                "status": "ZEITRAUM_KONFLIKT",
                "beschreibung": "Externer Zeitraum nicht vollständig innerhalb intern.",
                "quelle_datei": ext.get("source_file", "")
            })
            continue
 
        # Preis
        e_price = ext["price"]
        if pd.notna(e_price) and pd.notna(i_price) and abs(e_price - i_price) > price_epsilon:
            results.append({
                "email": ext["email"],
                "zeitraum_intern_von": i_from,
                "zeitraum_intern_bis": i_to,
                "zeitraum_extern_von": ext["start_date"],
                "zeitraum_extern_bis": ext["end_date"],
                "preis_intern": i_price,
                "preis_extern": e_price,
                "status": "PREIS_ABWEICHUNG",
                "beschreibung": f"Preis-Differenz {round(e_price - i_price, 2)} €.",
                "quelle_datei": ext.get("source_file", "")
            })
            continue
 
        results.append({
            "email": ext["email"],
            "zeitraum_intern_von": i_from,
            "zeitraum_intern_bis": i_to,
            "zeitraum_extern_von": ext["start_date"],
            "zeitraum_extern_bis": ext["end_date"],
            "preis_intern": i_price,
            "preis_extern": e_price,
            "status": "OK",
            "beschreibung": "Alle Kriterien erfüllt.",
            "quelle_datei": ext.get("source_file", "")
        })
 
    internal_sum = float(df_internal["price"].fillna(0).sum())
    external_sum = float(df_external["price"].fillna(0).sum())
 
    summary = {
        "INTERN_SUMME": internal_sum,
        "EXTERN_SUMME_PDF": external_sum,
        "DELTA": round(external_sum - internal_sum, 2)
    }
    return pd.DataFrame(results), summary
 