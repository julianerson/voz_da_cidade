-- Vozeirao da Cidade | Permissoes e Row Level Security (RLS)
-- Execute depois de schema.sql.

alter table public.categorias_ocorrencia enable row level security;
alter table public.ocorrencias enable row level security;
alter table public.contatos_ocorrencia enable row level security;

grant usage on schema public to anon, authenticated;

-- Visitantes podem consultar apenas dados publicos e categorias ativas.
-- Nenhum cliente recebe permissao direta para inserir/editar/apagar ocorrencias.
revoke all on table public.categorias_ocorrencia from public, anon, authenticated;
revoke all on table public.ocorrencias from public, anon, authenticated;
revoke all on table public.contatos_ocorrencia from public, anon, authenticated;

grant select on table public.categorias_ocorrencia to anon, authenticated;
-- Permitir leitura apenas das colunas que podem ser usadas pela view publica.
-- imagem_path e updated_at continuam fora do alcance dos clientes comuns.
grant select (
    id,
    categoria_id,
    descricao,
    latitude,
    longitude,
    precisao_metros,
    nivel_urgencia,
    status,
    created_at
) on table public.ocorrencias to anon, authenticated;

-- Contatos nao possuem politica de leitura para visitantes ou usuarios comuns.
-- A gravacao sera feita somente pela funcao registrar_ocorrencia().

drop policy if exists "Categorias ativas podem ser consultadas" on public.categorias_ocorrencia;
create policy "Categorias ativas podem ser consultadas"
on public.categorias_ocorrencia
for select
to anon, authenticated
using (ativo = true);

drop policy if exists "Mapa consulta ocorrencias publicadas" on public.ocorrencias;
create policy "Mapa consulta ocorrencias publicadas"
on public.ocorrencias
for select
to anon, authenticated
using (status in ('publicada', 'em_atendimento', 'resolvida'));

-- View com somente os campos necessarios ao mapa. SECURITY INVOKER faz a view
-- respeitar as permissoes e politicas RLS das tabelas de origem (Postgres 15+).
create or replace view public.ocorrencias_mapa
with (security_invoker = true)
as
select
    o.id,
    o.descricao,
    o.latitude,
    o.longitude,
    o.precisao_metros,
    o.nivel_urgencia,
    o.status,
    o.created_at,
    c.nome as categoria
from public.ocorrencias as o
left join public.categorias_ocorrencia as c
    on c.id = o.categoria_id
where o.status in ('publicada', 'em_atendimento', 'resolvida');

grant select on public.ocorrencias_mapa to anon, authenticated;
