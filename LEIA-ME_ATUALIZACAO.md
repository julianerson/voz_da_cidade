# Atualização: contas com CPF verificado + imagens nas reclamações

Copie estes arquivos por cima do projeto (mesmas pastas) e siga os passos.

## Passo a passo
1. **Supabase → SQL Editor:** execute `src/database/migracao_usuarios_imagens.sql`
   (depois de schema.sql, policies.sql e functions.sql).
2. **Supabase → Authentication → Sign In / Providers:** desligue
   "Allow new users to sign up". Assim a única porta de cadastro é o Flask
   (que confere o CPF). Sem isso, qualquer pessoa cria conta direto na API.
3. **Supabase → Project Settings → API Keys:** copie a chave **secret** (`sb_secret_...`).
4. **.env:** acrescente as variáveis novas (veja `env.example`):
   SUPABASE_SECRET_KEY, FLASK_SECRET_KEY, CPF_PEPPER, CPF_PROVIDER, APP_ENV.
5. `pip install -r requirements.txt`
6. `python frasco.py` → http://127.0.0.1:5000

## Verificação do CPF
- `CPF_PROVIDER=desligado` → só confere os dígitos (serve para testar; NÃO prova que o CPF existe).
- `CPF_PROVIDER=nfeio` → consulta CPF + data de nascimento na base da Receita via API paga.
  Confira URL, cabeçalho de autenticação e textos de "status" na documentação do provedor.
- Em `APP_ENV=producao` o modo "desligado" é recusado.

## Mapa vazio?
Novas ocorrências nascem como `pendente` e o mapa só mostra `publicada`,
`em_atendimento` e `resolvida`. Para publicar uma:
`update public.ocorrencias set status = 'publicada' where id = '<uuid>';`
