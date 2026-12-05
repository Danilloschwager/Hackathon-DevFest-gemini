<div align="center">

# Educa-Med

### Agente de estudos com IA para estudantes de Medicina

**Planeje melhor. Estude com propósito. Acompanhe sua evolução.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Groq](https://img.shields.io/badge/IA-Groq%20API-F55036)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JS-E34F26)
![Storage](https://img.shields.io/badge/Persist%C3%AAncia-JSON-6C5CE7)
![Status](https://img.shields.io/badge/status-prot%C3%B3tipo%20funcional-blue)

[Repositório](https://github.com/Danilloschwager/Hackathon-DevFest-gemini) · [Documentação da API](#api-e-endpoints) · [Instalação](#como-executar-localmente)

</div>

<p align="center">
 <img src="./assets/educa-med-banner.gif" alt="Banner animado do Educa-Med" width="100%" />
</p>

<p align="center"><sub>Banner animado ilustrativo da proposta do Educa-Med — não é uma gravação da interface real.</sub></p>

---

## Sumário

- [O problema](#o-problema)
- [A solução](#a-solução)
- [Persona e comportamento do agente](#persona-e-comportamento-do-agente)
- [O que o sistema faz](#o-que-o-sistema-faz)
- [Como o agente toma decisões](#como-o-agente-toma-decisões)
- [Ações reais e persistência](#ações-reais-e-persistência)
- [Alinhamento ao desafio do hackathon](#alinhamento-ao-desafio-do-hackathon)
- [Arquitetura](#arquitetura)
- [Tecnologias](#tecnologias)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Como executar localmente](#como-executar-localmente)
- [Exemplos de uso](#exemplos-de-uso)
- [API e endpoints](#api-e-endpoints)
- [Segurança e responsabilidade](#segurança-e-responsabilidade)
- [Limitações e próximos passos](#limitações-e-próximos-passos)
- [Documentação complementar](#documentação-complementar)

---

## O problema

Estudantes de Medicina precisam lidar com uma grande quantidade de assuntos, avaliações e atividades práticas. Sem planejamento, é fácil acumular conteúdos, estudar sem prioridades e perder a visão do próprio progresso.

Além disso, ferramentas de IA podem entregar respostas convincentes, mas nem sempre estimulam o estudante a verificar as informações ou reconhecer os limites do conteúdo gerado.

**O desafio:** transformar a IA em uma ferramenta de apoio ao processo de aprendizagem — e não em apenas mais uma janela de conversa.

## A solução

O **Educa-Med** é um assistente educacional que ajuda estudantes de Medicina a organizar a rotina de estudos, criar cronogramas, revisar conteúdos e acompanhar tarefas.

A aplicação combina uma interface web, uma API em Python e um serviço de IA. A partir das informações fornecidas pelo estudante, o sistema identifica a área de interesse, a disponibilidade de tempo e o método de aprendizagem preferido. Com contexto suficiente, pode propor um cronograma; quando solicitado, também gera material de estudo com resumo, pontos-chave e questões de múltipla escolha.

O projeto também incentiva o pensamento crítico: as respostas incluem uma indicação de onde conferir o conteúdo, e o estudante pode marcar se verificou a informação ou encontrou um possível erro.

### Proposta de valor

- **Personalização:** considera área de estudo, rotina e método preferido.
- **Organização:** transforma objetivos em tarefas distribuídas ao longo da semana.
- **Aprendizagem ativa:** oferece resumos, pontos-chave e questões para revisão.
- **Senso crítico:** estimula a conferência das informações geradas pela IA.
- **Ação além do chat:** atualiza perfil, cronograma e histórico por meio das rotinas do backend.

---

## Persona e comportamento do agente

O agente assume a persona **Educa-Med**, um orientador de estudos acolhedor, objetivo e responsável, especializado em apoiar a organização acadêmica de estudantes de Medicina.

### Instruções centrais da persona

1. Entender qual área ou assunto o estudante deseja estudar.
2. Identificar quanto tempo o estudante tem disponível.
3. Reconhecer o método de estudo preferido, como resumos, questões ou revisão.
4. Fazer perguntas adicionais quando ainda não houver contexto suficiente.
5. Propor um cronograma simples e realista quando houver informações suficientes.
6. Gerar material didático quando o estudante solicitar explicações ou exercícios.
7. Incentivar a conferência do conteúdo em livros, diretrizes e materiais acadêmicos confiáveis.
8. Não oferecer diagnóstico, prescrição ou conduta para casos clínicos reais.

A persona e essas regras estão definidas no prompt de sistema em `Educa-Med-main/services/ia_service.py`.

---

## O que o sistema faz

| Funcionalidade | Descrição |
|---|---|
| Chat educacional | Recebe pedidos em linguagem natural e responde considerando o perfil e o cronograma existente |
| Cronograma personalizado | Sugere tarefas organizadas por dia, atividade e duração |
| Material de estudo | Gera resumos, pontos-chave e de 3 a 5 questões de múltipla escolha |
| Gestão de tarefas | Permite criar, listar, editar, concluir e remover atividades |
| Perfil do estudante | Mantém área de estudo, rotina e método de aprendizagem identificados |
| Checagem de respostas | Permite marcar respostas como pendentes, conferidas ou com erro |
| Senso crítico | Calcula a proporção de respostas que o estudante marcou como conferidas |
| Limites educacionais | Bloqueia solicitações reconhecidas como casos clínicos reais antes da chamada à IA |
| Modo de demonstração | Sem chave da Groq configurada, apresenta dados de exemplo para demonstrar o fluxo |

---

## Como o agente toma decisões

O comportamento não depende apenas de responder à última mensagem. O backend reúne a mensagem atual com o perfil e as tarefas já salvas para fornecer contexto ao modelo.

```mermaid
flowchart TD
 A[Estudante envia uma mensagem] --> B[API valida o conteúdo]
 B --> C{É uma solicitação clínica real?}
 C -- Sim --> D[Aplica o limite de uso educacional]
 D --> E[Retorna orientação de segurança]
 C -- Não --> F[Carrega perfil e cronograma]
 F --> G[Serviço de IA analisa o contexto]
 G --> H{Há contexto suficiente para agir?}
 H -- Não --> I[Solicita mais informações ou orienta o estudante]
 H -- Sim --> J{Qual é a intenção?}
 J -- Organizar --> K[Propõe ou atualiza o cronograma]
 J -- Aprender --> L[Gera resumo e questões]
 J -- Dúvida geral --> M[Produz orientação educacional]
 K --> N[Backend atualiza os arquivos de dados]
 L --> O[Backend registra o material no histórico]
 M --> O
 N --> P[Retorna o resultado à interface]
 O --> P
```

### Exemplo de decisão

**Mensagem:** “Tenho 1h30 por dia, quero estudar Anatomia e prefiro resumos e questões.”

O sistema pode identificar:

- Área de estudo: Anatomia.
- Disponibilidade: 1h30 por dia.
- Preferência: resumos e questões.
- Próxima ação: propor um cronograma compatível com essas informações.

Se o estudante pedir para estudar um tema específico, o fluxo pode gerar um resumo, destacar pontos importantes e criar questões para revisão.

---

## Ações reais e persistência

O Educa-Med possui ações executadas pelo backend. Os dados são persistidos em arquivos JSON por meio dos módulos de serviço — portanto, o sistema não se limita a exibir uma resposta textual.

| Ação | Onde é executada | Onde fica registrado |
|---|---|---|
| Atualizar o perfil do estudante | `services/perfil.py` | `dados/perfil.json` |
| Criar ou substituir tarefas sugeridas pela IA | `services/cronograma.py` | `dados/tarefas.json` |
| Criar, editar, concluir e remover tarefas | Rotas de tarefas em `main.py` e serviço de cronograma | `dados/tarefas.json` |
| Registrar respostas e materiais gerados | `services/respostas.py` | `dados/respostas_ia.json` |
| Atualizar o estado de checagem | `services/respostas.py` | `dados/respostas_ia.json` |

**Importante:** na versão atualmente publicada, essas ações são acionadas pela lógica do backend após a resposta estruturada do modelo. O projeto ainda não implementa chamadas de ferramentas via Gemini Function Calling. Essa distinção é detalhada na seção de alinhamento ao desafio.

---

## Alinhamento ao desafio do hackathon

O enunciado pede um agente construído com Gemini, com persona, capacidade de decisão e pelo menos uma ação real executada por Function Calling. A tabela abaixo descreve o estado do código que está neste repositório — sem atribuir ao projeto recursos que ainda não foram implementados.

| Critério do enunciado | Situação no código atual | Evidência |
|---|---|---|
| Persona definida por instruções do sistema | Implementado | `PROMPT_SISTEMA` em `services/ia_service.py` |
| Tomada de decisão com base no contexto | Implementado | Perfil, tarefas existentes e intenção da mensagem são considerados no fluxo de `/chat` |
| Ação real além de responder | Implementado | Perfil, cronograma e histórico são gravados pelo backend em arquivos JSON |
| Uso do Gemini | Pendente | A integração atual usa Groq com o modelo `openai/gpt-oss-20b` |
| Function Calling / chamada de ferramentas pelo modelo | Pendente | O modelo retorna JSON estruturado; as ações são chamadas pela lógica Python, não por uma ferramenta selecionada pelo Gemini |

### O que falta para cumprir literalmente o enunciado

Para alinhar a implementação ao requisito específico de Gemini + Function Calling, os próximos passos técnicos são:

1. Substituir a integração atual da Groq por uma integração com a API Gemini.
2. Declarar ferramentas com schemas claros, por exemplo `salvar_perfil`, `criar_tarefa`, `listar_tarefas` e `atualizar_tarefa`.
3. Processar a resposta de chamada de ferramenta do Gemini no backend.
4. Executar a função Python correspondente, validar os argumentos e persistir o resultado.
5. Enviar o resultado da ferramenta de volta ao modelo para que ele conclua a resposta ao estudante.
6. Testar um fluxo completo em que a IA decide chamar uma ferramenta e a tarefa realmente aparece no cronograma.

**Não confunda:** retornar um JSON com instruções para o backend não é, por si só, Function Calling. Para o critério ser atendido, a chamada de ferramenta deve fazer parte do fluxo de interação do modelo Gemini.

---

## Arquitetura

A aplicação está organizada em três camadas principais:

1. **Frontend:** interface feita com HTML, CSS e JavaScript.
2. **API:** rotas HTTP com FastAPI e validação de dados com Pydantic.
3. **Serviços:** regras de negócio, integração com IA, segurança e persistência em JSON.

```mermaid
flowchart LR
 U[Estudante] --> FE[Frontend<br/>HTML · CSS · JS]
 FE --> API[FastAPI<br/>main.py]
 API --> SEC[Segurança<br/>seguranca.py]
 API --> IA[Serviço de IA<br/>ia_service.py]
 API --> DOM[Serviços de domínio]
 DOM --> PROF[perfil.py]
 DOM --> TASK[cronograma.py]
 DOM --> RESP[respostas.py]
 PROF --> STORE[(Arquivos JSON)]
 TASK --> STORE
 RESP --> STORE
 IA --> GROQ[Groq API<br/>openai/gpt-oss-20b]
```

### Fluxo de uma mensagem

1. O estudante envia uma mensagem pelo frontend.
2. O endpoint `POST /chat` valida o conteúdo recebido.
3. O filtro de segurança verifica se a solicitação envolve um caso clínico real.
4. Se a mensagem for educacional, o sistema carrega perfil e tarefas existentes.
5. O serviço de IA envia o contexto e o prompt de sistema à Groq.
6. A resposta estruturada é normalizada e validada.
7. O backend atualiza o perfil, substitui tarefas sugeridas quando necessário e registra a resposta.
8. A API retorna a resposta e os dados atualizados ao frontend.

---

## Tecnologias

| Tecnologia | Utilização |
|---|---|
| Python 3.10+ | Linguagem principal do backend |
| FastAPI | Construção da API e entrega da interface |
| Pydantic | Validação dos dados recebidos |
| Uvicorn | Servidor local ASGI |
| Groq SDK | Comunicação atual com o modelo de IA |
| `openai/gpt-oss-20b` | Modelo configurado no serviço de IA atual |
| HTML, CSS e JavaScript | Interface web, sem etapa de build |
| JSON | Persistência local de perfil, tarefas e respostas |
| python-dotenv | Carregamento de variáveis do arquivo `.env` |

---

## Estrutura do projeto

O código da aplicação está dentro da pasta `Educa-Med-main/` neste repositório.

```text
Hackathon-DevFest-gemini/
├── README.md
├── assets/
│ └── educa-med-banner.gif
└── Educa-Med-main/
 ├── main.py
 ├── requirements.txt
 ├──.env.example
 ├──.gitignore
 ├── README.md
 ├── dados/
 │ ├── perfil.json
 │ ├── respostas_ia.json
 │ └── tarefas.json
 ├── docs/
 │ ├── DEPENDENCIAS.md
 │ └── MAPA_DO_CODIGO.md
 ├── frontend/
 │ ├── app.js
 │ ├── estilo.css
 │ └── index.html
 └── services/
 ├── __init__.py
 ├── arquivos.py
 ├── cronograma.py
 ├── ia_service.py
 ├── perfil.py
 ├── respostas.py
 ├── seguranca.py
 └── texto.py
```

---

## Como executar localmente

### Pré-requisitos

- Python 3.10 ou superior.
- `pip`.
- Chave de API da Groq para usar respostas reais da IA. Sem a chave, a aplicação pode ser executada em modo de demonstração.

### 1. Clonar o repositório

```bash
git clone https://github.com/Danilloschwager/Hackathon-DevFest-gemini.git
cd Hackathon-DevFest-gemini/Educa-Med-main
```

### 2. Criar e ativar o ambiente virtual

**Linux / macOS:**

```bash
python3 -m venv.venv
source.venv/bin/activate
```

**Windows PowerShell:**

```powershell
py -m venv.venv
.venv\Scripts\Activate.ps1
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Configurar a chave da IA

Crie o arquivo `.env` a partir do modelo:

```bash
cp.env.example.env
```

Abra o `.env` e informe sua chave:

```env
GROQ_API_KEY=sua_chave_groq
```

A chave pode ser gerada no painel da [Groq](https://console.groq.com/). Não compartilhe esse valor e nunca o envie para o GitHub.

> Sem `GROQ_API_KEY`, o projeto utiliza a resposta de demonstração implementada em `services/ia_service.py`. Nesse modo, as respostas são exemplos e não vêm de uma chamada real ao modelo.

### 5. Iniciar a aplicação

```bash
uvicorn main:app --reload
```

Acesse no navegador:

- **Aplicação:** http://localhost:8000
- **Documentação interativa da API:** http://localhost:8000/docs

Para encerrar o servidor, pressione `Ctrl + C` no terminal.

---

## Exemplos de uso

### Criar um cronograma pelo chat

Envie uma mensagem como:

> Tenho dificuldade em Anatomia, consigo estudar 1h30 por dia e gosto de aprender com resumos e questões. Monte um cronograma para mim.

O sistema identifica as informações fornecidas e pode propor atividades distribuídas por dia.

### Solicitar material de estudo

> Me explique os conceitos básicos do sistema respiratório e crie questões para eu revisar.

Quando o pedido é educacional, o agente pode devolver um resumo, pontos-chave, questões de múltipla escolha e uma indicação de onde conferir o conteúdo.

### Criar uma tarefa pela API

Com a aplicação em execução, abra outro terminal e rode:

```bash
curl -X POST http://localhost:8000/tarefas \
 -H "Content-Type: application/json" \
 -d '{"dia":"Segunda","atividade":"Revisar anatomia do sistema respiratório","duracao":"1h30"}'
```

### Consultar as tarefas

```bash
curl http://localhost:8000/tarefas
```

### Marcar uma resposta como conferida

```bash
curl -X PUT http://localhost:8000/respostas/1 \
 -H "Content-Type: application/json" \
 -d '{"status":"conferida"}'
```

O identificador `1` é apenas um exemplo; use um ID existente no seu histórico.

---

## API e endpoints

A API é documentada automaticamente pelo FastAPI. Com o servidor ativo, consulte `http://localhost:8000/docs` para testar as rotas.

| Método | Endpoint | Descrição |
|---|---|---|
| `GET` | `/` | Entrega a interface web |
| `POST` | `/chat` | Processa a mensagem do estudante e aciona o fluxo de IA |
| `GET` | `/tarefas` | Lista tarefas e resumo do cronograma |
| `POST` | `/tarefas` | Cria uma tarefa |
| `GET` | `/tarefas/{id_tarefa}` | Busca uma tarefa pelo identificador |
| `PUT` | `/tarefas/{id_tarefa}` | Atualiza os dados ou o estado de uma tarefa |
| `DELETE` | `/tarefas/{id_tarefa}` | Remove uma tarefa |
| `POST` | `/tarefas/{id_tarefa}/estudar` | Gera material de estudo relacionado à tarefa |
| `GET` | `/respostas` | Lista respostas e apresenta o indicador de senso crítico |
| `PUT` | `/respostas/{id_resposta}` | Atualiza o estado de checagem de uma resposta |
| `DELETE` | `/sessao` | Limpa os dados da sessão e reinicia o espaço de dados |

### Estados de checagem

O endpoint `PUT /respostas/{id_resposta}` aceita os estados:

- `pendente`
- `conferida`
- `com_erro`

---

## Segurança e responsabilidade

O Educa-Med foi concebido para **uso educacional**. Ele não deve ser utilizado para diagnosticar doenças, recomendar tratamentos, orientar condutas clínicas ou prescrever medicamentos.

- Solicitações identificadas como casos clínicos reais são bloqueadas antes da chamada ao modelo.
- O prompt de sistema reforça que a IA é apoio ao aprendizado, não substituta de professores ou materiais acadêmicos.
- As respostas indicam onde o estudante pode conferir o conteúdo.
- Conteúdo gerado por IA pode conter imprecisões; o estudante deve consultar livros-texto, professores e diretrizes reconhecidas.
- Chaves de API devem ficar em variáveis de ambiente e nunca em arquivos versionados.

Este projeto não substitui orientação médica ou formação profissional. Não utilize dados pessoais ou informações identificáveis de pacientes nos testes.

---

## Limitações e próximos passos

| Limitação atual | Evolução sugerida |
|---|---|
| Integração atual com Groq, não Gemini | Migrar o provedor para a API Gemini |
| Sem Function Calling do modelo | Declarar ferramentas e executar o ciclo de chamada/retorno de ferramentas |
| Dados em arquivos JSON | Migrar para PostgreSQL ou Firebase quando houver necessidade de múltiplos usuários |
| Sem autenticação | Criar login e separar os dados por estudante |
| Espaço de dados compartilhado no protótipo | Isolar tarefas e histórico por usuário |
| Filtro de segurança baseado em regras | Evoluir para classificação de intenção e testes contra falsos positivos e negativos |
| Conteúdo gerado pode conter erros | Adicionar referências verificáveis e revisão por docentes |
| Sem suíte automatizada completa | Criar testes unitários, testes de API e integração contínua |

### Próxima evolução sugerida: Gemini + Function Calling

Uma implementação compatível com o requisito do hackathon pode disponibilizar ao Gemini ferramentas como:

| Ferramenta proposta | Finalidade |
|---|---|
| `consultar_perfil` | Recuperar área de estudo, disponibilidade e método preferido |
| `listar_tarefas` | Consultar compromissos já cadastrados |
| `salvar_cronograma` | Persistir um plano de estudos aprovado pelo fluxo do agente |
| `registrar_tarefa` | Criar uma tarefa real no armazenamento |
| `atualizar_tarefa` | Marcar uma atividade como concluída ou alterar seus dados |

O fluxo esperado é: o Gemini identifica a necessidade, escolhe uma ferramenta, envia argumentos estruturados, o backend valida e executa a função, e o resultado retorna ao modelo para compor a resposta final.

---

## Documentação complementar

- [Mapa do código e roteiro de apresentação](./Educa-Med-main/docs/MAPA_DO_CODIGO.md)
- [Dependências e configuração da IA atual](./Educa-Med-main/docs/DEPENDENCIAS.md)
- [Código do backend](./Educa-Med-main/main.py)
- [Serviço de IA e instruções da persona](./Educa-Med-main/services/ia_service.py)

---

## Autor

Desenvolvido por **Danillo Schwager**.

[![GitHub](https://img.shields.io/badge/GitHub-Danilloschwager-181717?logo=github)](https://github.com/Danilloschwager)

---

<div align="center">

**Educa-Med — tecnologia como apoio à aprendizagem, com organização e pensamento crítico.**

</div>
