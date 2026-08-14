# Backend Clean Setup

## Install

```bash
cd /Users/pranavsantoshrao/Navsetu/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Configure

```bash
cp .env.example .env
```

Edit `.env` if your MySQL credentials differ.
The backend listens on `PORT` from `.env`, and defaults to `5001`.

## Create schema only

```bash
chmod +x scripts/setup_clean_db.sh
./scripts/setup_clean_db.sh
```

This imports the clean crawl-first schema only. It does not load any seed data.

The schema is documented in [`DATABASE_CONTRACT.md`](./DATABASE_CONTRACT.md).
At a high level it includes:
- `documents`
- `crawl_runs`
- `source_pages`
- `structural_units`
- `provisions`
- `provision_clauses`
- `sub_provisions`
- `cross_references`
- `embeddings`
- `users`
- `chat_history`
- `amendments`
- `amendment_changes`

The key rule is simple:
- crawl and store canonical legal text in the database
- embed from the stored legal text
- keep AI explanations out of the source corpus

For retrieval, the recommended production setup is:
- MySQL for canonical statute data
- Qdrant for vector search and metadata filtering
- FAISS only as a local fallback when Qdrant is not configured

## Ollama

Install Ollama, then start it:

```bash
ollama serve
ollama pull mistral
```

## Run

```bash
python app.py
```

If you only want the API server and do not have Ollama yet, the backend can still start, but the streaming answer route will return the fallback AI-unavailable message.

## Crawl BNSS

To load the Bharatiya Nagarik Suraksha Sanhita corpus, run:

```bash
python scripts/crawl_bnss.py
python embedding/build_index.py
```

If the site blocks direct HTTP fetches, the BNSS crawler uses Playwright as a browser fallback. Install it once and download Chromium:

```bash
python -m pip install playwright
python -m playwright install chromium
```

## Vector store

If you want the plug-and-play production path, run Qdrant and set:

```bash
QDRANT_URL=http://127.0.0.1:6333
QDRANT_COLLECTION=navsetu_provisions
```

When `QDRANT_URL` is set, `python embedding/build_index.py` will sync the provision embeddings into Qdrant as well as writing the local FAISS files. If Qdrant is not set, the backend keeps using the local FAISS index.

## Full corpus path

When we expand beyond BNS and BNSS, the same schema supports more statutes without changing the table design. The next step is to add a multi-document crawl manifest, crawl each supported act, then rebuild embeddings and FAISS from the stored rows.

## EC2 deployment

If you want the full stack on one AWS EC2 instance, clone the backend and frontend repos side by side:

```bash
mkdir -p /opt/nayasetu
cd /opt/nayasetu
git clone <backend-repo-url> backend
git clone <frontend-repo-url> nayesetu-front-
cd backend
cp .env.example .env
```

Then set the EC2 `.env` values for MySQL and Qdrant, and bring the stack up:

```bash
docker compose -f docker-compose.ec2.yml up -d --build
```

To load the clean schema into the MySQL container:

```bash
docker compose -f docker-compose.ec2.yml exec -T mysql sh -lc 'mysql -uroot -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < schema_clean.sql
```

To run crawls and build embeddings on EC2:

```bash
docker compose -f docker-compose.ec2.yml run --rm backend python scripts/crawl_bns.py
docker compose -f docker-compose.ec2.yml run --rm backend python scripts/crawl_bnss.py
docker compose -f docker-compose.ec2.yml run --rm backend python embedding/build_index.py
```

The frontend container serves the app on port 80 and proxies `/api` to the backend container, so the browser can use the EC2 host directly without hardcoded `localhost` URLs.

## GitHub Actions deploy

The repo now includes a GitHub Actions workflow at [backend/.github/workflows/deploy.yml](/Users/pranavsantoshrao/Navsetu/backend/.github/workflows/deploy.yml), and the frontend repo should have the same workflow file at [nayesetu-front-/.github/workflows/deploy.yml](/Users/pranavsantoshrao/Navsetu/nayesetu-front-/.github/workflows/deploy.yml).

Required GitHub secrets:

- `EC2_HOST`
- `EC2_USER`
- `EC2_SSH_KEY`
- `EC2_SSH_PORT` optional, defaults to `22`
- `EC2_BACKEND_DIR` optional, defaults to `/opt/nayasetu/backend`
- `EC2_FRONTEND_DIR` optional, defaults to `/opt/nayasetu/nayesetu-front-`
- `EC2_COMPOSE_FILE` optional, defaults to `docker-compose.ec2.yml`

One-time EC2 setup:

- Create the backend and frontend directories on EC2.
- Clone both private repos once on EC2.
- Give EC2 Git access to both private repos with a deploy key or machine user key.

After that, every push to `main` will SSH into EC2, pull the latest code, and restart the stack.
