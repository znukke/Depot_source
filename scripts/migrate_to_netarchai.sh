#!/usr/bin/env bash
#
# Migration des fichiers du pipeline depuis ce dépôt (depot_source) vers
# NetArchAI. À exécuter DEPUIS TA MACHINE, où tu as accès en écriture à
# NetArchAI (cette session Claude, elle, est verrouillée sur depot_source).
#
# Usage :
#   ./scripts/migrate_to_netarchai.sh [REMOTE_NETARCHAI] [BRANCHE]
#
# Exemples :
#   ./scripts/migrate_to_netarchai.sh
#   ./scripts/migrate_to_netarchai.sh git@github.com:znukke/NetArchAI.git main
#
set -euo pipefail

TARGET_REMOTE="${1:-git@github.com:znukke/NetArchAI.git}"
TARGET_BRANCH="${2:-main}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Fichiers à transférer (chemins relatifs à la racine du dépôt).
FILES=(
  main.py
  profil.py
  pdf_gotenberg.py
  server.py
  db.py
  .gitignore
  .mcp.json
  CLAUDE.md
  requirements.txt
  .env.example
  landing/index.html
  landing/style.css
  landing/app.js
  tests/test_topology.py
  tests/test_profil.py
  supabase/migrations/0001_init.sql
  supabase/migrations/0002_service_audit_policy.sql
)

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "==> Clonage de $TARGET_REMOTE"
git clone "$TARGET_REMOTE" "$WORK/NetArchAI"
cd "$WORK/NetArchAI"

# Se placer sur la branche cible (créée si besoin).
git checkout "$TARGET_BRANCH" 2>/dev/null || git checkout -b "$TARGET_BRANCH"

echo "==> Copie des fichiers"
for f in "${FILES[@]}"; do
  if [ -f "$SRC_DIR/$f" ]; then
    mkdir -p "$(dirname "$f")"
    cp "$SRC_DIR/$f" "$f"
    echo "    + $f"
  else
    echo "    ! introuvable (ignoré) : $f"
  fi
done

git add -A
if git diff --cached --quiet; then
  echo "==> Rien à committer (fichiers déjà identiques)."
else
  git commit -m "Import initial: pipeline topologie + persistance Supabase

Migré depuis depot_source : choose_topology(), db.py, migration SQL,
requirements.txt, .env.example."
  echo "==> Push vers origin/$TARGET_BRANCH"
  git push -u origin "$TARGET_BRANCH"
fi

echo "==> Terminé. Dépôt NetArchAI mis à jour."
