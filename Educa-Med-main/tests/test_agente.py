"""
Testes do agente sem gastar cota: o modelo é simulado, mas o laço de
function calling é o do SDK do Gemini de verdade (as ferramentas rodam).

    pip install pytest httpx
    pytest -q
"""

import importlib

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from google.genai.models import Models


@pytest.fixture
def app_local(tmp_path, monkeypatch):
    """Sobe a API gravando em uma pasta temporária (sem Firebase)."""
    monkeypatch.delenv("FIREBASE_CREDENTIALS", raising=False)
    monkeypatch.delenv("FIREBASE_CREDENTIALS_JSON", raising=False)
    from services import arquivos
    arquivos._firestore_ok = None
    monkeypatch.setattr(arquivos, "PASTA_DADOS", tmp_path)
    for nome in ["ARQUIVO_TAREFAS", "ARQUIVO_RESPOSTAS", "ARQUIVO_PERFIL", "ARQUIVO_HISTORICO"]:
        caminho = getattr(arquivos, nome)
        monkeypatch.setattr(arquivos, nome, tmp_path / caminho.name)
    import services.cronograma, services.perfil, services.respostas, services.ia_service, main
    for modulo in [services.cronograma, services.perfil, services.respostas, services.ia_service, main]:
        importlib.reload(modulo)
    return main


def resposta_com(*partes):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(partes)))]
    )


def chamada(nome, **args):
    return types.Part(function_call=types.FunctionCall(name=nome, args=args))


def test_modo_demo_executa_ferramentas(app_local, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    cliente = TestClient(app_local.app)

    st = cliente.get("/status").json()
    assert st["ia"] == "demonstracao" and st["banco"] == "json_local"

    dados = cliente.post("/chat", json={"message": "quero estudar anatomia"}).json()
    nomes = [a["ferramenta"] for a in dados["acoes"]]
    assert nomes.count("adicionar_tarefa") == 3 and "salvar_perfil" in nomes
    assert dados["cronograma_atualizado"] is True
    assert dados["onde_conferir"].startswith("livro-texto")
    assert len(cliente.get("/tarefas").json()["tarefas"]) == 3


def test_agente_gemini_chama_ferramentas(app_local, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "chave-falsa-de-teste")
    roteiro = [
        # 1ª volta: o modelo decide salvar o perfil e montar o plano (chamadas em paralelo)
        resposta_com(
            chamada("salvar_perfil", area="Farmacologia", rotina="2h por dia"),
            chamada("limpar_cronograma_da_ia"),
            chamada("adicionar_tarefa", dia="Segunda", atividade="Farmacocinética", duracao="2h"),
            chamada("adicionar_tarefa", dia="Terça", atividade="Farmacodinâmica", duracao="2h"),
        ),
        # 2ª volta: consulta para confirmar
        resposta_com(chamada("consultar_cronograma")),
        # 3ª volta: resposta final em texto
        resposta_com(types.Part(text="Salvei seu perfil e montei 2 sessões.\nOnde conferir: Goodman & Gilman")),
    ]
    vistos = []

    def falso_generate(self, *, model, contents, config):
        vistos.append(contents)
        return roteiro.pop(0)

    monkeypatch.setattr(Models, "_generate_content", falso_generate)
    cliente = TestClient(app_local.app)

    dados = cliente.post("/chat", json={"message": "Tenho dificuldade em farmaco, 2h por dia"}).json()

    assert [a["ferramenta"] for a in dados["acoes"]] == [
        "salvar_perfil", "limpar_cronograma_da_ia", "adicionar_tarefa", "adicionar_tarefa", "consultar_cronograma",
    ]
    assert dados["mensagem"] == "Salvei seu perfil e montei 2 sessões."
    assert dados["onde_conferir"] == "Goodman & Gilman"
    assert dados["area_atual"] == "Farmacologia"
    tarefas = cliente.get("/tarefas").json()["tarefas"]
    assert [t["atividade"] for t in tarefas] == ["Farmacocinética", "Farmacodinâmica"]
    assert all(t["origem"] == "ia" for t in tarefas)

    # O resultado das ferramentas voltou para o modelo antes da resposta final
    ultimo_envio = vistos[-1]
    respostas_ferramentas = [p.function_response.name for c in ultimo_envio for p in (c.parts or []) if p.function_response]
    assert "consultar_cronograma" in respostas_ferramentas

    # Memória: a próxima rodada leva o histórico
    roteiro.append(resposta_com(chamada("concluir_tarefa", id_tarefa=1)))
    roteiro.append(resposta_com(types.Part(text="Marquei como concluída!")))
    dados2 = cliente.post("/chat", json={"message": "terminei a de segunda"}).json()
    assert dados2["acoes"][0]["resultado"] == "concluída"
    assert cliente.get("/tarefas/1").json()["concluida"] is True
    primeiro_envio_rodada2 = vistos[-2]
    assert primeiro_envio_rodada2[0].parts[0].text == "Tenho dificuldade em farmaco, 2h por dia"


def test_bloqueio_clinico_nao_chama_ia(app_local, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "chave-falsa-de-teste")

    def proibido(*a, **k):
        raise AssertionError("não deveria chamar a IA")

    monkeypatch.setattr(Models, "_generate_content", proibido)
    dados = TestClient(app_local.app).post("/chat", json={"message": "meu paciente posso tomar dipirona?"}).json()
    assert dados["bloqueada"] is True


def test_firestore_grava_e_le(monkeypatch):
    from services import arquivos

    class Doc:
        def __init__(self, banco, nome):
            self.banco, self.nome = banco, nome

        def get(self):
            valor = self.banco.get(self.nome)
            return type("Snap", (), {"exists": valor is not None, "to_dict": lambda s: valor})()

        def set(self, valor):
            self.banco[self.nome] = valor

    class BancoFalso(dict):
        def collection(self, nome):
            return type("Col", (), {"document": lambda s, n: Doc(self, n)})()

    banco = BancoFalso()
    monkeypatch.setattr(arquivos, "_banco", banco)
    monkeypatch.setattr(arquivos, "_firestore_ok", True)
    arquivos.salvar_json(arquivos.ARQUIVO_TAREFAS, [{"id": 1}])
    assert arquivos.ler_json(arquivos.ARQUIVO_TAREFAS, []) == [{"id": 1}]
    assert arquivos.ler_json(arquivos.ARQUIVO_PERFIL, {}) == {}
    assert "tarefas" in banco and "atualizado_em" in banco["tarefas"]


def test_separar_onde_conferir():
    from services.ia_service import separar_onde_conferir
    assert separar_onde_conferir("Oi\n**Onde conferir:** Guyton") == ("Oi", "Guyton")
    assert separar_onde_conferir("Só texto") == ("Só texto", "")
