"""
[Conceitos: Mapeamento de Arquivos + Tratamento de Erros]

Camada de persistência do Educa-Med. É o ÚNICO ponto que grava dados.

- Com credencial do Firebase configurada -> grava no Cloud Firestore
  (coleção "educa-med", um documento por conjunto de dados).
- Sem credencial -> grava em arquivos JSON na pasta "dados/" (modo local).

O resto do sistema só chama ler_json() e salvar_json(); não sabe qual
dos dois está em uso.
"""

import json
import os
from pathlib import Path

# Variáveis com o caminho de cada arquivo usado no modo local
PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
ARQUIVO_TAREFAS = PASTA_DADOS / "tarefas.json"
ARQUIVO_RESPOSTAS = PASTA_DADOS / "respostas_ia.json"
ARQUIVO_PERFIL = PASTA_DADOS / "perfil.json"
ARQUIVO_HISTORICO = PASTA_DADOS / "historico_chat.json"

COLECAO_FIRESTORE = os.getenv("FIRESTORE_COLECAO", "educa-med")

_banco = None          # cliente do Firestore (criado só na primeira vez)
_firestore_ok = None   # None = ainda não testado


def _iniciar_firestore():
    """
    Liga o Firebase se houver credencial. Aceita:
      FIREBASE_CREDENTIALS_JSON = conteúdo do JSON da conta de serviço (bom para deploy)
      FIREBASE_CREDENTIALS      = caminho do arquivo JSON da conta de serviço
    """
    global _banco, _firestore_ok
    if _firestore_ok is not None:
        return _firestore_ok

    conteudo = os.getenv("FIREBASE_CREDENTIALS_JSON", "").strip()
    caminho = os.getenv("FIREBASE_CREDENTIALS", "").strip()
    if not conteudo and not (caminho and Path(caminho).is_file()):
        _firestore_ok = False
        return False

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        certificado = credentials.Certificate(json.loads(conteudo) if conteudo else caminho)
        if not firebase_admin._apps:
            firebase_admin.initialize_app(certificado)
        _banco = firestore.client()
        _firestore_ok = True
        print(f"[dados] Firestore ligado (coleção '{COLECAO_FIRESTORE}').")
    except Exception as erro:
        print(f"[aviso] Não consegui ligar o Firestore ({erro}). Usando arquivos JSON locais.")
        _firestore_ok = False
    return _firestore_ok


def usando_firestore():
    return _iniciar_firestore()


def ler_json(caminho, valor_padrao):
    """Lê um conjunto de dados. Se não existir ou estiver quebrado, devolve o valor padrão."""
    if usando_firestore():
        try:
            documento = _banco.collection(COLECAO_FIRESTORE).document(caminho.stem).get()
        except Exception as erro:
            print(f"[erro Firestore] leitura de {caminho.stem}: {erro}")
            return valor_padrao
        if not documento.exists:
            return valor_padrao
        return (documento.to_dict() or {}).get("dados", valor_padrao)

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        # Primeira execução: o arquivo ainda não foi criado
        return valor_padrao
    except json.JSONDecodeError:
        print(f"[aviso] {caminho.name} estava corrompido — começando do zero.")
        return valor_padrao


def salvar_json(caminho, dados):
    """
    Grava os dados no Firestore ou no arquivo local.

    No modo local, escreve primeiro num arquivo temporário e só depois troca
    pelo original: se o servidor cair no meio, o JSON antigo continua inteiro.
    """
    if usando_firestore():
        from firebase_admin import firestore
        _banco.collection(COLECAO_FIRESTORE).document(caminho.stem).set(
            {"dados": dados, "atualizado_em": firestore.SERVER_TIMESTAMP}
        )
        return

    PASTA_DADOS.mkdir(exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)  # troca "de uma vez só"


def limpar_todos_os_dados():
    """Zera tarefas, respostas, perfil e histórico do chat (botão 'Recomeçar')."""
    salvar_json(ARQUIVO_TAREFAS, [])
    salvar_json(ARQUIVO_RESPOSTAS, [])
    salvar_json(ARQUIVO_PERFIL, {})
    salvar_json(ARQUIVO_HISTORICO, [])
