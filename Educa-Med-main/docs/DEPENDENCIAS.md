# Dependências da IA e do banco

## 1. Chave do Gemini (Google AI Studio)

- Gere a chave em https://aistudio.google.com/apikey
- No `.env`: `GEMINI_API_KEY=sua_chave`
- Sem a chave, o sistema roda em **modo demonstração**: executa as mesmas ferramentas com um roteiro fixo.

## 2. Modelo

- Padrão `gemini-3.5-flash` (constante `MODELO_IA` em `services/ia_service.py`, ou variável `GEMINI_MODEL`).
- O raciocínio fica em `thinking_level="low"` para o chat responder rápido.

## 3. Firebase (Cloud Firestore)

- Console do Firebase → **Firestore Database → Criar banco**.
- **Configurações do projeto → Contas de serviço → Gerar nova chave privada** → salve como `firebase-chave.json`.
- No `.env`: `FIREBASE_CREDENTIALS=./firebase-chave.json` (em deploy, use `FIREBASE_CREDENTIALS_JSON` com o conteúdo).
- Os dados ficam na coleção `educa-med`, um documento por conjunto: `tarefas`, `perfil`, `respostas_ia`, `historico_chat`.
- Sem credencial, tudo é gravado em `dados/*.json`.

## 4. Bibliotecas Python

| Biblioteca | Para quê |
|---|---|
| `google-genai` | SDK do Gemini, com chamada automática de funções |
| `firebase-admin` | Acesso ao Firestore pelo backend |
| `fastapi`, `uvicorn`, `pydantic` | API e validação |
| `python-dotenv` | Lê o `.env` |

## 5. Erros comuns

| Erro | Causa provável |
|---|---|
| HTTP 503 "Não consegui falar com o Gemini" | Chave inválida, sem internet ou cota do AI Studio estourada (veja o log do terminal) |
| Selo mostra "JSON local" | `FIREBASE_CREDENTIALS` não aponta para um arquivo que existe, ou o JSON é inválido |
| `404 ... model not found` | Troque `GEMINI_MODEL` por um modelo listado na sua chave |
| `PERMISSION_DENIED` no Firestore | O banco não foi criado no console ou a conta de serviço é de outro projeto |
