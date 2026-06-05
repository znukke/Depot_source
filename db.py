"""Couche d'accès Supabase pour la persistance des audits réseau.

Conçue pour être *optionnelle* : si le SDK `supabase` n'est pas installé ou
si les variables d'environnement ne sont pas définies, toutes les fonctions
renvoient ``None`` (ou la valeur calculée localement) sans lever d'exception.
Le pipeline de génération PDF continue donc de fonctionner hors-ligne.

Variables d'environnement attendues :
  * SUPABASE_URL          : URL du projet (https://xxxx.supabase.co)
  * SUPABASE_KEY          : clé service ou anon
  * SUPABASE_BUCKET       : bucket Storage des PDF (défaut: "audits")
"""

import hashlib
import json
import os

_DEFAULT_BUCKET = os.environ.get("SUPABASE_BUCKET", "audits")

# Client mis en cache au premier appel ; ``False`` = indisponible.
_client = None


def get_client():
    """Renvoie un client Supabase, ou ``None`` si indisponible (sans lever)."""
    global _client
    if _client is not None:
        return _client or None  # _client == False -> None

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key:
        _client = False
        return None
    try:
        from supabase import create_client
    except ImportError:
        _client = False
        return None
    try:
        _client = create_client(url, key)
    except Exception:
        _client = False
        return None
    return _client


def payload_hash(payload):
    """Hash stable (sha256) d'un payload pour servir de clé de cache."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def find_cached_audit(payload, client_id=None):
    """Cherche un audit déjà généré pour ce payload (cache). ``None`` sinon."""
    client = get_client()
    if client is None:
        return None
    digest = payload_hash(payload)
    try:
        query = client.table("audits").select("*").eq("payload_hash", digest)
        if client_id:
            query = query.eq("client_id", client_id)
        result = query.limit(1).execute()
        rows = getattr(result, "data", None) or []
        return rows[0] if rows else None
    except Exception:
        return None


def upload_pdf(content, path, bucket=None):
    """Téléverse un PDF dans Supabase Storage. Renvoie le chemin ou ``None``."""
    client = get_client()
    if client is None:
        return None
    bucket = bucket or _DEFAULT_BUCKET
    try:
        client.storage.from_(bucket).upload(
            path, content, {"content-type": "application/pdf", "upsert": "true"}
        )
        return f"{bucket}/{path}"
    except Exception:
        return None


def save_audit(parsed, topo, payload, pdf_path=None, client_id=None):
    """Persiste un audit (profil + résultat de choose_topology). ``None`` si KO."""
    client = get_client()
    if client is None:
        return None
    row = {
        "client_id": client_id,
        "nb_postes": _safe_int(parsed.get("nb_postes")),
        "nb_utilisateurs": _safe_int(parsed.get("nb_utilisateurs")),
        "nb_sites": _as_text(parsed.get("nb_sites")),
        "roles_serveurs": (topo.get("details") or {}).get("roles_serveurs", []),
        "parsed": parsed,
        "topologie_recommandee": topo.get("topologie_recommandee"),
        "topologie_justification": topo.get("justification"),
        "details": topo.get("details"),
        "payload_hash": payload_hash(payload),
        "pdf_path": pdf_path,
    }
    try:
        result = client.table("audits").insert(row).execute()
        rows = getattr(result, "data", None) or []
        return rows[0] if rows else None
    except Exception:
        return None


def _safe_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_text(value):
    return None if value is None else str(value)
