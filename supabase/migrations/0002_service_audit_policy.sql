-- 0002_service_audit_policy.sql
-- Pipeline backend SANS login : on persiste des audits "service" (client_id
-- NULL) avec la clé publishable/anon, sans exposer la clé service_role.
--
-- Les policies par-utilisateur de 0001 (auth.uid() = client_id) restent en
-- place : un futur mode multi-utilisateur continuera de fonctionner.

-- --------------------------------------------------------------------------- --
--  Table audits : lignes "service" (client_id IS NULL)                        --
-- --------------------------------------------------------------------------- --
drop policy if exists "audits_service_insert" on public.audits;
create policy "audits_service_insert"
    on public.audits for insert
    to anon, authenticated
    with check (client_id is null);

drop policy if exists "audits_service_select" on public.audits;
create policy "audits_service_select"
    on public.audits for select
    to anon, authenticated
    using (client_id is null);

-- --------------------------------------------------------------------------- --
--  Storage : bucket 'audits' — upload/lecture des PDF par le pipeline service --
--  (Le bucket doit exister : Storage -> New bucket -> "audits", privé.)       --
-- --------------------------------------------------------------------------- --
drop policy if exists "audits_bucket_insert" on storage.objects;
create policy "audits_bucket_insert"
    on storage.objects for insert
    to anon, authenticated
    with check (bucket_id = 'audits');

drop policy if exists "audits_bucket_select" on storage.objects;
create policy "audits_bucket_select"
    on storage.objects for select
    to anon, authenticated
    using (bucket_id = 'audits');

drop policy if exists "audits_bucket_update" on storage.objects;
create policy "audits_bucket_update"
    on storage.objects for update
    to anon, authenticated
    using (bucket_id = 'audits')
    with check (bucket_id = 'audits');
