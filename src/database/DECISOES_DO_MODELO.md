# Decisoes de modelagem

1. **Ocorrencia, nao apenas reclamacao:** a tabela principal recebe o nome `ocorrencias` para comportar relatos urbanos e situacoes de risco, mantendo a proposta de localizacao e resposta.
2. **Dados publicos separados de dados pessoais:** nome e e-mail ficam em `contatos_ocorrencia`; o mapa nao recebe esses campos.
3. **Localizacao explicita:** latitude, longitude e precisao do GPS sao campos separados e validados.
4. **Moderacao antes da publicacao:** status inicial `pendente`; somente ocorrencias aprovadas podem aparecer na view do mapa.
5. **Categorias e urgencia opcionais no primeiro envio:** a estrutura ja suporta esses dados, mas os campos do formulario atual ainda precisam ser ampliados.
6. **Ajuda/voluntarios depois:** `apoios` depende de identidade de voluntarios e fluxo de atendimento, inexistentes no prototipo atual.
7. **Fotos depois:** `imagem_path` reserva o caminho do objeto no Storage; nao se deve gravar `C:\\fakepath\\...` como se fosse um arquivo enviado.
