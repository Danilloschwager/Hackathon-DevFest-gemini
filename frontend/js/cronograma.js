// =====================================================================
// CRONOGRAMA — CRUD das tarefas (o artefato do projeto)
// =====================================================================
import { api } from "./api.js";
import { $, el } from "./dom.js";
import { comAvisoDeErro } from "./mensagens.js";

const lista = $("#lista-tarefas");
const formNova = $("#form-tarefa");
const areaAtual = $("#area-atual");
const progresso = {
  bloco: $("#bloco-progresso"),
  texto: $("#texto-progresso"),
  tempo: $("#tempo-total"),
  barra: $("#barra-progresso"),
  preenchida: $("#barra-preenchida"),
};

let estado = { area: "", tarefas: [], resumo: null }; // último retorno de GET /tarefas
let tarefaEmEdicao = null; // id da tarefa aberta para edição
let aoEstudar = () => {};

export function iniciarCronograma(opcoes = {}) {
  if (opcoes.aoEstudar) aoEstudar = opcoes.aoEstudar;

  // Delegação de eventos: um ouvinte por tipo de evento para a lista inteira
  lista.addEventListener("click", tratarClique);
  lista.addEventListener("change", tratarConclusao);
  lista.addEventListener("submit", salvarEdicao);
  lista.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && tarefaEmEdicao !== null) fecharEdicao();
  });
  formNova.addEventListener("submit", criarTarefa);
}

export async function carregarTarefas() {
  desenhar(await api.listarTarefas());
}

// ---------- Ações ----------
function tratarClique(evento) {
  const botao = evento.target.closest("button[data-acao]");
  if (!botao) return;
  const id = Number(botao.closest("[data-id]").dataset.id);

  switch (botao.dataset.acao) {
    case "editar":
      tarefaEmEdicao = id;
      desenhar(estado);
      lista.querySelector(`[data-id="${id}"] input`)?.focus();
      break;
    case "cancelar":
      fecharEdicao();
      break;
    case "remover":
      executar(() => api.removerTarefa(id));
      break;
    case "estudar":
      aoEstudar(id, buscarTarefa(id).atividade);
      break;
  }
}

function tratarConclusao(evento) {
  if (evento.target.dataset.acao !== "concluir") return;
  const id = Number(evento.target.closest("[data-id]").dataset.id);
  executar(() => api.editarTarefa(id, { concluida: evento.target.checked }));
}

async function salvarEdicao(evento) {
  evento.preventDefault();
  const id = Number(evento.target.dataset.id);
  const ok = await executar(() => api.editarTarefa(id, lerFormulario(evento.target)));
  if (ok) fecharEdicao();
}

async function criarTarefa(evento) {
  evento.preventDefault();
  const ok = await executar(() => api.criarTarefa(lerFormulario(formNova)));
  if (ok) {
    // Mantém o dia preenchido para facilitar adicionar várias tarefas seguidas
    formNova.elements.atividade.value = "";
    formNova.elements.duracao.value = "";
    formNova.elements.atividade.focus();
  }
}

/** Chama a API, recarrega a lista e devolve true se deu certo. */
async function executar(chamada) {
  const ok = await comAvisoDeErro(async () => {
    await chamada();
    return true;
  });
  if (ok) await comAvisoDeErro(carregarTarefas);
  else await carregarTarefas().catch(() => {}); // desfaz o que a tela já mostrou (ex.: checkbox marcado)
  return Boolean(ok);
}

function fecharEdicao() {
  const id = tarefaEmEdicao;
  tarefaEmEdicao = null;
  desenhar(estado);
  lista.querySelector(`[data-id="${id}"] [data-acao="editar"]`)?.focus();
}

const buscarTarefa = (id) => estado.tarefas.find((t) => t.id === id);

function lerFormulario(form) {
  const dados = Object.fromEntries(new FormData(form));
  for (const campo in dados) dados[campo] = dados[campo].trim();
  return dados;
}

// ---------- Desenho ----------
function desenhar(novoEstado) {
  estado = novoEstado;
  const { area, tarefas, resumo } = estado;

  areaAtual.textContent = area || "";
  desenharProgresso(resumo, tarefas.length);

  if (tarefas.length === 0) {
    lista.replaceChildren(
      el("p", { class: "vazio" }, "Converse com a Educa-Med ou adicione tarefas abaixo — seu cronograma aparece aqui.")
    );
    return;
  }

  // resumo.por_dia é a MATRIZ do backend: [dia, total, concluidas, tempo]
  lista.replaceChildren(
    ...resumo.por_dia.map(([dia, , , tempo]) =>
      el("section", { class: "grupo-dia" },
        el("h3", { class: "grupo-dia-titulo" }, dia, el("small", {}, tempo)),
        tarefas.filter((t) => t.dia === dia).map((t) => (t.id === tarefaEmEdicao ? itemEmEdicao(t) : item(t)))
      )
    )
  );
}

function desenharProgresso(resumo, quantidade) {
  progresso.bloco.hidden = quantidade === 0;
  if (!resumo) return;
  progresso.texto.textContent = `${resumo.total_concluidas} de ${resumo.total_tarefas} tarefas · ${resumo.progresso}%`;
  progresso.tempo.textContent = `${resumo.tempo_total} no total`;
  progresso.preenchida.style.width = `${resumo.progresso}%`;
  progresso.barra.setAttribute("aria-valuenow", resumo.progresso);
}

function item(t) {
  return el("div", { class: t.concluida ? "tarefa feita" : "tarefa", dataset: { id: t.id } },
    el("input", { type: "checkbox", dataset: { acao: "concluir" }, checked: t.concluida, "aria-label": `Concluída: ${t.atividade}` }),
    el("div", { class: "tarefa-texto" },
      el("span", { class: "tarefa-nome" }, t.atividade),
      t.origem === "ia" && el("span", { class: "origem-ia", title: "Sugerida pela IA" }, "IA"),
      el("small", {},
        t.duracao, " · ",
        el("button", { type: "button", class: "link-estudar", dataset: { acao: "estudar" }, "aria-label": `Estudar com IA: ${t.atividade}` }, "Estudar com IA →"))
    ),
    el("div", { class: "tarefa-acoes" },
      el("button", { type: "button", dataset: { acao: "editar" }, "aria-label": `Editar: ${t.atividade}` }, "Editar"),
      el("button", { type: "button", dataset: { acao: "remover" }, "aria-label": `Remover: ${t.atividade}` }, "✕")
    )
  );
}

function itemEmEdicao(t) {
  return el("form", { class: "tarefa tarefa-edicao", dataset: { id: t.id }, "aria-label": `Editando: ${t.atividade}` },
    el("input", { name: "atividade", value: t.atividade, "aria-label": "Atividade", maxlength: 200, required: true }),
    el("div", { class: "linha-form" },
      el("input", { name: "dia", value: t.dia, list: "dias-semana", "aria-label": "Dia", maxlength: 30, required: true }),
      el("input", { name: "duracao", value: t.duracao, "aria-label": "Duração", maxlength: 30, required: true })
    ),
    el("div", { class: "tarefa-acoes" },
      el("button", { type: "button", dataset: { acao: "cancelar" } }, "Cancelar"),
      el("button", { type: "submit", class: "salvar" }, "Salvar")
    )
  );
}
