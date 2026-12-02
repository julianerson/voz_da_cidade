# Organização do Vozeirão da Cidade

## Estrutura

- `frasco.py`: ponto de entrada do servidor Flask.
- `pages/`: páginas HTML renderizadas pelo Flask.
- `src/backend/`: serviços Python usados pelo Flask.
- `src/database/`: SQL e documentação do Supabase.
- `src/scripts/`: JavaScript do navegador.
- `src/styles/`: CSS.
- `public/`: arquivos públicos como ícones e imagens estáticas.
- `docs/`: documentação e decisões de arquitetura.
- `docs/legado_mysql/`: experimento antigo em MySQL e serviço antigo de CPF, fora do fluxo ativo.
- `storage/`: arquivos gerados e uploads locais; não versionar.

## Executar

1. Criar `.env` a partir de `.env.example` e preencher as credenciais.
2. Instalar dependências: `python -m pip install -r requirements.txt`.
3. Executar: `python frasco.py`.

O Flask procura os HTML em `pages/` e serve os arquivos estáticos a partir de `src/` no endereço `/src/`.
