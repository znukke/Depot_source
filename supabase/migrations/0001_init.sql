-- 0001_init.sql
-- Schéma initial pour la persistance des audits réseau et des règles de topologie.
-- Cohérent avec main.py : choose_topology() / build_carbone_payload().

-- ------------------------------------------------------------------------- --
--  Table des règles de topologie (seuils paramétrables sans redéploiement)  --
-- ------------------------------------------------------------------------- --
create table if not exists public.topology_rules (
    id           bigint generated always as identity primary key,
    cle          text unique not null,        -- ex: 'etoile_max_postes'
    valeur       numeric not null,            -- ex: 25
    description  text,
    updated_at   timestamptz not null default now()
);

-- Seuils par défaut, repris des constantes actuelles de main.py.
insert into public.topology_rules (cle, valeur, description) values
    ('etoile_max_postes',        25,   'Seuil postes sous lequel une étoile simple suffit (1 site).'),
    ('collapsed_core_max',       1000, 'Borne haute du nombre d''équipements pour un collapsed core.'),
    ('three_tier_min',           1000, 'Seuil d''équipements au-delà duquel on passe en three-tier.'),
    ('dc_dense_min_roles',       4,    'Nombre de rôles serveurs à partir duquel le DC est jugé dense.')
on conflict (cle) do nothing;

-- ------------------------------------------------------------------------- --
--  Table des audits (profil parsed + résultat de choose_topology)           --
-- ------------------------------------------------------------------------- --
create table if not exists public.audits (
    id                       uuid primary key default gen_random_uuid(),
    client_id                uuid references auth.users (id) on delete cascade,

    -- Profil d'entrée (champs de `parsed`).
    nb_postes                integer,
    nb_utilisateurs          integer,
    nb_sites                 text,
    roles_serveurs           jsonb default '[]'::jsonb,
    parsed                   jsonb,                 -- profil complet brut

    -- Résultat de choose_topology().
    topologie_recommandee    text,
    topologie_justification  text,
    details                  jsonb,                 -- details renvoyés par la fonction

    -- Optimisations.
    payload_hash             text,                  -- cache : on évite de régénérer
    pdf_path                 text,                  -- chemin dans Supabase Storage

    created_at               timestamptz not null default now()
);

create index if not exists audits_client_id_idx   on public.audits (client_id);
create index if not exists audits_payload_hash_idx on public.audits (payload_hash);

-- ------------------------------------------------------------------------- --
--  Row Level Security : chaque client ne voit que ses propres audits        --
-- ------------------------------------------------------------------------- --
alter table public.audits enable row level security;

drop policy if exists "audits_select_own" on public.audits;
create policy "audits_select_own"
    on public.audits for select
    using (auth.uid() = client_id);

drop policy if exists "audits_insert_own" on public.audits;
create policy "audits_insert_own"
    on public.audits for insert
    with check (auth.uid() = client_id);

-- Les règles de topologie sont en lecture seule pour les utilisateurs auth.
alter table public.topology_rules enable row level security;

drop policy if exists "topology_rules_read" on public.topology_rules;
create policy "topology_rules_read"
    on public.topology_rules for select
    using (true);
