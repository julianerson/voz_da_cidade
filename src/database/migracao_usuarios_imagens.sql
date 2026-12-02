-- Vozeirao da Cidade | Migracao: contas de usuario (com CPF verificado) + imagens
-- Execute no SQL Editor do Supabase DEPOIS de schema.sql, policies.sql e functions.sql.
-- Pode ser executado mais de uma vez (idempotente).

-- ==========================================================
-- 1. PERFIS (1 linha por usuario do Supabase Auth)
--    O CPF NUNCA e guardado em texto: so um HMAC dele (cpf_hash),
--    suficiente para impedir duas contas com o mesmo CPF.
-- ==========================================================

create table if not exists public.perfis (
    id uuid primary key references auth.users(id) on delete cascade,
    nome varchar(120) not null,
    cpf_hash text not null unique,
    cpf_verificado_em timestamptz not null default now(),
    created_at timestamptz not null default now(),

    constraint perfis_nome_valido
        check (char_length(btrim(nome)) between 1 and 120)
);

alter table public.perfis enable row level security;

revoke all on table public.perfis from public, anon, authenticated;

-- O usuario le so o proprio perfil e so estas colunas (cpf_hash fica de fora).
grant select (id, nome, cpf_verificado_em, created_at)
    on table public.perfis to authenticated;

drop policy if exists "Perfil: o dono le o proprio" on public.perfis;
create policy "Perfil: o dono le o proprio"
on public.perfis
for select
to authenticated
using (id = (select auth.uid()));

-- Ninguem (anon/authenticated) insere ou altera perfis: so o Flask,
-- usando a chave secreta, depois de verificar o CPF.


-- ==========================================================
-- 2. QUEM CRIOU A OCORRENCIA
-- ==========================================================

alter table public.ocorrencias
    add column if not exists usuario_id uuid
    references auth.users(id) on delete set null;   -- apagar a conta nao apaga o relato

create index if not exists idx_ocorrencias_usuario
    on public.ocorrencias (usuario_id, created_at desc);

-- usuario_id nao esta no GRANT SELECT de policies.sql, entao o mapa publico nao o enxerga.


-- ==========================================================
-- 3. IMAGENS DAS OCORRENCIAS (ate 3 por ocorrencia)
-- ==========================================================

create table if not exists public.imagens_ocorrencia (
    id uuid primary key default gen_random_uuid(),
    ocorrencia_id uuid not null
        references public.ocorrencias(id) on delete cascade,
    path text not null,
    ordem smallint not null default 1,
    created_at timestamptz not null default now(),

    constraint imagens_ordem_valida check (ordem between 1 and 3),
    constraint imagens_ordem_unica unique (ocorrencia_id, ordem)
);

alter table public.imagens_ocorrencia enable row level security;

revoke all on table public.imagens_ocorrencia from public, anon, authenticated;

grant select (ocorrencia_id, path, ordem)
    on table public.imagens_ocorrencia to anon, authenticated;

drop policy if exists "Imagens de ocorrencias publicas" on public.imagens_ocorrencia;
create policy "Imagens de ocorrencias publicas"
on public.imagens_ocorrencia
for select
to anon, authenticated
using (
    exists (
        select 1
        from public.ocorrencias as o
        where o.id = imagens_ocorrencia.ocorrencia_id
          and o.status in ('publicada', 'em_atendimento', 'resolvida')
    )
);


-- ==========================================================
-- 4. VIEW DO MAPA, agora com a lista de imagens (coluna nova no FIM)
-- ==========================================================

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
    c.nome as categoria,
    coalesce(
        (
            select array_agg(i.path order by i.ordem)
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


-- ==========================================================
-- 5. BUCKET DE IMAGENS (Supabase Storage)
--    Leitura publica pela URL; ESCRITA so com a chave secreta do Flask
--    (nenhuma policy de insert/update/delete em storage.objects para clientes).
-- ==========================================================

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('ocorrencias-imagens', 'ocorrencias-imagens', true, 5242880, array['image/jpeg'])
on conflict (id) do update
set public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;


-- ==========================================================
-- 6. NOVA FUNCAO: registrar_ocorrencia_v2 (exige usuario logado e verificado)
--    Usa auth.uid(): o id vem do TOKEN, nao de um parametro que o cliente poderia forjar.
-- ==========================================================

create or replace function public.registrar_ocorrencia_v2(
    p_descricao text,
    p_latitude double precision,
    p_longitude double precision,
    p_precisao_metros double precision default null,
    p_categoria_id smallint default null,
    p_nivel_urgencia smallint default null,
    p_imagens text[] default '{}'
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_nome text;
    v_email text;
    v_recentes integer;
    v_total_imagens integer;
    v_i integer;
    v_ocorrencia_id uuid;
begin
    -- Prefixo [usr] = mensagem segura para mostrar ao usuario.
    if v_uid is null then
        raise exception '[usr] Entre na sua conta para registrar uma ocorrencia.';
    end if;

    select p.nome into v_nome
    from public.perfis as p
    where p.id = v_uid;

    if v_nome is null then
        raise exception '[usr] Sua conta ainda nao tem CPF verificado.';
    end if;

    select u.email into v_email
    from auth.users as u
    where u.id = v_uid;

    -- Limite simples anti-spam: 10 ocorrencias por hora por usuario.
    select count(*) into v_recentes
    from public.ocorrencias as o
    where o.usuario_id = v_uid
      and o.created_at > pg_catalog.now() - interval '1 hour';

    if v_recentes >= 10 then
        raise exception '[usr] Limite de 10 ocorrencias por hora atingido. Tente novamente mais tarde.';
    end if;

    if p_descricao is null
       or char_length(btrim(p_descricao)) not between 10 and 5000 then
        raise exception '[usr] A descricao deve ter entre 10 e 5000 caracteres.';
    end if;

    if p_latitude is null or p_latitude not between -90 and 90 then
        raise exception '[usr] Latitude invalida.';
    end if;

    if p_longitude is null or p_longitude not between -180 and 180 then
        raise exception '[usr] Longitude invalida.';
    end if;

    if p_precisao_metros is not null
       and p_precisao_metros not between 0 and 100000 then
        raise exception '[usr] Precisao de localizacao invalida.';
    end if;

    if p_nivel_urgencia is not null
       and p_nivel_urgencia not between 1 and 5 then
        raise exception '[usr] Nivel de urgencia deve ficar entre 1 e 5.';
    end if;

    if p_categoria_id is not null and not exists (
        select 1
        from public.categorias_ocorrencia as cat
        where cat.id = p_categoria_id and cat.ativo = true
    ) then
        raise exception '[usr] Categoria inexistente ou inativa.';
    end if;

    v_total_imagens := coalesce(array_length(p_imagens, 1), 0);

    if v_total_imagens > 3 then
        raise exception '[usr] Envie no maximo 3 imagens.';
    end if;

    insert into public.ocorrencias (
        categoria_id, descricao, latitude, longitude,
        precisao_metros, nivel_urgencia, status, usuario_id
    ) values (
        p_categoria_id, btrim(p_descricao), p_latitude, p_longitude,
        p_precisao_metros, p_nivel_urgencia, 'pendente', v_uid
    )
    returning id into v_ocorrencia_id;

    for v_i in 1 .. v_total_imagens loop
        -- Cada caminho precisa estar na pasta do proprio usuario: "<uuid>/<arquivo>.jpg"
        if p_imagens[v_i] is null
           or left(p_imagens[v_i], 37) <> v_uid::text || '/' then
            raise exception 'Caminho de imagem invalido.';
        end if;

        insert into public.imagens_ocorrencia (ocorrencia_id, path, ordem)
        values (v_ocorrencia_id, p_imagens[v_i], v_i);
    end loop;

    insert into public.contatos_ocorrencia (ocorrencia_id, nome, email)
    values (v_ocorrencia_id, v_nome, lower(btrim(coalesce(v_email, 'sem-email@invalido.local'))));

    return v_ocorrencia_id;
end;
$$;

revoke all on function public.registrar_ocorrencia_v2(
    text, double precision, double precision, double precision,
    smallint, smallint, text[]
) from public, anon;

grant execute on function public.registrar_ocorrencia_v2(
    text, double precision, double precision, double precision,
    smallint, smallint, text[]
) to authenticated;

-- FECHA A PORTA ANTIGA: a funcao registrar_ocorrencia() era chamavel por qualquer
-- pessoa com a chave publica (direto na API do Supabase, sem passar pelo Flask),
-- o que ignoraria login e CPF.
revoke execute on function public.registrar_ocorrencia(
    text, text, text, double precision, double precision,
    double precision, smallint, smallint
) from anon, authenticated;


-- ==========================================================
-- OPCIONAL: publicar uma ocorrencia (o mapa so mostra status 'publicada',
-- 'em_atendimento' ou 'resolvida'; novas ocorrencias nascem 'pendente').
--   update public.ocorrencias set status = 'publicada' where id = '<uuid>';
-- ==========================================================
