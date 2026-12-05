// =====================================================================
// CHAT — envio de mensagens, sugestões e exibição das respostas da IA
// =====================================================================
import { api } from "./api.js";
import { atualizarSensoCritico, criarRodapeChecagem } from "./checagem.js";
import { $ } from "./dom.js";
import { criarMaterial } from "./material.js";
import * as mensagens from "./mensagens.js";

const BOAS_VINDAS =
  "Olá! Sou a Educa-Med, uma IA que ajuda a organizar seus estudos.\n\n" +
  "Me conte: qual área da medicina você quer estudar, quanto tempo tem por dia e como prefere estudar. " +
  "Com isso eu monto um cronograma — e você pode editar tudo ao lado.";

const form = $("#form-chat");
const campo = $("#campo-mensagem");
const botaoEnviar = $("#botao-enviar");
const sugestoes = $("#sugestoes");

let ocupado = false; // só uma resposta da IA por vez
let aoAtualizarCronograma = async () => {};

export function iniciarChat(opcoes = {}) {
  if (opcoes.aoAtualizarCronograma) aoAtualizarCronograma = opcoes.aoAtualizarCronograma;

  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
    enviarMensagem(campo.value);
  });

  // Enter envia; Shift+Enter quebra linha (e não envia no meio de uma composição de acento)
  campo.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
      evento.preventDefault();
      enviarMensagem(campo.value);
    }
  });
  campo.addEventListener("input", ajustarAlturaDoCampo);

  sugestoes.addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-texto]");
    if (botao) enviarMensagem(botao.dataset.texto);
  });

  mensagens.adicionar(mensagens.balaoIA(BOAS_VINDAS));
}

/** Redesenha o histórico salvo no backend (ao abrir a página). */
export function mostrarHistorico(historico) {
  for (const registro of historico) {
    mensagens.adicionar(mensagens.balaoAluno(registro.pergunta), { rolar: false });
    mostrarResposta(registro, { destacar: false });
  }
  sugestoes.hidden = historico.length > 0;
  mensagens.rolarParaBaixo();
}

export async function enviarMensagem(texto) {
  texto = texto.trim();
  if (!texto || ocupado) return;

  campo.value = "";
  ajustarAlturaDoCampo();

  const dados = await perguntarIA(texto, () => api.conversar(texto));
  campo.focus({ preventScroll: true });
  if (!dados) {
    if (!campo.value) campo.value = texto; // deu erro: devolve o texto para tentar de novo
    return;
  }

  if (dados.bloqueada) {
    mensagens.mostrarBloqueio(dados.mensagem);
    return;
  }

  mostrarResposta({
    id: dados.id_resposta,
    pergunta: texto,
    resposta: dados.mensagem || "Não entendi, pode reformular?",
    onde_conferir: dados.onde_conferir,
    status: "pendente",
    material: dados.material,
  });

  await mensagens.comAvisoDeErro(() =>
    Promise.all([atualizarSensoCritico(), dados.cronograma_atualizado && aoAtualizarCronograma()])
  );
}

/** "Estudar com IA" de uma tarefa do cronograma: o material aparece no chat. */
export async function estudarTarefa(id, atividade) {
  const dados = await perguntarIA(`Estudar: ${atividade}`, () => api.estudarTarefa(id));
  if (!dados) return;

  mostrarResposta({ id: dados.id_resposta, status: "pendente", material: dados });
  await mensagens.comAvisoDeErro(atualizarSensoCritico);
}

// ---------------------------------------------------------------------

/** Mostra a pergunta e o "digitando", espera a IA e devolve os dados (ou null se falhar). */
async function perguntarIA(textoDoAluno, buscarResposta) {
  if (ocupado) return null;
  definirOcupado(true);
  sugestoes.hidden = true;
  mensagens.adicionar(mensagens.balaoAluno(textoDoAluno));
  const digitando = mensagens.mostrarDigitando();

  try {
    return await mensagens.comAvisoDeErro(buscarResposta);
  } finally {
    digitando.remove();
    definirOcupado(false);
  }
}

function mostrarResposta(registro, { destacar = true } = {}) {
  if (registro.material) {
    const card = mensagens.adicionar(criarMaterial(registro), { rolar: false });
    if (destacar) card.scrollIntoView({ block: "start", behavior: "smooth" }); // mostra o material desde o início
    return;
  }
  mensagens.adicionar(mensagens.balaoIA(registro.resposta, criarRodapeChecagem(registro)), { rolar: destacar });
}

function definirOcupado(valor) {
  ocupado = valor;
  botaoEnviar.disabled = valor;
  document.body.toggleAttribute("data-ia-ocupada", valor);
  $("#janela-mensagens").setAttribute("aria-busy", String(valor));
}

// O campo cresce conforme o texto (o CSS limita a altura máxima)
function ajustarAlturaDoCampo() {
  campo.style.height = "auto";
  const bordas = campo.offsetHeight - campo.clientHeight;
  campo.style.height = `${campo.scrollHeight + bordas}px`;
}
