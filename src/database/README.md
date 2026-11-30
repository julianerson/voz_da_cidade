# Banco de dados — Vozeirão da Cidade

Estrutura inicial preparada para Supabase (PostgreSQL), alinhada ao prototipo atual de mapa + formulario e a proposta de registrar ocorrencias geolocalizadas.

## O que existe no modelo

| Tabela/objeto | Uso |
|---|---|
| `categorias_ocorrencia` | Lista de tipos de ocorrencia. |
| `ocorrencias` | Descricao, coordenadas GPS, urgencia, status e caminho opcional de evidencia. |
| `contatos_ocorrencia` | Nome e e-mail privados do autor do relato. |
| `ocorrencias_mapa` | View publica com os campos seguros que o Leaflet precisa. |
| `registrar_ocorrencia()` | Funcao que cadastra ocorrencia + contato em uma unica transacao. |

## Relacionamentos

```mermaid
erDiagram
    CATEGORIAS_OCORRENCIA ||--o{ OCORRENCIAS : classifica
    OCORRENCIAS ||--|| CONTATOS_OCORRENCIA : possui
    OCORRENCIAS ||--o{ APOIOS : podera_receber
```

`APOIOS` aparece apenas como possibilidade futura no diagrama. A tabela ainda nao foi criada porque o prototipo nao possui login, cadastro de voluntarios nem fluxo de atendimento.

## Ordem de execucao

No painel do Supabase, abra **SQL Editor** e execute os arquivos nesta ordem:

1. `schema.sql`
2. `policies.sql`
3. `functions.sql`
4. `seed.sql`

Os arquivos sao SQL puro para o banco Supabase. Nao execute o conteudo de `INTEGRACAO_FLASK.md` como SQL; ele explica a adaptacao da API Python.

## Regras importantes

- Novos registros entram como `pendente`.
- O mapa consulta somente `publicada`, `em_atendimento` e `resolvida`.
- Nome e e-mail ficam em `contatos_ocorrencia`, sem leitura para visitantes.
- Visitantes nao recebem permissao direta de inserir, editar ou apagar linhas. O cadastro passa pela funcao `registrar_ocorrencia()`.
- A view `ocorrencias_mapa` e a unica fonte de dados do mapa.
- Nao use a chave `service_role`/secret no frontend ou no Git.

## O que ainda nao esta implementado

- Login e perfis de usuarios.
- Painel de moderacao.
- Upload real de fotos para o Supabase Storage.
- Cadastro de voluntarios e registro de atendimentos/apoios.
- Busca por raio ou proximidade com PostGIS.

Esses recursos devem entrar em etapas proprias, quando existirem telas e regras funcionais para eles. O campo `imagem_path` ja deixa reservado o local para guardar o caminho de uma evidencia no Storage, mas o upload ainda precisa ser implementado.

## Observacao sobre o codigo existente

O backend `frasco.py` atualmente grava e le arquivos em `reclamacoes.txt`. A pasta `database/` nao troca esse comportamento automaticamente. Consulte `INTEGRACAO_FLASK.md` para ligar as rotas Flask ao Supabase.
