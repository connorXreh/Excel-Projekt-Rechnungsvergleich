from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from pathlib import Path
import tempfile
import shutil
 
from parsing.internal import load_internal_preview
from parsing.pdf_positions import parse_pdfs
from compare import compare_internal_vs_external
from export_excel import export_results_to_excel
 
APP_ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = APP_ROOT.parent / "frontend"
OUTPUT_DIR = APP_ROOT / "output"
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)
 
app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path="/static"
)
CORS(app, resources={r"/*": {"origins": "*"}})
 
@app.route("/")
def index():
    return send_from_directory(str(FRONTEND_DIR), "index.html")
 
@app.get("/ping")
def ping():
    return jsonify({"status": "ok", "message": "Backend läuft", "port": 5055})
 
@app.post("/compare-export")
def compare_export():
    try:
        if "internalFile" not in request.files:
            return jsonify({"status": "error", "message": "Interne Excel fehlt (internalFile)."}), 400
        pdf_files = request.files.getlist("pdfFiles")
        if not pdf_files:
            return jsonify({"status": "error", "message": "Mindestens eine PDF (pdfFiles) auswählen."}), 400
 
        # Optionen
        tol_str = (request.form.get("tolerance") or "0.01").replace(",", ".")
        try:
            tolerance = float(tol_str)
        except Exception:
            tolerance = 0.01
        colorize = (request.form.get("colorize") or "true").lower() in ("true", "1", "on", "yes")
 
        tmpdir = Path(tempfile.mkdtemp(prefix="compare_"))
        try:
            internal_path = tmpdir / "internal.xlsx"
            request.files["internalFile"].save(str(internal_path))
 
            pdf_paths = []
            for i, f in enumerate(pdf_files, start=1):
                p = tmpdir / f"extern_{i}.pdf"
                f.save(str(p))
                pdf_paths.append(p)
 
            df_int = load_internal_preview(internal_path, sheet_name=None)
            df_ext = parse_pdfs(pdf_paths)
 
            results, summary = compare_internal_vs_external(df_int, df_ext, price_epsilon=tolerance, warn_on_duplicates=True)
 
            out_path = OUTPUT_DIR / "Ergebnis.xlsx"
            export_results_to_excel(results, summary, out_path, colorize=colorize)
 
            return send_file(
                str(out_path),
                as_attachment=True,
                download_name="Ergebnis.xlsx",
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
 
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
 
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055, debug=True)
 