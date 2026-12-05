// =====================================================================
// MATERIAL DE ESTUDO — resumo + pontos-chave + questões com correção
// =====================================================================
import { criarRodapeChecagem } from "./checagem.js";
import { el, formatarTexto, semLetra, semNumeracao } from "./dom.js";

const LETRAS = "ABCDEFGH";

/** Card do material. `registro` = { id, status, resposta?, onde_conferir?, material } */
export function criarMaterial(registro) {
  const m = registro.material;
  const total = m.questoes.length;
  let acertos = 0;

  const placar = el("span", { class: "placar", "aria-live": "polite" }, `0 de ${total} acertos`);
  const aoResponder = (acertou) => {
    if (acertou) acertos++;
    placar.textContent = `${acertos} de ${total} acertos`;
  };

  // No chat, a IA também manda uma mensagem antes do material
  const temIntro = registro.resposta && registro.resposta !== m.resumo;

  return el("article", { class: "mensagem ia material" },
    temIntro && el("div", { class: "material-intro" }, formatarTexto(registro.resposta)),
    el("p", { class: "material-titulo" }, "Material de estudo · gerado por IA"),
    el("div", { class: "material-resumo" }, formatarTexto(m.resumo)),

    m.pontos_chave.length > 0 && [
      el("h4", {}, "Pontos-chave"),
      el("ul", {}, m.pontos_chave.map((ponto) => el("li", {}, semNumeracao(ponto)))),
    ],

    total > 0 && [
      el("h4", {}, "Questões", placar),
      m.questoes.map((questao, i) => criarQuestao(questao, i, aoResponder)),
    ],

    criarRodapeChecagem({ ...registro, onde_conferir: m.onde_conferir || registro.onde_conferir })
  );
}

function criarQuestao(questao, indice, aoResponder) {
  const numero = indice + 1;
  const explicacao = questao.explicacao
    ? el("p", { class: "explicacao", hidden: true }, questao.explicacao)
    : null;

  const alternativas = questao.alternativas.map((texto, j) =>
    el("button", { type: "button", class: "alternativa", onclick: () => responder(j) },
      el("span", { class: "letra" }, `${LETRAS[j]})`), " ", semLetra(texto))
  );

  function responder(escolhida) {
    const acertou = escolhida === questao.correta;
    alternativas.forEach((botao, j) => {
      botao.disabled = true;
      if (j === questao.correta) marcar(botao, "certa", "Correta");
    });
    if (!acertou) marcar(alternativas[escolhida], "errada", "Sua resposta");
    if (explicacao) explicacao.hidden = false;
    aoResponder(acertou);
  }

  return el("div", { class: "questao", role: "group", "aria-label": `Questão ${numero}` },
    el("p", { class: "pergunta" }, el("b", {}, `${numero}. `), questao.pergunta),
    alternativas,
    explicacao
  );
}

// Além da cor, um rótulo em texto deixa claro o resultado (acessibilidade)
function marcar(botao, classe, rotulo) {
  botao.classList.add(classe);
  botao.append(el("span", { class: "veredito" }, rotulo));
}
