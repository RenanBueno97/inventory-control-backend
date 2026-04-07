# Estoque API

Backend REST (FastAPI) para controle de estoque: produtos, entradas/saídas, histórico de preço, promoções, recebimentos/pagamentos e RBAC (`admin`, `usuario`, `vendedor`).

## Requisitos

- Python 3.12+
- PostgreSQL 16+ (local via Docker ou gerenciado, por exemplo Vercel Postgres / Neon)

## Configuração local

1. Copie o ambiente: `cp .env.example .env` e ajuste `DATABASE_URL`, `DATABASE_URL_SYNC` e `JWT_SECRET`.
2. Suba o Postgres: `docker compose up -d postgres`.
3. Crie um virtualenv, instale dependências: `pip install -r requirements.txt`.
4. Rode migrações: `alembic upgrade head`.
5. Inicie a API: `uvicorn app.main:app --reload`.

Primeiro usuário: `POST /auth/register` sem token cria o **primeiro** usuário como **admin** (papéis seguintes exigem admin autenticado). Opcionalmente defina `BOOTSTRAP_ADMIN_EMAIL` e `BOOTSTRAP_ADMIN_PASSWORD` no `.env` para criar um admin na subida quando não houver usuários.

## Docker (Postgres + API)

```bash
docker compose up --build
```

A API fica em `http://localhost:8000`. O serviço `api` executa `alembic upgrade head` antes do Uvicorn.

## Documentação interativa

- Swagger UI: `http://localhost:8000/docs`

## Banco na Vercel

O banco não roda “dentro” do deploy serverless: use **Postgres gerenciado** (Vercel Postgres / Neon), copie a connection string para `DATABASE_URL` (async) e configure `DATABASE_URL_SYNC` com o driver síncrono para migrações, por exemplo:

- `DATABASE_URL`: `postgresql+asyncpg://user:pass@host/db?ssl=require`
- `DATABASE_URL_SYNC`: `postgresql+psycopg2://user:pass@host/db?sslmode=require`

Migrações não rodam automaticamente em cada deploy: execute `alembic upgrade head` no CI ou manualmente antes de liberar versão.

## Deploy API na Vercel

- Raiz do projeto com `api/index.py` (handler Mangum) e `vercel.json`.
- Variáveis de ambiente: `DATABASE_URL`, `DATABASE_URL_SYNC`, `JWT_SECRET`, etc.
- `lifespan` está desligado no Mangum (`lifespan="off"`); use migrações e bootstrap via CI ou script, não dependa do `lifespan` da app na primeira requisição serverless.

## Papéis (resumo)

| Recurso | admin | usuario | vendedor |
|--------|-------|---------|----------|
| Produtos CRUD / preço / histórico | sim | sim | leitura (custo oculto) |
| Entrada de estoque | sim | sim | não |
| Saída de estoque | sim | sim | sim |
| Promoções | sim | sim | não |
| Financeiro | sim | sim | não |
| Excluir produto | sim | não | não |

## Testes (opcional)

```bash
pip install -r requirements-dev.txt
pytest tests/
```
