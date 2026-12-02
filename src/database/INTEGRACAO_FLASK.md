# Integração com Flask — Vozeirão da Cidade

Este documento descreve o contrato do banco novo. O `frasco.py` precisa encaminhar o token de acesso do usuário à RPC; não basta usar somente a chave secreta do projeto.

## Variáveis de ambiente

O servidor deve possuir:
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`
- `SUPABASE_SECRET_KEY` (somente no servidor)
- `FLASK_SECRET_KEY`

Nunca coloque `SUPABASE_SECRET_KEY` em JavaScript, HTML público ou Git.

## Cadastro e confirmação de e-mail

O cadastro deve usar Supabase Auth (`sign_up`) e enviar o nome como metadado:

```python
supabase.auth.sign_up({
    "email": email,
    "password": senha,
    "options": {"data": {"nome": nome}}
})
```

O Supabase deve estar configurado para exigir confirmação de e-mail. O trigger SQL cria automaticamente a linha em `public.perfis`. A conta só poderá registrar ocorrências depois que `auth.users.email_confirmed_at` estiver preenchido.

A URL de redirecionamento da confirmação deve estar configurada em Authentication > URL Configuration no painel Supabase.

## Login e sessão

Depois do login, o frontend deve manter a sessão retornada pelo Supabase de forma segura e enviar o `access_token` ao Flask em cada operação autenticada. O Flask deve validar o token e executar a RPC usando um cliente Supabase autenticado com esse token (chave publicável + JWT do usuário).

Não confie em `usuario_id`, nome ou e-mail enviados livremente pelo navegador. A função SQL obtém a identidade de `auth.uid()` a partir do JWT.

## Registrar ocorrência

A RPC é `registrar_ocorrencia` e recebe:

```json
{
  "p_descricao": "Descrição com pelo menos 10 caracteres",
  "p_latitude": -19.9,
  "p_longitude": -43.9,
  "p_precisao_metros": 12.5,
  "p_categoria_id": 1,
  "p_nivel_urgencia": 2,
  "p_imagens": []
}
```

`p_categoria_id`, `p_nivel_urgencia`, `p_precisao_metros` e `p_imagens` podem ser nulos/vazios conforme o caso. A RPC retorna uma linha com `id` e `protocolo`.

A função:
- rejeita usuários sem sessão;
- rejeita e-mails ainda não confirmados;
- valida descrição e coordenadas;
- grava contato privado;
- publica a ocorrência automaticamente;
- gera o protocolo no banco.

## Mapa público

A rota `GET /api/reclamacoes` deve consultar `ocorrencias_mapa`, selecionando:

`id, protocolo, descricao, latitude, longitude, precisao_metros, nivel_urgencia, status, created_at, categoria, imagens`

A view não contém nome nem e-mail. No popup do Leaflet, use `textContent` para inserir conteúdo enviado por usuários; não concatene a descrição diretamente em HTML.

## Imagens

O bucket `ocorrencias-imagens` é público para leitura. O upload deve ser feito no Flask usando a chave secreta, nunca no navegador com essa chave. A RPC recebe os caminhos já enviados e exige que comecem com o UUID do usuário seguido de `/`.

## Importante sobre o código atual

Este pacote substitui a estrutura SQL, mas não altera automaticamente as rotas Flask nem os scripts do navegador. Antes de testar cadastro e envio, ajuste `frasco.py` para:
1. implementar cadastro/login com Supabase Auth;
2. validar e encaminhar o access token do usuário à RPC;
3. consultar a view `ocorrencias_mapa`;
4. devolver o protocolo na resposta do envio.

O endpoint antigo que chama `registrar_ocorrencia` sem JWT do usuário não atende ao novo requisito e deve ser substituído.
