-- Categorias iniciais do Vozeirao da Cidade.
-- Pode ser executado novamente sem duplicar categorias.

insert into public.categorias_ocorrencia (slug, nome, descricao)
values
    ('incendio', 'Incendio', 'Focos de incendio ou fumaca.'),
    ('enchente-alagamento', 'Enchente ou alagamento', 'Acumulo de agua, inundacao ou risco relacionado.'),
    ('deslizamento', 'Deslizamento', 'Deslizamento de terra ou risco de encosta.'),
    ('acidente', 'Acidente', 'Acidentes que precisam ser comunicados.'),
    ('risco-estrutural', 'Risco estrutural', 'Queda, dano ou instabilidade de estruturas.'),
    ('pessoa-em-perigo', 'Pessoa em perigo', 'Situacao em que uma pessoa pode estar em risco.'),
    ('outro', 'Outro', 'Ocorrencia que nao se encaixa nas demais categorias.')
on conflict (slug) do update
set nome = excluded.nome,
    descricao = excluded.descricao,
    ativo = true;
