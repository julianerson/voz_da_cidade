# Decisões do modelo — Vozeirão da Cidade

1. **CPF não obrigatório:** o cadastro utiliza nome, e-mail e senha. O banco não armazena CPF.
2. **Conta confirmada:** somente usuários autenticados com `email_confirmed_at` preenchido no Supabase Auth podem registrar ocorrências.
3. **Publicação automática:** uma ocorrência válida nasce com status `publicada` e pode aparecer imediatamente no mapa.
4. **Protocolo:** cada ocorrência recebe um protocolo único no banco, no formato `VC-AAAA-000001`.
5. **Privacidade:** nome e e-mail ficam em `contatos_ocorrencia`; a view pública `ocorrencias_mapa` não os expõe.
6. **Localização:** latitude, longitude e precisão do GPS são armazenadas separadamente e validadas.
7. **Categorias e urgência:** são opcionais no envio inicial; o banco já suporta os campos.
8. **Imagens:** até três imagens por ocorrência, no bucket `ocorrencias-imagens`; upload pelo servidor Flask.
9. **Moderação posterior:** administradores poderão alterar o status para `em_atendimento`, `resolvida` ou `rejeitada`. A publicação inicial não depende de aprovação.
10. **Voluntários/apoios:** ficam para uma etapa futura, quando houver fluxo de atendimento.
