"""Tests des formules d'entrée (profil.build_parsed) et de l'intégration."""

import pytest

import main
import profil


def test_build_parsed_debutant_normalise_tags():
    p = profil.build_parsed(
        "debutant",
        {"nb_postes": "12", "nb_sites": "1", "roles_serveurs": "fichiers, mail"},
    )
    assert p["nb_postes"] == "12"
    assert p["roles_serveurs"] == ["fichiers", "mail"]


def test_build_parsed_normalise_booleens():
    p = profil.build_parsed("moyen", {"continuite": "oui"})
    assert p["continuite"] is True
    # Une case décochée est une réponse valide "non" : stockée à False,
    # et sans effet sur la topologie (vérifié via choose_topology).
    p2 = profil.build_parsed("moyen", {"continuite": False})
    assert p2["continuite"] is False
    assert main.choose_topology(p2)["details"]["haute_disponibilite"] is False


def test_build_parsed_niveau_inconnu():
    with pytest.raises(ValueError):
        profil.build_parsed("expert-ultra", {})


def test_niveaux_publics_structure():
    pub = profil.niveaux_publics()
    assert set(pub) == {"debutant", "moyen", "confirme"}
    assert all("questions" in n and "titre" in n for n in pub.values())


def test_integration_formule_confirme_vers_topologie():
    p = profil.build_parsed("confirme", {
        "nb_postes": 1200, "nb_utilisateurs": 1500, "nb_sites": 4,
        "virtualisation": "oui", "haute_disponibilite": "oui",
    })
    r = main.choose_topology(p)
    assert "Three-tier" in r["topologie_recommandee"]
    assert "Spine-leaf" in r["topologie_recommandee"]  # virtualisation cochée
