import json
import os
import threading
import time
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from docx import Document

app = Flask(
    __name__,
    template_folder='.',
    static_folder='src',
    static_url_path='/src'
)

def verificar_e_gerar_relatorio_mensal():
    hoje = datetime.now()
    if hoje.day == 25:
        nome_arquivo = f"relatorio_reclamacoes.docx"
        
        if not os.path.exists(nome_arquivo):
            doc = Document()
            doc.add_heading(f"Relatório de Reclamações - {hoje.strftime('%m/%Y')}", level=1)
            doc.add_paragraph(f"Relatório gerado automaticamente em {hoje.strftime('%d/%m/%Y às %H:%M:%S')}.")
            
            if os.path.exists("reclamacoes.txt"):
                with open("reclamacoes.txt", "r", encoding="utf-8") as arquivo:
                    for linha in arquivo:
                        if linha.strip():
                            item = json.loads(linha)
                            doc.add_paragraph(f"• {item}", style="List Bullet")
            else:
                doc.add_paragraph("Nenhuma reclamação registrada até o momento.")
                
            doc.save(nome_arquivo)
            print(f"[INFO] Relatório '{nome_arquivo}' gerado com sucesso!")

def agendador_em_segundo_plano():
    while True:
        verificar_e_gerar_relatorio_mensal()
        time.sleep(3600)  # Espera 1 hora (3600 segundos) antes de checar novamente

@app.route('/')
def hello():
    return render_template('index.html')

@app.route('/reclame_aqui.html')
def reclame_aqui():
    return render_template('reclame_aqui.html')

@app.route('/api/reclamacao', methods=['POST'])
def receber_reclamacao():
    dados = request.get_json()
    dados["data_hora"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    with open("reclamacoes.txt", "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(dados, ensure_ascii=False) + "\n")

    verificar_e_gerar_relatorio_mensal()

    return jsonify({
        "status": "sucesso",
        "mensagem": "Reclamação salva no arquivo de texto!"
    }), 201

@app.route('/api/reclamacoes', methods=['GET'])
def listar_reclamacoes():
    verificar_e_gerar_relatorio_mensal()
    lista = []
    if os.path.exists("reclamacoes.txt"):
        with open("reclamacoes.txt", "r", encoding="utf-8") as arquivo:
            for linha in arquivo:
                if linha.strip():
                    lista.append(json.loads(linha))
    return jsonify(lista)

if __name__ == "__main__":
    verificar_e_gerar_relatorio_mensal()

    # Inicia o servidor Flask normalmente (sem while True)
    app.run(debug=True, use_reloader=False)
