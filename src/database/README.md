# Banco de dados — Vozeirão da Cidade

Banco PostgreSQL hospedado no Supabase.

## Arquivos e ordem de execução

Execute no SQL Editor do Supabase, nesta ordem:

1. `schema.sql`
2. `policies.sql`
3. `functions.sql`
4. `seed.sql`

`DECISOES_DO_MODELO.md` registra as regras adotadas. `INTEGRACAO_FLASK.md` explica o contrato necessário entre o banco e o backend.

## Objetos criados

- `categorias_ocorrencia`: categorias disponíveis.
- `perfis`: nome e papel do usuário autenticado; CPF não é exigido.
- `ocorrencias`: relato, localização, urgência, status e protocolo.
- `contatos_ocorrencia`: nome e e-mail privados do autor.
- `imagens_ocorrencia`: caminhos das imagens associadas.
- `ocorrencias_mapa`: view pública sem dados pessoais.
- `registrar_ocorrencia(...)`: RPC que exige usuário autenticado e e-mail confirmado.

## Regras principais

- O Supabase Auth gerencia senha, login e confirmação de e-mail.
- O trigger cria o perfil após a criação da conta.
- O banco verifica a confirmação do e-mail no momento do registro.
- Ocorrências válidas nascem como `publicada`.
- O protocolo é gerado automaticamente no banco.
- O mapa não expõe nome, e-mail ou identificador do usuário.
- Clientes não têm permissão de escrita direta nas tabelas.
- A RPC recebe a identidade pelo JWT; não aceite `usuario_id` enviado pelo navegador.

## Atenção antes de executar

Este pacote foi preparado como instalação inicial para o schema `public` vazio. Não é um script de migração de um banco antigo com dados que devam ser preservados. Se houver objetos antigos com esses mesmos nomes, faça backup e confirme o estado do projeto antes de substituir.

O SQL cria as tabelas, permissões, funções, triggers, view e bucket. Ele não modifica `frasco.py`, `app_auth.js`, `app_sessao.js` ou o formulário HTML. A integração do backend é uma etapa separada e obrigatória para o fluxo funcionar de ponta a ponta.
