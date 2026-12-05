// =====================================================================
// DOM — utilitários para criar elementos sem montar HTML em string.
// Todo texto entra como nó de texto, então conteúdo vindo da IA ou do
// aluno nunca é interpretado como HTML (proteção contra XSS).
// =====================================================================

export const $ = (seletor, raiz = document) => raiz.querySelector(seletor);

/**
 * Cria um elemento.
 *   el("button", { class: "x", dataset: { acao: "editar" }, onclick: fn }, "Editar")
 * - atributos com valor null/undefined/false são ignorados; true vira atributo vazio
 * - "on..." vira addEventListener
 * - filhos podem ser texto, elementos, listas (achatadas) ou valores falsos (ignorados)
 */
export function el(tag, atributos = {}, ...filhos) {
  const elemento = document.createElement(tag);

  for (const [nome, valor] of Object.entries(atributos)) {
    if (valor == null || valor === false) continue;
    if (nome === "class") elemento.className = valor;
    else if (nome === "dataset") Object.assign(elemento.dataset, valor);
    else if (nome.startsWith("on")) elemento.addEventListener(nome.slice(2), valor);
    else elemento.setAttribute(nome, valor === true ? "" : String(valor));
  }

  elemento.append(...filhos.flat(Infinity).filter((f) => f != null && f !== false && f !== ""));
  return elemento;
}

/**
 * Converte o texto da IA em parágrafos, listas e **negrito** — o mínimo de
 * Markdown que os modelos costumam devolver. Sem innerHTML.
 */
export function formatarTexto(texto) {
  const fragmento = document.createDocumentFragment();
  let paragrafo = null;
  let lista = null;

  for (const bruta of String(texto ?? "").split("\n")) {
    const linha = bruta.trim();
    if (!linha) {
      paragrafo = lista = null; // linha em branco fecha o bloco atual
      continue;
    }

    const item = linha.match(/^(?:[-*•]|(\d+)[.)])\s+(.+)$/);
    if (item) {
      const tipo = item[1] ? "ol" : "ul";
      if (!lista || lista.localName !== tipo) {
        lista = el(tipo, { start: item[1] && item[1] !== "1" ? item[1] : null });
        fragmento.append(lista);
      }
      lista.append(el("li", {}, comNegrito(item[2])));
      paragrafo = null;
    } else {
      if (paragrafo) paragrafo.append(el("br"));
      else fragmento.append((paragrafo = el("p")));
      paragrafo.append(...comNegrito(linha));
      lista = null;
    }
  }
  return fragmento;
}

// "a **b** c" -> ["a ", <strong>b</strong>, " c"]
function comNegrito(linha) {
  return linha
    .split(/\*\*(.+?)\*\*/g)
    .map((parte, i) => (i % 2 === 1 ? el("strong", {}, parte) : parte))
    .filter(Boolean);
}

// A IA às vezes numera itens que o frontend já numera ("1. ...", "A) ...")
export const semNumeracao = (texto) => String(texto).replace(/^\s*\d+[.)]\s+/, "");
export const semLetra = (texto) => String(texto).replace(/^\s*[A-Ha-h][.)]\s+/, "");
