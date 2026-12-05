// =====================================================================
// MENSAGENS — desenha os balões na janela do chat.
// Não conhece a API: só recebe dados e mostra.
// =====================================================================
import { $, el, formatarTexto } from "./dom.js";

const janela = $("#janela-mensagens");

export function rolarParaBaixo() {
  janela.scrollTop = janela.scrollHeight;
}

export function adicionar(elemento, { rolar = true } = {}) {
  janela.append(elemento);
  if (rolar) rolarParaBaixo();
  return elemento;
}

export const balaoAluno = (texto) => el("div", { class: "mensagem aluno" }, texto);

export const balaoIA = (texto, ...extras) =>
  el("div", { class: "mensagem ia" }, formatarTexto(texto), ...extras);

export function mostrarBloqueio(texto) {
  return adicionar(el("div", { class: "mensagem bloqueada" }, formatarTexto(texto)));
}

export function mostrarErro(texto) {
  return adicionar(el("div", { class: "mensagem erro", role: "alert" }, texto));
}

export function mostrarDigitando() {
  return adicionar(
    el("div", { class: "mensagem ia digitando", role: "status", "aria-label": "Educa-Med está digitando" },
      el("i"), el("i"), el("i"))
  );
}

/** Executa uma ação e, se ela falhar, mostra o erro no chat. Devolve o resultado ou null. */
export async function comAvisoDeErro(acao) {
  try {
    return await acao();
  } catch (erro) {
    mostrarErro(erro.message);
    return null;
  }
}
