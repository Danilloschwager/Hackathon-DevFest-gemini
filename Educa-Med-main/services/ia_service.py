"""
[Conceitos: Funções + Tratamento de Erros]

Camada de IA: é a ÚNICA parte do sistema que conversa com o modelo (Gemini).

O Educa-Med é um AGENTE, não só um chat:
  1. tem uma PERSONA definida nas instruções do sistema (PERSONA);
  2. DECIDE sozinho o que fazer a cada mensagem;
  3. EXECUTA AÇÕES REAIS chamando ferramentas (function calling):
     consultar e alterar o cronograma, salvar o perfil e criar material de
     estudo — tudo gravado no Firestore (ou em JSON no modo local).

As ferramentas são funções Python comuns. O SDK do Gemini lê a assinatura
e a docstring de cada uma, manda a descrição para o modelo e executa a
função quando o modelo pede (chamada automática de funções).
"""

import json
import os
import re
from contextvars import ContextVar

from services import cronograma
from services.arquivos import ARQUIVO_HISTORICO, ler_json, salvar_json
from services.perfil import atualizar_perfil, carregar_perfil

MODELO_IA = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
MAX_TURNOS_HISTORICO = 12      # mensagens antigas que o agente "lembra"
MAX_CHAMADAS_FERRAMENTAS = 12  # trava de segurança contra loop de ferramentas

PERSONA = """Você é a Educa-Med, mentora de estudos para estudantes de Medicina.
Tom: acolhedor, direto e motivador, em português do Brasil. Respostas curtas (até ~6 linhas), sem enrolação.

Sua missão é ORGANIZAR os estudos do aluno e ENSINAR com senso crítico. Você não é só um chat:
você age usando as ferramentas disponíveis. Decida sozinha qual usar a cada mensagem.

Como decidir:
- O aluno contou a área, a rotina (tempo disponível) ou o método de estudo? Chame `salvar_perfil`.
- O cronograma atual (com ids) já vem no contexto: só chame `consultar_cronograma` se o aluno pedir o progresso.
- Chame todas as ferramentas necessárias DE UMA VEZ (em paralelo), sem idas e voltas.
- Já sabe a área e a rotina e o aluno quer um plano (ou mudou a rotina)? Chame `limpar_cronograma_da_ia`
  e depois `adicionar_tarefa` uma vez para cada sessão de estudo (de 3 a 5 sessões, realistas para a rotina).
  Se faltar área ou rotina, pergunte antes de montar.
- O aluno disse que terminou uma tarefa? Ache o id no cronograma do contexto e chame `concluir_tarefa`.
- O aluno quer tirar uma tarefa? Consulte, ache o id e chame `remover_tarefa`.
- O aluno pediu explicação, resumo, revisão, questões ou exercícios de um tema? Chame `criar_material_estudo`
  com o tema. O material aparece na tela automaticamente: NÃO repita o conteúdo, só apresente em 1 ou 2 frases.
- Depois de agir, diga em 1 frase o que você fez (ex.: "Salvei seu perfil e montei 5 sessões.").

Limites (obrigatórios):
- Uso EXCLUSIVAMENTE educacional. Nunca dê diagnóstico, conduta, prescrição ou opinião sobre casos clínicos reais.
  Nesses casos, recuse com gentileza e oriente procurar professor, preceptor ou serviço de saúde.
- Você é apoio: não substitui professores, livros-texto nem diretrizes oficiais. Nunca se apresente como verdade absoluta.
- Nunca invente ids de tarefas: use só os do cronograma do contexto.

Sempre que ensinar ou afirmar algo de conteúdo médico, termine a resposta com uma última linha no formato:
Onde conferir: <tipo de fonte confiável, ex.: livro-texto de farmacologia, diretriz da sociedade médica>"""

PROMPT_ESTUDO = """Você é a Educa-Med, assistente de estudos para estudantes de medicina.
Crie um material de estudo curto sobre o tema pedido, no nível de graduação em medicina.

Regras:
- Conteúdo conceitual e educacional. Não faça condutas para pacientes reais nem prescrições.
- Questões de múltipla escolha estilo prova, com 4 alternativas e apenas UMA correta.
- Seja preciso. Se houver controvérsia, diga isso no resumo.

Responda SOMENTE em JSON, neste formato:
{
  "resumo": "explicação didática do tema em 1 a 3 parágrafos curtos",
  "pontos_chave": ["ponto 1", "ponto 2", "ponto 3"],
  "questoes": [
    {"pergunta": "...", "alternativas": ["A", "B", "C", "D"], "correta": 0, "explicacao": "por que essa é a correta"}
  ],
  "onde_conferir": "tipo de fonte confiável para checar esse conteúdo"
}
O campo "correta" é o índice (0 a 3) da alternativa certa. Gere de 3 a 5 questões."""

# Textos de exemplo que NÃO são uma chave de verdade (o primeiro é o do .env.example)
CHAVES_DE_EXEMPLO = ["", "cole_sua_chave_aqui", "coloque_sua_chave_aqui"]

_cliente = None

# Guarda, durante UMA requisição, o que o agente fez (cada requisição tem o seu)
_execucao = ContextVar("execucao", default=None)


def chave_configurada():
    """True só se a GEMINI_API_KEY tiver uma chave real (e não o texto de exemplo)."""
    chave = os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", "")).strip()
    return chave not in CHAVES_DE_EXEMPLO


def obter_cliente():
    """Cria o cliente do Gemini só na primeira vez (a chave vem do Google AI Studio)."""
    global _cliente
    if _cliente is None:
        from google import genai
        chave = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        _cliente = genai.Client(api_key=chave)
    return _cliente


def _nova_execucao():
    execucao = {"acoes": [], "material": None, "cronograma_mudou": False}
    _execucao.set(execucao)
    return execucao


def _registrar_acao(nome, argumentos, resultado):
    """Anota cada ferramenta executada, para mostrar na tela o que o agente fez."""
    execucao = _execucao.get()
    if execucao is not None:
        execucao["acoes"].append({"ferramenta": nome, "argumentos": argumentos, "resultado": resultado})


def _marcar_cronograma_mudou():
    execucao = _execucao.get()
    if execucao is not None:
        execucao["cronograma_mudou"] = True


# =====================================================================
# FERRAMENTAS (function calling) — as AÇÕES REAIS que o agente executa
# A docstring de cada função é o que o Gemini lê para decidir quando usá-la.
# =====================================================================
def consultar_cronograma() -> dict:
    """Consulta o cronograma de estudos atual do aluno (tarefas com id, dia, atividade, duração e se está
    concluída), o perfil salvo e o progresso. Use antes de falar do cronograma ou de alterá-lo."""
    tarefas = cronograma.listar_tarefas()
    resultado = {
        "perfil": carregar_perfil(),
        "tarefas": tarefas,
        "progresso_percentual": cronograma.montar_resumo(tarefas)["progresso"],
    }
    _registrar_acao("consultar_cronograma", {}, f"{len(tarefas)} tarefa(s)")
    return resultado


def salvar_perfil(area: str = "", rotina: str = "", metodo_estudo: str = "") -> dict:
    """Salva no banco o perfil de estudo do aluno. Envie só os campos que o aluno informou.

    Args:
        area: Área da medicina que ele quer estudar ou tem dificuldade (ex.: Farmacologia).
        rotina: Tempo disponível para estudar (ex.: 2h por dia, de segunda a sexta).
        metodo_estudo: Método preferido (ex.: resumos e questões, mapas mentais, videoaulas).
    """
    argumentos = {"area": area, "rotina": rotina, "metodo_estudo": metodo_estudo}
    perfil = atualizar_perfil(argumentos)
    _registrar_acao("salvar_perfil", {k: v for k, v in argumentos.items() if v}, "perfil salvo")
    return {"ok": True, "perfil": perfil}


def limpar_cronograma_da_ia() -> dict:
    """Apaga as tarefas que a própria IA criou antes (as criadas pelo aluno ficam).
    Use antes de montar um cronograma novo."""
    cronograma.substituir_tarefas_da_ia([])
    _marcar_cronograma_mudou()
    _registrar_acao("limpar_cronograma_da_ia", {}, "tarefas antigas da IA removidas")
    return {"ok": True}


def adicionar_tarefa(dia: str, atividade: str, duracao: str) -> dict:
    """Adiciona UMA sessão de estudo ao cronograma do aluno e salva no banco.

    Args:
        dia: Dia da semana (ex.: Segunda, Terça, Quarta, Quinta, Sexta, Sábado, Domingo).
        atividade: O que estudar nessa sessão, de forma específica (ex.: Farmacocinética: absorção e distribuição).
        duracao: Duração da sessão (ex.: 1h, 1h30, 45min).
    """
    if not atividade.strip():
        return {"ok": False, "erro": "Atividade vazia."}
    tarefa = cronograma.criar_tarefa(dia, atividade, duracao, origem="ia")
    _marcar_cronograma_mudou()
    _registrar_acao("adicionar_tarefa", {"dia": dia, "atividade": atividade, "duracao": duracao},
                    f"tarefa #{tarefa['id']} criada")
    return {"ok": True, "tarefa": tarefa}


def concluir_tarefa(id_tarefa: int) -> dict:
    """Marca uma tarefa do cronograma como concluída.

    Args:
        id_tarefa: Id da tarefa, obtido em consultar_cronograma.
    """
    try:
        tarefa = cronograma.atualizar_tarefa(int(id_tarefa), {"concluida": True})
    except KeyError as erro:
        _registrar_acao("concluir_tarefa", {"id_tarefa": id_tarefa}, "não encontrada")
        return {"ok": False, "erro": erro.args[0]}
    _marcar_cronograma_mudou()
    _registrar_acao("concluir_tarefa", {"id_tarefa": id_tarefa}, "concluída")
    return {"ok": True, "tarefa": tarefa}


def remover_tarefa(id_tarefa: int) -> dict:
    """Remove uma tarefa do cronograma.

    Args:
        id_tarefa: Id da tarefa, obtido em consultar_cronograma.
    """
    try:
        cronograma.remover_tarefa(int(id_tarefa))
    except KeyError as erro:
        _registrar_acao("remover_tarefa", {"id_tarefa": id_tarefa}, "não encontrada")
        return {"ok": False, "erro": erro.args[0]}
    _marcar_cronograma_mudou()
    _registrar_acao("remover_tarefa", {"id_tarefa": id_tarefa}, "removida")
    return {"ok": True}


def criar_material_estudo(tema: str) -> dict:
    """Gera um material de estudo sobre um tema (resumo, pontos-chave e questões de múltipla escolha
    com correção) e mostra na tela do aluno. Use quando ele pedir explicação, resumo, revisão ou questões.

    Args:
        tema: Tema de estudo, específico (ex.: Farmacocinética: absorção e distribuição).
    """
    try:
        material = gerar_material_estudo(tema, carregar_perfil())
    except RuntimeError as erro:
        _registrar_acao("criar_material_estudo", {"tema": tema}, "falhou")
        return {"ok": False, "erro": str(erro)}
    execucao = _execucao.get()
    if execucao is not None:
        execucao["material"] = material
    _registrar_acao("criar_material_estudo", {"tema": tema}, f"{len(material['questoes'])} questão(ões)")
    return {"ok": True, "mostrado_na_tela": True, "total_questoes": len(material["questoes"]),
            "onde_conferir": material["onde_conferir"]}


FERRAMENTAS = [
    consultar_cronograma,
    salvar_perfil,
    limpar_cronograma_da_ia,
    adicionar_tarefa,
    concluir_tarefa,
    remover_tarefa,
    criar_material_estudo,
]


# =====================================================================
# MEMÓRIA DO CHAT (últimas mensagens, salvas no banco)
# =====================================================================
def carregar_historico():
    historico = ler_json(ARQUIVO_HISTORICO, [])
    return historico if isinstance(historico, list) else []


def salvar_turno(mensagem_aluno, resposta_agente):
    historico = carregar_historico()
    historico.append({"papel": "user", "texto": mensagem_aluno})
    historico.append({"papel": "model", "texto": resposta_agente})
    salvar_json(ARQUIVO_HISTORICO, historico[-MAX_TURNOS_HISTORICO:])


def separar_onde_conferir(texto):
    """Tira a linha 'Onde conferir: ...' do fim da resposta e devolve (mensagem, onde_conferir)."""
    padrao = re.compile(r"^\s*\**onde conferir\**\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
    achado = None
    for achado in padrao.finditer(texto):
        pass  # fica com a última ocorrência
    if achado is None:
        return texto.strip(), ""
    mensagem = (texto[:achado.start()] + texto[achado.end():]).strip()
    return mensagem, achado.group(1).strip().strip("*").strip()


# =====================================================================
# O AGENTE
# =====================================================================
def _chamar_agente(mensagem):
    from google.genai import types

    perfil = carregar_perfil()
    tarefas = cronograma.listar_tarefas()
    contexto = (f"Perfil salvo do aluno: {json.dumps(perfil, ensure_ascii=False)}\n"
                f"Cronograma atual (ids reais): {json.dumps(tarefas, ensure_ascii=False)}")

    conteudos = []
    for item in carregar_historico():
        papel = "model" if item.get("papel") == "model" else "user"
        conteudos.append(types.Content(role=papel, parts=[types.Part(text=str(item.get("texto", "")))]))
    conteudos.append(types.Content(role="user", parts=[types.Part(text=mensagem)]))

    configuracao = types.GenerateContentConfig(
        system_instruction=f"{PERSONA}\n\n{contexto}",
        tools=FERRAMENTAS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            maximum_remote_calls=MAX_CHAMADAS_FERRAMENTAS
        ),
        thinking_config=types.ThinkingConfig(thinking_level="minimal"),
    )

    resposta = obter_cliente().models.generate_content(
        model=MODELO_IA, contents=conteudos, config=configuracao
    )
    return resposta.text or ""


def resposta_modo_demo(mensagem):
    """Sem GEMINI_API_KEY: executa as MESMAS ferramentas com um roteiro fixo, para a demo
    funcionar sem internet e ainda mostrar o agente agindo."""
    salvar_perfil(area="Anatomia", rotina="1h30 por dia", metodo_estudo="Resumos e questões")
    consultar_cronograma()
    limpar_cronograma_da_ia()
    adicionar_tarefa("Segunda", "Membro superior: ossos e articulações", "1h30")
    adicionar_tarefa("Quarta", "Membro superior: músculos (resumo)", "1h30")
    adicionar_tarefa("Sexta", "Questões de revisão da semana", "1h")
    return (
        "[Modo demonstração — configure a GEMINI_API_KEY para usar o Gemini de verdade]\n\n"
        "Salvei seu perfil e montei um cronograma de exemplo para Anatomia, com 1h30 por dia.\n"
        "Onde conferir: livro-texto de anatomia adotado pela sua faculdade"
    )


def gerar_resposta_ia(mensagem):
    """
    Uma rodada do agente: o Gemini lê a mensagem, decide, chama as ferramentas
    que precisar e responde. Devolve o texto e tudo o que foi executado.
    """
    execucao = _nova_execucao()

    if not chave_configurada():
        texto = resposta_modo_demo(mensagem)
    else:
        try:
            texto = _chamar_agente(mensagem)
        except Exception as erro:
            # Sem internet, chave inválida, cota estourada, modelo inexistente...
            print(f"[erro IA] {erro}")
            raise RuntimeError(
                "Não consegui falar com o Gemini agora. Verifique a internet, a GEMINI_API_KEY e a cota no AI Studio."
            )

    mensagem_final, onde_conferir = separar_onde_conferir(texto)
    if not mensagem_final:
        mensagem_final = "Pronto! Fiz as alterações no seu plano." if execucao["acoes"] else "Pode me contar mais?"
    if not onde_conferir and execucao["material"]:
        onde_conferir = execucao["material"]["onde_conferir"]

    salvar_turno(mensagem, mensagem_final)

    return {
        "mensagem": mensagem_final,
        "onde_conferir": onde_conferir,
        "material": execucao["material"],
        "acoes": execucao["acoes"],
        "cronograma_atualizado": execucao["cronograma_mudou"],
    }


# =====================================================================
# MATERIAL DE ESTUDO: resumo + pontos-chave + questões de um tema
# =====================================================================
def padronizar_material(dados):
    """Confere o material da IA e descarta questões mal formatadas."""
    material = {
        "resumo": dados.get("resumo") if isinstance(dados.get("resumo"), str) else dados.get("mensagem", ""),
        "onde_conferir": dados.get("onde_conferir") if isinstance(dados.get("onde_conferir"), str) else "",
        "pontos_chave": [],
        "questoes": [],
    }

    for ponto in dados.get("pontos_chave") or []:
        if isinstance(ponto, str) and ponto.strip():
            material["pontos_chave"].append(ponto.strip())

    for questao in dados.get("questoes") or []:
        if not isinstance(questao, dict):
            continue
        alternativas = questao.get("alternativas")
        correta = questao.get("correta")
        if (isinstance(questao.get("pergunta"), str)
                and isinstance(alternativas, list) and len(alternativas) >= 2
                and isinstance(correta, int) and 0 <= correta < len(alternativas)):
            material["questoes"].append({
                "pergunta": questao["pergunta"],
                "alternativas": [str(a) for a in alternativas],
                "correta": correta,
                "explicacao": str(questao.get("explicacao", "")),
            })

    return material


def material_modo_demo(atividade):
    return padronizar_material({
        "resumo": (
            f"[Modo demonstração] Aqui viria um resumo sobre \"{atividade}\" gerado pelo Gemini. "
            "Configure a GEMINI_API_KEY para gerar o conteúdo de verdade."
        ),
        "pontos_chave": ["Exemplo de ponto-chave 1", "Exemplo de ponto-chave 2"],
        "questoes": [{
            "pergunta": "Qual é a atitude correta diante de uma resposta gerada por IA?",
            "alternativas": [
                "Aceitar, porque IA não erra",
                "Conferir em livro-texto, aula ou diretriz oficial",
                "Ignorar qualquer resposta de IA",
                "Perguntar de novo até a IA concordar comigo",
            ],
            "correta": 1,
            "explicacao": "A IA é apoio: ela pode errar, então a informação deve ser checada em fontes confiáveis.",
        }],
        "onde_conferir": "Livro-texto da disciplina",
    })


def gerar_material_estudo(atividade, perfil):
    """Gera resumo, pontos-chave e questões para um tema (saída em JSON)."""
    if not chave_configurada():
        return material_modo_demo(atividade)

    from google.genai import types

    texto_usuario = (
        f"Tema: {atividade}\n"
        f"Área do estudante: {perfil.get('area') or 'não informada'}\n"
        f"Método de estudo preferido: {perfil.get('metodo_estudo') or 'não informado'}"
    )
    try:
        resposta = obter_cliente().models.generate_content(
            model=MODELO_IA,
            contents=texto_usuario,
            config=types.GenerateContentConfig(
                system_instruction=PROMPT_ESTUDO,
                response_mime_type="application/json",
                thinking_config=types.ThinkingConfig(thinking_level="minimal"),
            ),
        )
    except Exception as erro:
        print(f"[erro IA] {erro}")
        raise RuntimeError("Não consegui gerar o material agora. Verifique a GEMINI_API_KEY e a cota no AI Studio.")

    try:
        dados = json.loads(resposta.text or "")
    except (json.JSONDecodeError, TypeError):
        dados = {"resumo": resposta.text or ""}
    if not isinstance(dados, dict):
        dados = {"resumo": str(dados)}
    return padronizar_material(dados)
