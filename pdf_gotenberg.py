"""Génération de PDF via Gotenberg (HTML -> PDF par Chromium).

Gotenberg (MIT, self-hosted Docker) expose une API HTTP stateless. On rend un
template HTML localement (string Python), puis on POST le HTML au endpoint
Chromium, qui renvoie le PDF.

Conçu pour rester *optionnel* : si `requests` n'est pas installé ou si
`GOTENBERG_URL` n'est pas défini, les fonctions renvoient ``None`` sans lever.
Le pipeline continue donc de fonctionner sans Gotenberg.

Variable d'environnement :
  * GOTENBERG_URL : base de l'API Gotenberg (ex: http://localhost:3000)
"""

import html
import os

_DEFAULT_TIMEOUT = float(os.environ.get("GOTENBERG_TIMEOUT", "30"))


def _esc(value):
    """Échappe une valeur pour insertion HTML sûre."""
    return html.escape("" if value is None else str(value))


def render_report_html(parsed, topo):
    """Construit le HTML du rapport d'audit (couleurs chaudes).

    `parsed` : profil d'entrée. `topo` : sortie de choose_topology().
    """
    details = topo.get("details") or {}
    roles = details.get("roles_serveurs") or []
    roles_html = (
        "<ul>" + "".join(f"<li>{_esc(r)}</li>" for r in roles) + "</ul>"
        if roles else "<p class='muted'>Aucun serveur déclaré.</p>"
    )

    lignes = [
        ("Sites / bâtiments", details.get("nb_sites")),
        ("Postes", details.get("nb_postes")),
        ("Utilisateurs", details.get("nb_utilisateurs")),
        ("Équipements estimés", details.get("devices_estimes")),
        ("Multi-sites", "Oui" if details.get("multi_site") else "Non"),
        ("Datacenter dense", "Oui" if details.get("datacenter_dense") else "Non"),
        ("Haute disponibilité", "Oui" if details.get("haute_disponibilite") else "Non"),
    ]
    table = "".join(
        f"<tr><th>{_esc(k)}</th><td>{_esc(v)}</td></tr>" for k, v in lignes
    )

    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<style>
  @page {{ margin: 2cm; }}
  body {{ font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
          color: #3D2B1F; background: #FFF8F0; }}
  h1 {{ color: #C04A2B; margin-bottom: .2em; }}
  .resume {{ font-size: 1.25em; line-height: 1.5; background: #FDEBD0;
             border-left: 6px solid #E07A5F; padding: 16px 20px;
             border-radius: 0 10px 10px 0; }}
  .badge {{ display: inline-block; background: #E07A5F; color: #FFF8F0;
            padding: 8px 14px; border-radius: 20px; font-weight: 600;
            font-size: .95em; }}
  .just {{ background: #FDEBD0; border-radius: 8px; padding: 10px 16px;
           margin-top: 18px; }}
  .just summary {{ cursor: pointer; color: #8A5A3B; font-weight: 600; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 12px; }}
  th, td {{ text-align: left; padding: 8px 12px; border-bottom: 1px solid #F2D2B0; }}
  th {{ width: 45%; color: #8A5A3B; }}
  .muted {{ color: #A07C5B; }}
  footer {{ margin-top: 28px; font-size: .8em; color: #A07C5B; }}
</style></head><body>
  <h1>Votre réseau, expliqué simplement</h1>
  <p class="resume">{_esc(topo.get("resume_simple") or topo.get("justification"))}</p>
  <p class="badge">Solution recommandée : {_esc(topo.get("topologie_recommandee"))}</p>
  <h2>Ce que vous nous avez indiqué</h2>
  <table>{table}</table>
  <h2>Vos machines partagées (serveurs)</h2>
  {roles_html}
  <details class="just"><summary>Détails techniques (pour votre informaticien)</summary>
    <p>{_esc(topo.get("justification"))}</p></details>
  <footer>Rapport généré par NetArchAI · moteur PDF Gotenberg.</footer>
</body></html>"""


def html_to_pdf(html_content):
    """Convertit du HTML en PDF via Gotenberg. Renvoie les bytes ou ``None``."""
    base = os.environ.get("GOTENBERG_URL")
    if not base:
        return None
    try:
        import requests
    except ImportError:
        return None
    url = base.rstrip("/") + "/forms/chromium/convert/html"
    try:
        resp = requests.post(
            url,
            files={"index.html": ("index.html", html_content, "text/html")},
            timeout=_DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.content
    except Exception:
        return None


def generate_report_pdf(parsed, topo):
    """Rend le rapport HTML puis le convertit en PDF. ``None`` si indisponible."""
    return html_to_pdf(render_report_html(parsed, topo))
