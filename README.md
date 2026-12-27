# Edital Inteligente

Aplicação web que lê um edital em PDF e o transforma em um plano de ação verificável: resumo, prazos, conteúdo da prova e perguntas, tudo com a página de origem.

- `frontend/`: Angular (ainda vazio)
- `backend/`: FastAPI + PostgreSQL + Gemini
- `docker-compose.yml`: PostgreSQL para desenvolvimento

## Rodar o backend (passo a passo)

1. **Banco de dados** (Docker Desktop aberto), na raiz do projeto:
   ```
   docker compose up -d
   docker compose ps          # o serviço "db" deve aparecer como healthy
   ```
2. **Ambiente Python**, dentro de `backend/`:
   ```
   python -m venv .venv
   .venv\Scripts\activate          # Windows (Linux/Mac: source .venv/bin/activate)
   pip install -r requirements.txt
   copy .env.example .env          # Linux/Mac: cp .env.example .env
   ```
3. **Edite o `.env`**: cole a `GEMINI_API_KEY` e troque a `SECRET_KEY` por uma chave própria (o comando está no arquivo).
4. **Suba a API**:
   ```
   uvicorn app.main:app --reload
   ```
   As tabelas são criadas sozinhas na primeira vez.
5. Abra http://127.0.0.1:8000/docs e teste nesta ordem:
   1. `POST /auth/register` (cadastro)
   2. botão **Authorize** (e-mail no campo `username` + senha)
   3. `POST /documents` (envie um edital em PDF)
   4. `POST /documents/{id}/extrair` (gera o resumo com o Gemini; a segunda chamada vem do banco, sem gastar cota)
   5. `GET /documents/{id}/extracao`

## Rotas

| Rota | O que faz |
|---|---|
| `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | Cadastro, login (JWT) e dados do usuário |
| `POST /documents` | Envia o PDF e guarda o texto de cada página |
| `GET /documents`, `GET /documents/{id}`, `DELETE /documents/{id}` | Lista, detalha e exclui (só os seus) |
| `GET /documents/{id}/paginas/{n}` | Texto de uma página (para mostrar o trecho citado) |
| `POST /documents/{id}/extrair` | Resumo estruturado com IA e citações verificadas (`?refazer=true` força nova análise) |
| `GET /documents/{id}/extracao` | Devolve a extração salva |
| `GET /health`, `GET /health/db` | Verificações de funcionamento |

## Testes

```
cd backend
pytest
```
Os testes usam SQLite em memória e uma IA simulada: não precisam de Docker, internet nem chave.

## Decisões de projeto

- **Sem banco vetorial:** o texto do edital, separado por página, vai inteiro ao Gemini (contexto longo). É mais simples; o custo é o limite de tamanho em editais muito grandes.
- **A IA sugere, o código confere:** cada trecho citado é procurado no texto real do PDF. Se existir em outra página, a página é corrigida; se não existir, o item fica marcado como não verificado.
- **Isolamento por usuário:** toda consulta filtra pelo dono; documento alheio responde 404.
- **Só o texto é guardado:** o arquivo PDF original não é armazenado.
- **Sem OCR:** PDFs escaneados ficam com status `erro` e uma mensagem clara.
