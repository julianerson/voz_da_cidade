-- VOZEIRAO DA CIDADE | RLS E PERMISSOES
-- Execute depois de schema.sql.

alter table public.categorias_ocorrencia enable row level security;
alter table public.perfis enable row level security;
alter table public.ocorrencias enable row level security;
alter table public.contatos_ocorrencia enable row level security;
alter table public.imagens_ocorrencia enable row level security;

grant usage on schema public to anon, authenticated;

-- Comeca negando tudo; concedemos apenas o necessario.
revoke all on table public.categorias_ocorrencia from public, anon, authenticated;
revoke all on table public.perfis from public, anon, authenticated;
revoke all on table public.ocorrencias from public, anon, authenticated;
revoke all on table public.contatos_ocorrencia from public, anon, authenticated;
revoke all on table public.imagens_ocorrencia from public, anon, authenticated;

-- Categorias ativas podem ser consultadas pelo site.
grant select on public.categorias_ocorrencia to anon, authenticated;
drop policy if exists "Categorias ativas publicas" on public.categorias_ocorrencia;
create policy "Categorias ativas publicas"
on public.categorias_ocorrencia
for select to anon, authenticated
using (ativo = true);

-- Usuario autenticado pode consultar somente seu proprio perfil.
grant select (id, nome, papel, created_at, updated_at)
on public.perfis to authenticated;
drop policy if exists "Usuario le o proprio perfil" on public.perfis;
create policy "Usuario le o proprio perfil"
on public.perfis
for select to authenticated
using (id = (select auth.uid()));

-- Mapa: somente colunas publicas e ocorrencias publicadas.
grant select (
    id, protocolo, categoria_id, descricao, latitude, longitude,
    precisao_metros, nivel_urgencia, status, created_at
) on public.ocorrencias to anon, authenticated;

drop policy if exists "Mapa ve ocorrencias publicas" on public.ocorrencias;
create policy "Mapa ve ocorrencias publicas"
on public.ocorrencias
for select to anon, authenticated
using (status in ('publicada', 'em_atendimento', 'resolvida'));

-- Imagens associadas apenas a ocorrencias visiveis no mapa.
grant select (ocorrencia_id, caminho, ordem)
on public.imagens_ocorrencia to anon, authenticated;
drop policy if exists "Imagens de ocorrencias publicas" on public.imagens_ocorrencia;
create policy "Imagens de ocorrencias publicas"
on public.imagens_ocorrencia
for select to anon, authenticated
using (
    exists (
        select 1
        from public.ocorrencias as o
        where o.id = imagens_ocorrencia.ocorrencia_id
          and o.status in ('publicada', 'em_atendimento', 'resolvida')
    )
);

-- Nenhuma permissao de leitura para contatos pessoais.
-- Nenhum INSERT/UPDATE/DELETE direto e concedido aos clientes.
-- Cadastro de ocorrencias ocorre exclusivamente pela RPC autenticada.

create or replace view public.ocorrencias_mapa
with (security_invoker = true)
as
select
    o.id,
    o.protocolo,
    o.descricao,
    o.latitude,
    o.longitude,
    o.precisao_metros,
    o.nivel_urgencia,
    o.status,
    o.created_at,
    c.nome as categoria,
    coalesce(
        (
            select array_agg(i.caminho order by i.ordem)
            from public.imagens_ocorrencia as i
            where i.ocorrencia_id = o.id
        ),
        '{}'::text[]
    ) as imagens
from public.ocorrencias as o
left join public.categorias_ocorrencia as c
    on c.id = o.categoria_id
where o.status in ('publicada', 'em_atendimento', 'resolvida');

grant select on public.ocorrencias_mapa to anon, authenticated;
