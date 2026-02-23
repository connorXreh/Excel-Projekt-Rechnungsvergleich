from pathlib import Path
import pandas as pd
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
 
# Farben (helle Pastell-Töne)
FILL_OK     = PatternFill("solid", fgColor="C6EFCE")  # grün
FILL_WARN   = PatternFill("solid", fgColor="FFF3CD")  # gelb
FILL_ORANGE = PatternFill("solid", fgColor="FCE4D6")  # orange/rosa
FILL_RED    = PatternFill("solid", fgColor="F8D7DA")  # rot/rosa
FILL_INFO   = PatternFill("solid", fgColor="E7F3FF")  # blau-info
 
def _auto_width(ws):
    dims = {}
    for row in ws.rows:
        for cell in row:
            if cell.value is None:
                continue
            s = str(cell.value)
            dims[cell.column_letter] = max(dims.get(cell.column_letter, 0), len(s))
    for col, width in dims.items():
        ws.column_dimensions[col].width = min(60, max(12, width + 2))
 
def _apply_colors(ws, status_col_idx: int):
    # Kopfzeile fett
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="center")
    # Reihen einfärben
    for r in range(2, ws.max_row + 1):
        status = (ws.cell(row=r, column=status_col_idx).value or "").upper()
        fill = None
        if status == "OK":
            fill = FILL_OK
        elif status == "NEUER_NUTZER":
            fill = FILL_WARN
        elif status == "ZEITRAUM_KONFLIKT":
            fill = FILL_RED
        elif status == "PREIS_ABWEICHUNG":
            fill = FILL_ORANGE
        elif status == "HINWEIS_DUPLIKAT":
            fill = FILL_INFO
 
        if fill:
            for c in range(1, ws.max_column + 1):
                ws.cell(row=r, column=c).fill = fill
 
def export_results_to_excel(results_df: pd.DataFrame, summary: dict, out_path: Path, colorize: bool = True) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
 
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        # Ergebnisse
        results_df.to_excel(writer, sheet_name="Ergebnis", index=False)
        ws = writer.sheets["Ergebnis"]
 
        # AutoFilter & Spaltenbreite
        ws.auto_filter.ref = ws.dimensions
        _auto_width(ws)
 
        # Farben anwenden
        headers = [cell.value for cell in ws[1]]
        if "status" in [str(h).lower() for h in headers] and colorize:
            # Finde Index der Status-Spalte (1-basiert)
            lower = [str(h).lower() for h in headers]
            status_col_idx = lower.index("status") + 1
            _apply_colors(ws, status_col_idx)
 
        # Summenblock unten
        start_row = ws.max_row + 3
        ws.cell(row=start_row,     column=1, value="INTERN_SUMME")
        ws.cell(row=start_row + 1, column=1, value="EXTERN_SUMME_PDF")
        ws.cell(row=start_row + 2, column=1, value="DELTA")
 
        ws.cell(row=start_row,     column=2, value=summary.get("INTERN_SUMME", 0))
        ws.cell(row=start_row + 1, column=2, value=summary.get("EXTERN_SUMME_PDF", 0))
        ws.cell(row=start_row + 2, column=2, value=summary.get("DELTA", 0))
 
        ws.cell(row=start_row,     column=1).font = Font(bold=True)
        ws.cell(row=start_row + 1, column=1).font = Font(bold=True)
        ws.cell(row=start_row + 2, column=1).font = Font(bold=True)
 
        # Optik Summary
        ws.cell(row=start_row,     column=2).number_format = '#,##0.00'
        ws.cell(row=start_row + 1, column=2).number_format = '#,##0.00'
        ws.cell(row=start_row + 2, column=2).number_format = '#,##0.00'
 
    return out_path
 