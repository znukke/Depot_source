# NetArchAI — instructions permanentes

Projet : audit réseau → recommandation de topologie → rapport PDF, persisté sur Supabase.

## Préférences de travail (durables)
- **Communication** : précis et concis. Pas de monologue. Donner une to-do list
  claire quand le sujet est multi-étapes.
- **Enrichissement continu des données** : à chaque évolution, enrichir les
  données exposées par l'app — règles de topologie (`topology_rules`),
  questions des formules (`profil.py`), et justifications de `choose_topology()`.
  Les seuils vivent en base (`topology_rules`) pour être ajustés sans redéploiement.

## Choix techniques actés
- **PDF = Gotenberg** (MIT, self-hosted Docker, HTML→PDF via Chromium).
  Le pipeline rend un template HTML puis l'envoie à l'API Gotenberg.
  Variable : `GOTENBERG_URL` (ex : http://localhost:3000).
- **Persistance = Supabase** (table `audits`, bucket Storage `audits`).
  Clé côté pipeline : **publishable/anon** (jamais `service_role` en clair).
  RLS : lignes « service » (`client_id IS NULL`) — cf. `0002`.
- **Formules d'entrée** : 3 niveaux `debutant` / `moyen` / `confirme`
  (cf. `profil.py`), questionnaires terre-à-terre.

## Secrets — règle absolue
Jamais de secret (`sbp_…`, `service_role`, tokens) dans le code, le chat, ou
un commit. Uniquement en variables d'environnement de l'environnement.
