"""Cahier des charges simplifié : 3 formules d'entrée selon le niveau.

L'idée : ne pas noyer l'utilisateur. On propose trois niveaux de questionnaire,
du plus court au plus détaillé. Chaque formule produit un dictionnaire `parsed`
compatible avec ``main.choose_topology()``.

    debutant  : 3 questions essentielles.
    moyen     : + utilisateurs, serveurs, continuité.
    confirme  : + virtualisation, multi-bâtiments, SLA/haute dispo.

Usage :
    from profil import build_parsed, NIVEAUX
    parsed = build_parsed("debutant", {"nb_postes": 12, "nb_sites": "1"})
"""

# --------------------------------------------------------------------------- #
#  Définition des questionnaires (pilote aussi la landing page)               #
# --------------------------------------------------------------------------- #
#
# Chaque question : (cle, libellé, type, aide). Les `cle` correspondent aux
# champs lus par choose_topology(), pour un mapping direct et sans surprise.

NIVEAUX = {
    "debutant": {
        "titre": "Simple",
        "accroche": "3 questions, aucune connaissance technique requise.",
        "questions": [
            ("nb_postes", "Combien d'ordinateurs utilisez-vous en tout ?",
             "number", "Comptez les PC fixes et portables. Ex : 12"),
            ("nb_sites", "Tout est au même endroit, ou réparti sur plusieurs "
             "lieux ?", "sites",
             "Un seul local, ou plusieurs bâtiments / agences."),
            ("roles_serveurs", "Avez-vous des machines qui stockent vos "
             "fichiers ou logiciels partagés ?", "tags",
             "Ces machines s'appellent des « serveurs ». "
             "Ex : fichiers, messagerie. Laissez vide si vous ne savez pas."),
        ],
    },
    "moyen": {
        "titre": "Intermédiaire",
        "accroche": "Quelques questions de plus pour une reco plus juste.",
        "questions": [
            ("nb_postes", "Combien d'ordinateurs au total ?", "number",
             "Ex : 80"),
            ("nb_utilisateurs", "Combien de personnes utilisent "
             "l'informatique ?", "number",
             "Souvent un peu plus que le nombre d'ordinateurs."),
            ("nb_sites", "Sur combien de lieux / bâtiments êtes-vous "
             "installé ?", "sites", "1, 2, 3…"),
            ("roles_serveurs", "Quelles machines partagées (serveurs) "
             "avez-vous ?", "tags",
             "Ex : fichiers, messagerie, base de données, sauvegarde."),
            ("continuite", "Si l'informatique s'arrête une heure, est-ce un "
             "gros problème pour vous ?", "bool",
             "Pensez à l'impact sur votre activité."),
        ],
    },
    "confirme": {
        "titre": "Complet",
        "accroche": "Le portrait détaillé, pour une reco au plus près.",
        "questions": [
            ("nb_postes", "Nombre d'ordinateurs ?", "number", "Ex : 1200"),
            ("nb_utilisateurs", "Nombre de personnes concernées ?", "number",
             "Ex : 1500"),
            ("nb_sites", "Nombre de lieux / bâtiments ?", "sites", "Ex : 4"),
            ("roles_serveurs", "Vos machines partagées (serveurs) ?", "tags",
             "Listez-les : fichiers, messagerie, base de données, "
             "sauvegarde…"),
            ("virtualisation", "Faites-vous tourner plusieurs « serveurs » "
             "dans une seule grosse machine ?", "bool",
             "On parle de « virtualisation ». Cochez si oui, ou en cas de "
             "doute laissez décoché."),
            ("haute_disponibilite", "Avez-vous besoin que ça fonctionne "
             "quasiment sans jamais s'arrêter ?", "bool",
             "Par exemple : commerce en ligne, production, urgences."),
        ],
    },
}

# Mots interprétés comme « oui ».
_OUI = {"oui", "yes", "true", "1", "on", "vrai"}


def _norm_bool(value):
    """Normalise une réponse oui/non en booléen."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in _OUI


def build_parsed(niveau, reponses):
    """Construit un `parsed` propre à partir des réponses d'une formule.

    - `niveau`   : "debutant" | "moyen" | "confirme".
    - `reponses` : dict {cle: valeur} issu du formulaire.

    Les champs absents sont simplement omis : choose_topology() sait gérer
    les profils partiels. Les booléens sont normalisés ("oui" -> True).
    """
    if niveau not in NIVEAUX:
        raise ValueError(
            f"Niveau inconnu : {niveau!r}. Attendu : {', '.join(NIVEAUX)}."
        )

    reponses = reponses or {}
    parsed = {"_niveau": niveau}

    for cle, _libelle, type_, _aide in NIVEAUX[niveau]["questions"]:
        if cle not in reponses or reponses[cle] in (None, "", []):
            continue
        valeur = reponses[cle]
        if type_ == "bool":
            parsed[cle] = _norm_bool(valeur)
        elif type_ == "tags" and isinstance(valeur, str):
            # "AD, fichiers ; SQL" -> liste propre
            parsed[cle] = [p.strip() for p in valeur.replace(";", ",").split(",")
                           if p.strip()]
        else:
            parsed[cle] = valeur

    return parsed


def niveaux_publics():
    """Vue allégée des formules pour exposer à une UI / API (sans logique)."""
    return {
        cle: {
            "titre": n["titre"],
            "accroche": n["accroche"],
            "questions": [
                {"cle": q[0], "libelle": q[1], "type": q[2], "aide": q[3]}
                for q in n["questions"]
            ],
        }
        for cle, n in NIVEAUX.items()
    }
