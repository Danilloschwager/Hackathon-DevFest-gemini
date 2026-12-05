// =====================================================================
// Educa-Med — ponto de entrada do frontend
// Liga os módulos entre si e carrega o que já estava salvo no backend.
//
//   api.js         requisições HTTP (único lugar que conhece as rotas)
//   dom.js         criação de elementos e formatação segura de texto
//   mensagens.js   balões da janela do chat
//   chat.js        envio de mensagens, sugestões e respostas da IA
//   material.js    resumo, pontos-chave e questões com correção
//   checagem.js    checagem das respostas + painel de senso crítico
//   cronograma.js  CRUD das tarefas
// =====================================================================
import { api } from "./api.js";
import { estudarTarefa, iniciarChat, mostrarHistorico } from "./chat.js";
import { atualizarSensoCritico } from "./checagem.js";
import { carregarTarefas, iniciarCronograma } from "./cronograma.js";
import { $ } from "./dom.js";
import { mostrarErro } from "./mensagens.js";

iniciarChat({ aoAtualizarCronograma: carregarTarefas });
iniciarCronograma({ aoEstudar: estudarTarefa });
configurarRecomecar();
carregarDadosSalvos();

async function carregarDadosSalvos() {
  const [historico, tarefas] = await Promise.allSettled([atualizarSensoCritico(), carregarTarefas()]);

  if (historico.status === "fulfilled") mostrarHistorico(historico.value);
  if (historico.status === "rejected" || tarefas.status === "rejected") {
    mostrarErro("Não consegui carregar seus dados. O backend está rodando?");
  }
}

// Apagar tudo pede um segundo clique em até 3 segundos
function configurarRecomecar() {
  const botao = $("#botao-recomecar");
  const textoOriginal = botao.textContent;
  let timer = null;

  const desarmar = () => {
    clearTimeout(timer);
    timer = null;
    botao.classList.remove("confirmar");
    botao.textContent = textoOriginal;
  };

  botao.addEventListener("click", async () => {
    if (!timer) {
      botao.classList.add("confirmar");
      botao.textContent = "Clique de novo para apagar tudo";
      timer = setTimeout(desarmar, 3000);
      return;
    }

    desarmar();
    try {
      await api.recomecar();
      location.reload();
    } catch (erro) {
      mostrarErro(erro.message);
    }
  });
}
