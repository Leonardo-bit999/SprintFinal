# Edital Inteligente

Aplicação web que lê editais em PDF e entrega o que o candidato precisa:
resumo estruturado, prazos, documentos exigidos, checklist de tarefas e um
assistente que responde com a **página de origem** de cada informação.

Projeto individual da Sprint 08 (Projeto Integrador: Desenvolvimento de
Aplicação com IA), curso Ford Enter de IA Generativa.

> A IA é apoio. O edital oficial é sempre a fonte válida: confira as
> informações importantes antes de agir.

## O que a aplicação faz

1. **Cadastro e login** (JWT). Cada usuário só acessa os próprios documentos.
2. **Envio do PDF** (até 20 MB, com texto selecionável). O texto é extraído
   por página com PyMuPDF.
3. **Análise com Gemini** em segundo plano: resumo, objetivo, critérios,
   documentos exigidos, datas, etapas e pontos de atenção, cada item com a
   página de origem. O resultado é salvo e reaproveitado.
4. **Chat com RAG**: o texto é dividido em trechos (1500 caracteres, com
   sobreposição, sem cruzar páginas), transformado em embeddings e guardado
   no PostgreSQL com pgvector. A pergunta recupera os trechos mais próximos.
5. **Checklist**: documentos e prazos viram tarefas (sem duplicar) que o
   usuário marca como concluídas ou descarta.
6. **Dashboard** com documentos recentes e próximas tarefas.
7. **Exclusão**: o usuário apaga o documento e tudo que depende dele,
   inclusive o PDF armazenado.

## Decisões de projeto

| Decisão | Motivo |
|---|---|
| O modelo só escolhe **números de fonte**; página e trecho vêm do banco | As citações não podem ser inventadas |
| Instrução anti-injeção no prompt: o conteúdo do edital é dado, não ordem | Um PDF não pode mudar o comportamento do assistente |
| Análise salva em JSONB e reaproveitada | Não gasta cota do Gemini repetindo o mesmo edital |
| `/analyze` responde 202 e trabalha em segundo plano | A análise leva minutos; o frontend consulta `GET /documents/{id}` |
| Embeddings só são gerados se ainda não existirem | Repetir após uma falha não gasta cota à toa |
| Datas só viram `due_date` quando explícitas | Datas ambíguas ficam como texto, sem adivinhação |
| Se o contexto é insuficiente, o chat diz que não encontrou | Evita resposta inventada |

## Tecnologias

FastAPI, SQLAlchemy 2, Alembic, PostgreSQL (Neon) com pgvector, Gemini
(análise, chat e embeddings), PyMuPDF, JWT com argon2, Cloudflare R2
(opcional). Frontend: Angular (em desenvolvimento).

## Rodando localmente

Pré-requisitos: Python 3.12+, uma conta no Neon e uma chave do Google AI
Studio.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

Preencha o `.env` (veja os comentários no `.env.example`). No Neon, a
extensão `vector` é criada pela primeira migração.

```bash
alembic upgrade head            # cria as tabelas
uvicorn app.main:app --reload
```

Abra `http://127.0.0.1:8000/docs` para testar a API.

## Rotas principais

| Rota | Função |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | Conta e login (no login, o e-mail vai no campo `username`) |
| `POST /documents/upload` | Envia o PDF |
| `POST /documents/{id}/analyze` | Inicia a análise (202) |
| `GET /documents/{id}` | Status: `pending`, `processing`, `completed`, `error` |
| `GET /documents/{id}/analysis` | Análise salva |
| `DELETE /documents/{id}` | Exclui documento, dados e PDF |
| `POST /chat/conversations/...` | Conversas e mensagens com fontes |
| `POST /tasks/documents/{id}/generate` | Gera o checklist |
| `PATCH /tasks/{id}`, `DELETE /tasks/{id}` | Conclui ou descarta tarefa |
| `GET /dashboard/summary` | Resumo do usuário |

## Testes

```bash
cd backend
pytest
```

Os testes não usam banco, internet nem a chave do Gemini. Cobrem segurança,
leitura de PDF, divisão em trechos, datas, checklist, validação das fontes do
chat, CORS e proteção das rotas. O fluxo completo com banco, pgvector e Gemini
é verificado manualmente pelo `/docs`.

## Publicação

**Backend (Render)**: raiz `backend`; build `pip install -r requirements.txt`;
início `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
Variáveis: as do `.env.example`, com `CORS_ORIGINS` apontando para a URL do
frontend. O plano gratuito dorme por inatividade, e o disco local é
apagado: use `STORAGE_BACKEND=r2` para manter os PDFs.

**Frontend (Vercel)**: a URL da API vem da configuração de ambiente.

## Privacidade e limites

- Só PDFs com texto selecionável (sem OCR).
- Não é aconselhamento jurídico.
- Use editais públicos nos testes; não envie documentos com dados pessoais.
- O usuário pode excluir seus documentos a qualquer momento.
- O plano gratuito do Gemini limita o uso; a análise é salva para economizar.
