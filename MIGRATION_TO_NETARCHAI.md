# Migration vers NetArchAI + branchement Supabase

Ce dépôt (`depot_source`) contient le pipeline prêt à être déplacé vers
`znukke/NetArchAI`. La session Claude actuelle est verrouillée sur
`depot_source` : elle ne peut **pas** écrire dans NetArchAI ni atteindre
Supabase. Voici la marche à suivre, à exécuter de ton côté.

## 1. Transférer les fichiers vers NetArchAI

Depuis une copie locale de ce dépôt, où tu as accès à NetArchAI :

```bash
./scripts/migrate_to_netarchai.sh git@github.com:znukke/NetArchAI.git main
```

Le script clone NetArchAI, y copie les fichiers ci-dessous, commite et pousse :

- `main.py` — `choose_topology()` + `generate_pdf()`
- `db.py` — couche Supabase optionnelle
- `supabase/migrations/0001_init.sql` — schéma (`audits`, `topology_rules`, RLS)
- `requirements.txt`, `.env.example`, `.gitignore`

## 2. Donner à Claude l'accès à NetArchAI

Pour que je travaille directement sur NetArchAI lors des prochaines sessions :

- **Démarre une nouvelle session Claude Code on the web** avec **NetArchAI**
  comme dépôt source, **ou** ajoute NetArchAI à la liste des dépôts autorisés
  de l'environnement.
- Doc : https://code.claude.com/docs/en/claude-code-on-the-web

## 3. Connecter le serveur MCP Supabase

Dans la config de l'environnement Claude Code on the web :

1. Crée un **Personal Access Token** Supabase (dashboard → Account → Tokens).
2. Déclare le serveur MCP `supabase` (token en variable d'environnement,
   **jamais** en clair dans le chat).
3. Relance une session : les outils `mcp__supabase__*` apparaîtront.

Projet Supabase cible : `xetwbqrhgxdmupcgxado`
(`https://xetwbqrhgxdmupcgxado.supabase.co`).

## 4. Variables d'environnement (runtime Python)

Copie `.env.example` en `.env` et renseigne :

```
SUPABASE_URL=https://xetwbqrhgxdmupcgxado.supabase.co
SUPABASE_KEY=<clé service ou anon>
SUPABASE_BUCKET=audits
```

## 5. Appliquer la migration SQL

Au choix :

- **Dashboard** : SQL Editor → coller le contenu de
  `supabase/migrations/0001_init.sql` → Run.
- **CLI** : `supabase db push` (après `supabase link --project-ref xetwbqrhgxdmupcgxado`).
- **Via MCP** (une fois connecté) : je l'applique pour toi.

## 6. Créer le bucket Storage

Crée un bucket nommé **`audits`** (Storage → New bucket). Privé de préférence ;
l'accès sera filtré par les politiques.

## 7. Vérifier le réseau

Selon la politique réseau de l'environnement, l'accès sortant vers
`*.supabase.co` doit être autorisé, sinon `db.py` restera en mode hors-ligne.

## 8. Test de bout en bout

```bash
pip install -r requirements.txt
python main.py        # auto-test des règles de topologie
```

Avec Supabase configuré, `generate_pdf(parsed)` persistera l'audit
(table `audits`) et téléversera le PDF (bucket `audits`), avec cache par hash.
