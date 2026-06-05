"""Tests des règles de topologie (choose_topology)."""

import main


def test_etoile_simple_petite_structure():
    r = main.choose_topology({"nb_sites": "1 seul site", "nb_postes": 12})
    assert r["topologie_recommandee"].startswith("Étoile simple")
    assert r["resume_simple"]


def test_collapsed_core_site_unique():
    r = main.choose_topology(
        {"nb_sites": "1 seul site", "nb_postes": 200, "nb_utilisateurs": 250}
    )
    assert "Collapsed core" in r["topologie_recommandee"]


def test_three_tier_multisite():
    r = main.choose_topology(
        {"nb_sites": "3 sites", "nb_postes": "1 200", "nb_utilisateurs": "1 500"}
    )
    assert "Three-tier" in r["topologie_recommandee"]


def test_spine_leaf_et_haute_dispo():
    r = main.choose_topology({
        "nb_sites": "1 seul site", "nb_postes": 300,
        "roles_serveurs": ["AD", "Fichiers", "Hyperviseur VMware", "SQL",
                            "Sauvegarde"],
        "haute_disponibilite": "oui",
    })
    assert "Spine-leaf" in r["topologie_recommandee"]
    assert "maillage partiel" in r["topologie_recommandee"]


def test_resume_sans_jargon_mentionne_panne_si_ha():
    r = main.choose_topology({"nb_postes": 50, "haute_disponibilite": True})
    assert "panne" in r["resume_simple"].lower()


def test_details_complets():
    r = main.choose_topology({"nb_postes": 10})
    for k in ("nb_sites", "devices_estimes", "roles_serveurs",
              "haute_disponibilite"):
        assert k in r["details"]


def test_profil_vide_ne_plante_pas():
    r = main.choose_topology({})
    assert r["topologie_recommandee"]
    assert r["resume_simple"]
