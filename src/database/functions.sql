-- Vozeirao da Cidade | Funcao segura para registrar uma ocorrencia.
-- Execute depois de schema.sql e policies.sql.
-- A funcao grava o relato e o contato em uma unica transacao.

create or replace function public.registrar_ocorrencia(
    p_nome text,
    p_email text,
    p_descricao text,
    p_latitude double precision,
    p_longitude double precision,
    p_precisao_metros double precision default null,
    p_categoria_id smallint default null,
    p_nivel_urgencia smallint default null
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_ocorrencia_id uuid;
begin
    if p_nome is null or char_length(btrim(p_nome)) not between 1 and 120 then
        raise exception 'Informe um nome com ate 120 caracteres.';
    end if;

    if p_email is null
       or char_length(btrim(p_email)) not between 5 and 254
       or position('@' in p_email) = 0 then
        raise exception 'Informe um e-mail valido.';
    end if;

    if p_descricao is null
       or char_length(btrim(p_descricao)) not between 10 and 5000 then
        raise exception 'A descricao deve ter entre 10 e 5000 caracteres.';
    end if;

    if p_latitude is null or p_latitude not between -90 and 90 then
        raise exception 'Latitude invalida.';
    end if;

    if p_longitude is null or p_longitude not between -180 and 180 then
        raise exception 'Longitude invalida.';
    end if;

    if p_precisao_metros is not null
       and p_precisao_metros not between 0 and 100000 then
        raise exception 'Precisao de localizacao invalida.';
    end if;

    if p_nivel_urgencia is not null
       and p_nivel_urgencia not between 1 and 5 then
        raise exception 'Nivel de urgencia deve ficar entre 1 e 5.';
    end if;

    if p_categoria_id is not null and not exists (
        select 1
        from public.categorias_ocorrencia as cat
        where cat.id = p_categoria_id and cat.ativo = true
    ) then
        raise exception 'Categoria inexistente ou inativa.';
    end if;

    insert into public.ocorrencias (
        categoria_id,
        descricao,
        latitude,
        longitude,
        precisao_metros,
        nivel_urgencia,
        status
    ) values (
        p_categoria_id,
        btrim(p_descricao),
        p_latitude,
        p_longitude,
        p_precisao_metros,
        p_nivel_urgencia,
        'pendente'
    )
    returning id into v_ocorrencia_id;

    insert into public.contatos_ocorrencia (
        ocorrencia_id,
        nome,
        email
    ) values (
        v_ocorrencia_id,
        btrim(p_nome),
        lower(btrim(p_email))
    );

    return v_ocorrencia_id;
end;
$$;

-- Uma funcao SECURITY DEFINER deve ter EXECUTE restrito e search_path fixado.
revoke all on function public.registrar_ocorrencia(
    text, text, text, double precision, double precision,
    double precision, smallint, smallint
) from public;

grant execute on function public.registrar_ocorrencia(
    text, text, text, double precision, double precision,
    double precision, smallint, smallint
) to anon, authenticated;
