-- VOZEIRAO DA CIDADE | FUNCOES E TRIGGERS
-- Execute depois de schema.sql e policies.sql.

-- Atualiza updated_at automaticamente.
create or replace function public.atualizar_data_modificacao()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.updated_at = pg_catalog.now();
    return new;
end;
$$;

drop trigger if exists trg_perfis_updated_at on public.perfis;
create trigger trg_perfis_updated_at
before update on public.perfis
for each row execute function public.atualizar_data_modificacao();

drop trigger if exists trg_ocorrencias_updated_at on public.ocorrencias;
create trigger trg_ocorrencias_updated_at
before update on public.ocorrencias
for each row execute function public.atualizar_data_modificacao();

-- Gera protocolo no servidor: VC-AAAA-000001.
create or replace function public.gerar_protocolo_ocorrencia()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    if new.protocolo is null or btrim(new.protocolo) = '' then
        new.protocolo :=
            'VC-' ||
            to_char(coalesce(new.created_at, pg_catalog.now()) at time zone 'UTC', 'YYYY') ||
            '-' ||
            lpad(pg_catalog.nextval('public.protocolo_ocorrencias_seq'::regclass)::text, 6, '0');
    end if;
    return new;
end;
$$;

drop trigger if exists trg_gerar_protocolo on public.ocorrencias;
create trigger trg_gerar_protocolo
before insert on public.ocorrencias
for each row execute function public.gerar_protocolo_ocorrencia();

-- Cria o perfil quando o Supabase Auth cria a conta.
-- O usuario ainda precisa confirmar o e-mail antes de registrar ocorrencias.
create or replace function public.criar_perfil_novo_usuario()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_nome text;
begin
    v_nome := coalesce(
        nullif(btrim(new.raw_user_meta_data ->> 'nome'), ''),
        nullif(split_part(coalesce(new.email, ''), '@', 1), ''),
        'Usuario'
    );

    insert into public.perfis (id, nome)
    values (new.id, left(v_nome, 120))
    on conflict (id) do nothing;

    return new;
end;
$$;

drop trigger if exists on_auth_user_created_vozeirao on auth.users;
create trigger on_auth_user_created_vozeirao
after insert on auth.users
for each row execute function public.criar_perfil_novo_usuario();

-- Registro seguro: exige sessao autenticada e e-mail confirmado.
-- A ocorrencia nasce como PUBLICADA e recebe protocolo automaticamente.
create or replace function public.registrar_ocorrencia(
    p_descricao text,
    p_latitude double precision,
    p_longitude double precision,
    p_precisao_metros double precision default null,
    p_categoria_id smallint default null,
    p_nivel_urgencia smallint default null,
    p_imagens text[] default '{}'::text[]
)
returns table (id uuid, protocolo text)
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_email text;
    v_email_confirmado timestamptz;
    v_nome text;
    v_total_imagens integer;
    v_i integer;
    v_ocorrencia_id uuid;
    v_protocolo text;
begin
    if v_uid is null then
        raise exception '[usr] Entre na sua conta para registrar uma ocorrencia.';
    end if;

    select u.email, u.email_confirmed_at
      into v_email, v_email_confirmado
    from auth.users as u
    where u.id = v_uid;

    if v_email is null or v_email_confirmado is null then
        raise exception '[usr] Confirme seu e-mail antes de registrar uma ocorrencia.';
    end if;

    select p.nome into v_nome
    from public.perfis as p
    where p.id = v_uid;

    if v_nome is null then
        raise exception '[usr] Nao foi possivel localizar seu perfil. Entre em contato com o suporte.';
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
        usuario_id, categoria_id, descricao, latitude, longitude,
        precisao_metros, nivel_urgencia, status
    ) values (
        v_uid, p_categoria_id, btrim(p_descricao), p_latitude, p_longitude,
        p_precisao_metros, p_nivel_urgencia, 'publicada'
    )
    returning ocorrencias.id, ocorrencias.protocolo
    into v_ocorrencia_id, v_protocolo;

    if v_total_imagens > 0 then
        for v_i in 1..v_total_imagens loop
            if p_imagens[v_i] is null
               or left(p_imagens[v_i], char_length(v_uid::text) + 1) <> v_uid::text || '/' then
                raise exception '[usr] Caminho de imagem invalido.';
            end if;

            insert into public.imagens_ocorrencia (ocorrencia_id, caminho, ordem)
            values (v_ocorrencia_id, p_imagens[v_i], v_i);
        end loop;
    end if;

    insert into public.contatos_ocorrencia (ocorrencia_id, usuario_id, nome, email)
    values (v_ocorrencia_id, v_uid, v_nome, lower(btrim(v_email)));

    return query select v_ocorrencia_id, v_protocolo;
end;
$$;

revoke all on function public.atualizar_data_modificacao() from public;
revoke all on function public.gerar_protocolo_ocorrencia() from public;
revoke all on function public.criar_perfil_novo_usuario() from public;
revoke all on function public.registrar_ocorrencia(
    text, double precision, double precision, double precision,
    smallint, smallint, text[]
) from public, anon;

grant execute on function public.registrar_ocorrencia(
    text, double precision, double precision, double precision,
    smallint, smallint, text[]
) to authenticated;
