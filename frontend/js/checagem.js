// =====================================================================
// LETRAMENTO EM IA — checagem de cada resposta + painel "Seu senso crítico"
// =====================================================================
import { api } from "./api.js";
import { $, el } from "./dom.js";
import { mostrarErro } from "./mensagens.js";

const OPCOES = [
  { status: "conferida", rotulo: "✓ Conferi na fonte" },
  { status: "com_erro", rotulo: "⚠ Achei um erro" },
];

const painel = {
  taxa: $("#taxa-verificacao"),
  conferidas: $("#num-conferidas"),
  erros: $("#num-erros"),
  pendentes: $("#num-pendentes"),
};

/** Rodapé de uma resposta da IA: "Onde conferir" + botões de checagem. */
export function criarRodapeChecagem({ id, status = "pendente", onde_conferir }) {
  let statusAtual = status;

  const botoes = OPCOES.map(({ status: opcao, rotulo }) =>
    el("button", { type: "button", dataset: { status: opcao }, onclick: () => alternar(opcao) }, rotulo)
  );

  function pintar() {
    for (const botao of botoes) {
      const ativo = botao.dataset.status === statusAtual;
      botao.className = ativo ? `ativo-${statusAtual}` : "";
      botao.setAttribute("aria-pressed", String(ativo));
    }
  }

  // Clicar de novo no botão ativo volta para "pendente"
  async function alternar(opcao) {
    const novoStatus = statusAtual === opcao ? "pendente" : opcao;
    botoes.forEach((b) => (b.disabled = true));
    try {
      await api.marcarResposta(id, novoStatus);
      statusAtual = novoStatus;
      pintar();
      await atualizarSensoCritico();
    } catch (erro) {
      mostrarErro(erro.message);
    } finally {
      botoes.forEach((b) => (b.disabled = false));
    }
  }

  pintar();
  return el("div", { class: "rodape-resposta" },
    onde_conferir && el("p", { class: "onde-conferir" }, el("b", {}, "Onde conferir: "), onde_conferir),
    el("div", { class: "checagem", role: "group", "aria-label": "Checagem da resposta" },
      el("span", {}, "Você checou essa resposta?"), botoes)
  );
}

/** Atualiza o painel lateral e devolve o histórico de respostas. */
export async function atualizarSensoCritico() {
  const { respostas, senso_critico: s } = await api.listarRespostas();
  painel.taxa.textContent = `${s.taxa_verificacao}%`;
  painel.conferidas.textContent = s.conferidas;
  painel.erros.textContent = s.com_erro;
  painel.pendentes.textContent = s.pendentes;
  return respostas;
}
