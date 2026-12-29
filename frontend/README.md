# Edital Inteligente — frontend (Angular)

Telas: entrar/criar conta, meus editais (com painel e envio de PDF) e a página
do edital com abas Resumo, Prazos, Checklist e Assistente.

## Configuração da API

A URL do backend fica em `public/config.json` e é lida quando a página abre.
Para trocar o endereço **não é preciso recompilar**: edite o arquivo.

- Produção (padrão): `https://sprintfinal.onrender.com`
- Local: `http://127.0.0.1:8000` (o backend já libera `http://localhost:4200` no CORS)

## Rodando localmente

```bash
cd frontend
npm install
npm start          # abre em http://localhost:4200
```

## Build

```bash
npm run build      # saída em dist/app/browser
```

## Publicação na Vercel

1. Importe o repositório e defina **Root Directory** como `frontend`.
2. Framework: Angular (detectado sozinho). Build: `npm run build`.
   Output Directory: `dist/app/browser`.
3. O `vercel.json` já faz o redirecionamento das rotas para o `index.html`.
4. Depois do deploy, coloque a URL da Vercel (sem barra no final) na variável
   `CORS_ORIGINS` do backend no Render e reinicie o serviço.

## Estrutura

```
src/app/core/    serviços (API, login), interceptor, guarda de rotas, modelos
src/app/pages/   login, documents, document-detail, checklist, assistant
public/config.json   URL da API
```
