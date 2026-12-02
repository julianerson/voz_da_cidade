# Integracao com o Flask existente

O projeto ja possui `frasco.py` com duas rotas:

- `POST /api/reclamacao`: recebe o formulario.
- `GET /api/reclamacoes`: devolve os pontos usados pelo Leaflet.

A ideia e manter essas rotas para nao refazer o frontend de uma vez. O Flask deixa de ler/escrever `reclamacoes.txt` e passa a consultar o Supabase.

## 1. Variaveis de ambiente

No ambiente do servidor Flask, configure:

```env
SUPABASE_URL=https://SEU-PROJETO.supabase.co
SUPABASE_ANON_KEY=SUA_CHAVE_PUBLICAVEL
```

Use a chave publicavel/anonima para as operacoes comuns, que precisam respeitar as politicas RLS. Nunca coloque uma chave `service_role` ou secret key no JavaScript do navegador, no Git ou em arquivos publicos.

## 2. Instalar dependencias

```bash
pip install supabase python-dotenv
```

## 3. Criar o cliente no Flask

Exemplo de inicializacao (adapte ao inicio de `frasco.py`):

```python
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_ANON_KEY"]
)
```

## 4. Adaptar o POST `/api/reclamacao`

O formulario atual envia `nome`, `email`, `reclamacao`, `latitude` e `longitude`. A funcao SQL espera estes dados com nomes de parametros `p_...`:

```python
@app.route('/api/reclamacao', methods=['POST'])
def receber_reclamacao():
    dados = request.get_json(silent=True) or {}

    resultado = supabase.rpc("registrar_ocorrencia", {
        "p_nome": dados.get("nome"),
        "p_email": dados.get("email"),
        "p_descricao": dados.get("reclamacao"),
        "p_latitude": dados.get("latitude"),
        "p_longitude": dados.get("longitude"),
        "p_precisao_metros": dados.get("precisao_metros"),
        "p_categoria_id": dados.get("categoria_id"),
        "p_nivel_urgencia": dados.get("nivel_urgencia")
    }).execute()

    return jsonify({
        "status": "sucesso",
        "mensagem": "Ocorrencia recebida para analise.",
        "id": resultado.data
    }), 201
```

Em producao, trate erros do Supabase e devolva mensagens adequadas sem expor detalhes internos do banco.

## 5. Adaptar o GET `/api/reclamacoes`

A rota do mapa passa a consultar a view publica:

```python
@app.route('/api/reclamacoes', methods=['GET'])
def listar_reclamacoes():
    resultado = (
        supabase.table("ocorrencias_mapa")
        .select("id, descricao, latitude, longitude, categoria, nivel_urgencia, status, created_at")
        .order("created_at", desc=True)
        .execute()
    )
    return jsonify(resultado.data)
```

A view nao retorna nome nem e-mail. Atualize o popup do Leaflet para exibir categoria, descricao, urgencia e status, sem mostrar dados de contato.

## 6. Ajustes necessarios no frontend atual

- `app_reclame.js` procura `document.getElementById("imagem")`, mas `reclame_aqui.html` nao possui um campo com esse ID. Hoje, `imagem.value` pode gerar erro. Remova essa leitura enquanto nao existir upload real.
- O formulario atual nao possui campos de categoria ou urgencia. Os parametros correspondentes da funcao aceitam `null` ate que esses campos sejam adicionados.
- `obterLocalizacao()` ja recebe `precisao`; envie `localizacao.precisao` como `precisao_metros` caso queira guardar a precisao do GPS.
- `app.js` usa `ponto.nome`, `ponto.email` e `ponto.reclamacao`. A view nova retorna `categoria` e `descricao`. Altere os nomes usados no popup.
- Nao injete descricao de usuario diretamente como HTML do popup. Use elementos DOM e `textContent` para evitar interpretacao de HTML enviado por visitantes.
- Novas ocorrencias ficam com status `pendente`; por isso, nao aparecem no mapa antes de serem aprovadas.

## 7. Aprovar uma ocorrencia para aparecer no mapa

No SQL Editor do Supabase, depois de revisar o relato:

```sql
update public.ocorrencias
set status = 'publicada'
where id = 'UUID_DA_OCORRENCIA';
```

A aprovacao deve ser feita por uma pessoa autorizada. Nao crie uma permissao publica para alterar status.
