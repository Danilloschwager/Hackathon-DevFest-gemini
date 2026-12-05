// =====================================================================
// API — único lugar do frontend que faz requisições HTTP ao backend.
// Se uma rota mudar no main.py, só este arquivo precisa mudar.
// =====================================================================

const ERRO_CONEXAO = "Não consegui me conectar ao servidor. Verifique se o backend está rodando.";

async function requisitar(metodo, url, corpo) {
  let resposta;
  try {
    resposta = await fetch(url, {
      method: metodo,
      headers: corpo ? { "Content-Type": "application/json" } : undefined,
      body: corpo ? JSON.stringify(corpo) : undefined,
    });
  } catch {
    throw new Error(ERRO_CONEXAO); // sem rede ou backend fora do ar
  }

  if (!resposta.ok) {
    const erro = await resposta.json().catch(() => ({}));
    throw new Error(textoDoErro(erro.detail));
  }
  return resposta.status === 204 ? null : resposta.json();
}

// Erros de validação do FastAPI (422) chegam como lista; os nossos chegam como texto
function textoDoErro(detail) {
  if (Array.isArray(detail)) return "Confira os campos: algum está vazio ou muito longo.";
  return detail || "Algo deu errado no servidor.";
}

export const api = {
  // Chat e material de estudo
  conversar: (texto) => requisitar("POST", "/chat", { message: texto }),
  estudarTarefa: (id) => requisitar("POST", `/tarefas/${id}/estudar`),

  // Checagem das respostas (letramento em IA)
  listarRespostas: () => requisitar("GET", "/respostas"),
  marcarResposta: (id, status) => requisitar("PUT", `/respostas/${id}`, { status }),

  // CRUD do cronograma
  listarTarefas: () => requisitar("GET", "/tarefas"),
  criarTarefa: (tarefa) => requisitar("POST", "/tarefas", tarefa),
  editarTarefa: (id, campos) => requisitar("PUT", `/tarefas/${id}`, campos),
  removerTarefa: (id) => requisitar("DELETE", `/tarefas/${id}`),

  // Sessão
  recomecar: () => requisitar("DELETE", "/sessao"),
};
