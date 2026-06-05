# main.py
"""Génération de PDF d'audit réseau via Carbone.

Ce module construit le payload Carbone à partir du profil analysé (`parsed`)
et rend un PDF. La topologie réseau n'est plus codée en dur : elle est
déduite du profil par `choose_topology()`.
"""

import os
import re

# --------------------------------------------------------------------------- #
#  Helpers de déduction robuste depuis des champs hétérogènes (int / str)     #
# --------------------------------------------------------------------------- #

# Mots-clés permettant de détecter la virtualisation / un datacenter dense.
_VIRT_KEYWORDS = (
    "virtualis", "hyperviseur", "hyper-v", "hyperv", "vmware", "esxi",
    "vsphere", "proxmox", "kvm", "nutanix", "datacenter", "data center",
    "san", "baie de stockage", "cluster", "conteneur", "kubernetes", "k8s",
)

# Clés de `parsed` pouvant porter les rôles serveurs.
_SERVER_ROLE_KEYS = (
    "roles_serveurs", "role_serveurs", "roles_serveur",
    "serveurs", "server_roles", "roles",
)

# Mots-clés indiquant une exigence forte de continuité / haute dispo.
_CONTINUITY_KEYS = (
    "continuite", "continuité", "haute_disponibilite", "haute_disponibilité",
    "redondance", "tolerance_panne", "tolérance_panne", "sla",
    "disponibilite", "disponibilité", "pra", "pca",
)


def _to_int(value, default=0):
    """Extrait un entier de façon robuste depuis un int/float/str.

    Gère les séparateurs de milliers ("1 000", "1.000", "1 000") et les
    textes du type "2 sites", "~120 postes". Renvoie ``default`` si rien
    d'exploitable n'est trouvé.
    """
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        match = re.search(r"\d[\d\s., ]*", value)
        if not match:
            return default
        digits = re.sub(r"\D", "", match.group(0))
        return int(digits) if digits else default
    return default


def _is_truthy(value):
    """Interprète oui/non, booléens, et qualificatifs ("fort", "critique")."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("oui", "yes", "true", "1", "haute", "high", "élevé",
                   "eleve", "élevée", "fort", "forte", "critique"):
            return True
        return any(k in low for k in ("fort", "critique", "élev", "elev"))
    return bool(value)


def _count_sites(nb_sites):
    """Déduit un nombre de sites depuis un texte type "1 seul site" / "2 sites"."""
    if isinstance(nb_sites, str):
        n = _to_int(nb_sites, default=0)
        if n:
            return max(n, 1)
        low = nb_sites.lower()
        if any(k in low for k in ("multi", "plusieurs", "bâtiment", "batiment")):
            return 2
        return 1
    return max(_to_int(nb_sites, default=1), 1)


def _server_roles(parsed):
    """Renvoie la liste des rôles serveurs présents (liste/dict/texte)."""
    for key in _SERVER_ROLE_KEYS:
        val = parsed.get(key)
        if not val:
            continue
        if isinstance(val, dict):
            return [str(r) for r, enabled in val.items() if enabled]
        if isinstance(val, (list, tuple, set)):
            return [str(r) for r in val if r]
        if isinstance(val, str):
            return [p.strip() for p in re.split(r"[,;/\n]+", val) if p.strip()]
    return []


def _is_multibuilding(parsed, sites):
    """Vrai si plusieurs bâtiments/sites (hors simple campus restreint)."""
    if sites > 1:
        return True
    text = " ".join(str(v).lower() for v in parsed.values() if isinstance(v, str))
    return any(k in text for k in (
        "multi-bâtiment", "multi-batiment", "multi bâtiment", "multi batiment",
        "plusieurs bâtiments", "plusieurs batiments", "multi-sites", "multi sites",
    ))


def _has_dense_dc(roles, parsed):
    """Datacenter / virtualisation dense : rôles serveurs nombreux ou virtu."""
    if len(roles) >= 4:
        return True
    # Indicateur explicite issu des formules (case "virtualisation" cochée).
    for key, value in parsed.items():
        k = str(key).lower()
        if any(t in k for t in ("virtualis", "datacenter", "data_center",
                                "dc_dense")) and _is_truthy(value):
            return True
    haystack = " ".join(roles).lower() + " " + " ".join(
        str(v).lower() for v in parsed.values() if isinstance(v, str)
    )
    return any(k in haystack for k in _VIRT_KEYWORDS)


def _needs_high_availability(parsed):
    """Détecte une exigence forte de continuité de service."""
    for key, value in parsed.items():
        if any(c in str(key).lower() for c in _CONTINUITY_KEYS) and _is_truthy(value):
            return True
    text = " ".join(str(v).lower() for v in parsed.values() if isinstance(v, str))
    return any(p in text for p in (
        "haute dispo", "continuité de service", "continuite de service",
        "tolérance de panne", "tolerance de panne", "zéro interruption",
        "99,9", "99.9", "99,99", "99.99",
    ))


# --------------------------------------------------------------------------- #
#  Vulgarisation : un résumé sans jargon pour les non-initiés                  #
# --------------------------------------------------------------------------- #

_RESUME_BASE = {
    "etoile": (
        "Tous vos ordinateurs se branchent sur un seul boîtier central, comme "
        "les rayons d'une roue. C'est simple, économique et largement suffisant "
        "pour votre taille."
    ),
    "collapsed": (
        "Votre réseau s'organise en deux niveaux : un point central qui gère "
        "tout, et des points de raccordement où se branchent vos ordinateurs. "
        "Un bon équilibre pour une structure qui grandit."
    ),
    "three_tier": (
        "Votre réseau s'organise en trois niveaux pour relier plusieurs "
        "bâtiments sans embouteillage, même avec beaucoup de matériel. C'est "
        "l'organisation des grandes structures."
    ),
}


def _resume_simple(archi, dc_dense, high_avail):
    """Construit une explication en français courant, sans terme technique."""
    parts = [_RESUME_BASE.get(archi, _RESUME_BASE["etoile"])]
    if dc_dense:
        parts.append(
            "Comme vous avez beaucoup de serveurs, on ajoute une partie dédiée "
            "qui les fait communiquer très vite entre eux."
        )
    if high_avail:
        parts.append(
            "Et comme une panne vous coûterait cher, on double les liaisons "
            "importantes : si un câble lâche, tout continue de fonctionner."
        )
    return " ".join(parts)


# --------------------------------------------------------------------------- #
#  Décision de topologie                                                       #
# --------------------------------------------------------------------------- #

def choose_topology(parsed):
    """Décide la topologie réseau recommandée à partir du profil `parsed`.

    Règles :
      * 1 site et nb_postes < 25                  -> "Étoile simple"
      * 1 site / campus restreint, 25..1000 équip -> "Collapsed core (2 niveaux)"
      * multi-bâtiments et > 1000 équipements     -> "Three-tier (3 niveaux)"
      * datacenter / virtualisation dense         -> + "Spine-leaf" (partie DC)
      * exigence forte de continuité              -> + "maillage partiel"

    Renvoie un dict :
      {"topologie", "topologie_recommandee", "justification", "details"}.
    """
    parsed = parsed or {}

    postes = _to_int(parsed.get("nb_postes"))
    users = _to_int(parsed.get("nb_utilisateurs"))
    sites = _count_sites(parsed.get("nb_sites"))
    roles = _server_roles(parsed)

    # Estimation robuste du nombre d'équipements : postes/utilisateurs + serveurs.
    base = max(postes, users)
    devices = base + len(roles)

    multi_site = _is_multibuilding(parsed, sites)
    dc_dense = _has_dense_dc(roles, parsed)
    high_avail = _needs_high_availability(parsed)

    reasons = []

    # 1) Topologie LAN de base.
    if not multi_site and postes < 25:
        topo = "Étoile simple"
        reasons.append(
            f"1 seul site avec {postes} postes (< 25) : une étoile simple "
            f"autour d'un switch central suffit."
        )
    elif not multi_site and 25 <= devices <= 1000:
        topo = "Collapsed core (2 niveaux)"
        reasons.append(
            f"Site unique / campus restreint avec ~{devices} équipements "
            f"(25–1000) : un collapsed core (cœur et distribution fusionnés, "
            f"accès séparé) offre le meilleur compromis."
        )
    elif multi_site and devices > 1000:
        topo = "Three-tier (3 niveaux)"
        reasons.append(
            f"Infrastructure multi-bâtiments avec ~{devices} équipements "
            f"(> 1000) : une architecture three-tier (cœur / distribution / "
            f"accès) assure la montée en charge et le cloisonnement."
        )
    else:
        # Cas intermédiaires non couverts littéralement : choix dimensionné.
        if devices > 1000:
            topo = "Three-tier (3 niveaux)"
            reasons.append(
                f"~{devices} équipements (> 1000) sur {sites} site(s) : une "
                f"architecture three-tier est recommandée pour la scalabilité."
            )
        elif devices >= 25:
            topo = "Collapsed core (2 niveaux)"
            reasons.append(
                f"~{devices} équipements sur {sites} site(s) : un collapsed "
                f"core couvre le besoin sans surdimensionner."
            )
        else:
            topo = "Étoile simple"
            reasons.append(
                f"Faible volume (~{devices} équipements) sur {sites} site(s) : "
                f"une étoile simple est suffisante."
            )

    # 2) Datacenter / virtualisation dense -> spine-leaf pour la partie DC.
    if dc_dense:
        topo = f"{topo} + Spine-leaf (datacenter)"
        reasons.append(
            f"Datacenter / virtualisation dense ({len(roles)} rôles serveurs) : "
            f"ajout d'une fabric spine-leaf pour la partie DC (faible latence "
            f"est-ouest, scalabilité horizontale)."
        )

    # 3) Exigence forte de continuité -> maillage partiel sur liens critiques.
    if high_avail:
        topo = f"{topo} avec maillage partiel"
        reasons.append(
            "Exigence forte de continuité de service : maillage partiel (liens "
            "redondants) sur les liens critiques et les équipements de cœur."
        )

    # Étiquette d'architecture (pour le résumé grand public, sans jargon).
    if "Three-tier" in topo:
        archi = "three_tier"
    elif "Collapsed" in topo:
        archi = "collapsed"
    else:
        archi = "etoile"

    return {
        "topologie": topo,
        "topologie_recommandee": topo,
        "justification": " ".join(reasons),
        "resume_simple": _resume_simple(archi, dc_dense, high_avail),
        "details": {
            "nb_sites": sites,
            "nb_postes": postes,
            "nb_utilisateurs": users,
            "devices_estimes": devices,
            "roles_serveurs": roles,
            "multi_site": multi_site,
            "datacenter_dense": dc_dense,
            "haute_disponibilite": high_avail,
        },
    }


# --------------------------------------------------------------------------- #
#  Construction du payload + génération PDF Carbone                            #
# --------------------------------------------------------------------------- #

def build_carbone_payload(parsed):
    """Construit le payload de données transmis au template Carbone."""
    topo = choose_topology(parsed)

    payload = {
        # ... autres champs du rapport (clients, postes, etc.) ...
        "nb_postes": parsed.get("nb_postes"),
        "nb_utilisateurs": parsed.get("nb_utilisateurs"),
        "nb_sites": parsed.get("nb_sites"),

        # Anciennement codé en dur ; désormais déduit du profil :
        "topologie_recommandee": topo["topologie_recommandee"],
        "topologie_justification": topo["justification"],
    }
    return payload


def generate_pdf(parsed, template_path="template.docx", output_path="rapport.pdf",
                 client_id=None, persist=True):
    """Génère le PDF d'audit à partir du profil `parsed` via Carbone.

    Si Supabase est configuré (cf. db.py) :
      * on réutilise un PDF déjà généré pour un payload identique (cache) ;
      * on téléverse le PDF dans Storage et on persiste l'audit.
    Tout cela reste optionnel : sans Supabase ni Carbone, la fonction renvoie
    simplement le payload calculé.
    """
    topo = choose_topology(parsed)
    payload = build_carbone_payload(parsed)

    # Cache : un audit identique a déjà été produit -> on renvoie son chemin.
    if persist:
        try:
            import db
            cached = db.find_cached_audit(payload, client_id=client_id)
            if cached and cached.get("pdf_path"):
                return cached["pdf_path"]
        except Exception:
            pass  # le cache ne doit jamais bloquer la génération

    # Rendu PDF via Gotenberg (HTML -> PDF par Chromium). Optionnel : sans
    # GOTENBERG_URL, generate_report_pdf renvoie None et on retombe sur le
    # payload calculé (utile pour les tests et les appels hors-ligne).
    import pdf_gotenberg
    rendered = pdf_gotenberg.generate_report_pdf(parsed, topo)
    if rendered is None:
        return payload

    with open(output_path, "wb") as fh:
        fh.write(rendered)

    # Persistance Supabase (Storage + table audits), best-effort.
    if persist:
        try:
            import db
            stored_path = db.upload_pdf(rendered, os.path.basename(output_path))
            db.save_audit(parsed, topo, payload,
                          pdf_path=stored_path or output_path,
                          client_id=client_id)
            if stored_path:
                return stored_path
        except Exception:
            pass  # la persistance ne doit jamais faire échouer la génération

    return output_path


if __name__ == "__main__":
    # Petit auto-test des règles de topologie.
    exemples = [
        {"nb_sites": "1 seul site", "nb_postes": 12, "nb_utilisateurs": 15},
        {"nb_sites": "1 seul site", "nb_postes": 200, "nb_utilisateurs": 250},
        {"nb_sites": "3 sites", "nb_postes": "1 200", "nb_utilisateurs": "1 500"},
        {"nb_sites": "1 seul site", "nb_postes": 300,
         "roles_serveurs": ["AD", "Fichiers", "Hyperviseur VMware", "SQL", "Sauvegarde"],
         "haute_disponibilite": "oui"},
    ]
    for ex in exemples:
        res = choose_topology(ex)
        print(f"- {res['topologie']}\n    {res['justification']}\n")
