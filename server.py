"""Backend web minimal : sert la landing et expose l'API d'audit.

Routes :
  GET  /              -> landing page
  GET  /static/<f>    -> assets de la landing (css/js)
  GET  /api/niveaux   -> définition des 3 formules (debutant/moyen/confirme)
  POST /api/audit     -> {niveau, reponses} -> topologie + justification + PDF

Démarrage : python server.py  (ou flask run). Variable PORT (défaut 8000).
"""

import os

from flask import Flask, jsonify, request, send_from_directory

import profil
import main as pipeline

BASE = os.path.dirname(os.path.abspath(__file__))
LANDING = os.path.join(BASE, "landing")

app = Flask(__name__, static_folder=None)
# Préserver l'ordre des formules (debutant -> moyen -> confirme).
app.json.sort_keys = False


@app.get("/")
def index():
    return send_from_directory(LANDING, "index.html")


@app.get("/static/<path:fname>")
def static_files(fname):
    return send_from_directory(LANDING, fname)


@app.get("/api/niveaux")
def niveaux():
    return jsonify(profil.niveaux_publics())


@app.post("/api/audit")
def audit():
    data = request.get_json(silent=True) or {}
    niveau = data.get("niveau")
    reponses = data.get("reponses") or {}
    try:
        parsed = profil.build_parsed(niveau, reponses)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    topo = pipeline.choose_topology(parsed)
    # Best-effort : génère/persiste le PDF si Gotenberg + Supabase configurés.
    pdf_path = pipeline.generate_pdf(parsed)

    return jsonify({
        "topologie": topo["topologie_recommandee"],
        "resume_simple": topo["resume_simple"],
        "justification": topo["justification"],
        "details": topo["details"],
        "pdf_path": pdf_path if isinstance(pdf_path, str) else None,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
