# NusaDB

Database-as-a-service kecil dengan REST API, PostgreSQL, Redis, Docker, CI/CD,
dan lapisan text-to-SQL bertenaga LLM.

Dibangun sebagai satu proyek portofolio: satu repo, lima lapisan, bisa dipakai
untuk melamar backend, devops, data engineer, maupun QA tanpa bikin proyek baru.

## Isi

| Lapisan | Apa | Stack |
|---|---|---|
| 1 | REST API + auth JWT | FastAPI, python-jose, passlib |
| 2 | Database relasional + cache | PostgreSQL 16, Redis 7, SQLAlchemy |
| 3 | Container | Docker multi-stage, healthcheck, user non-root |
| 4 | Pipeline otomatis | GitHub Actions: lint, test, build |
| 5 | Operasional | health check, rate limit, log |
| 6 | Lapisan AI | text-to-SQL dengan guard (LLM, Gemini/Claude via router) |

## Jalankan lokal

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

docker run -d --name nusadb-pg -e POSTGRES_USER=nusadb \
  -e POSTGRES_PASSWORD=nusadb -e POSTGRES_DB=nusadb -p 5432:5432 postgres:16-alpine
docker run -d --name nusadb-redis -p 6379:6379 redis:7-alpine

cp .env.example .env   # isi LLM_BASE_URL / LLM_API_KEY kalau mau lapisan AI
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Buka `http://localhost:8000/docs`.

## Docker

```bash
docker build -t nusadb .
docker run -d -p 8000:8000 \
  -e DATABASE_URL=postgresql+psycopg2://nusadb:nusadb@db:5432/nusadb \
  -e REDIS_URL=redis://cache:6379/0 \
  nusadb
```

`docker compose up` juga bisa (file `docker-compose.yml` disediakan).

## API

| Method | Path | Keterangan |
|---|---|---|
| POST | `/api/auth/register` | daftar user |
| POST | `/api/auth/login` | dapat JWT |
| GET | `/api/auth/me` | profil sendiri |
| POST | `/api/projects` | buat project |
| GET | `/api/projects` | list project milik sendiri |
| GET | `/api/projects/{id}` | detail project |
| PATCH | `/api/projects/{id}` | ubah project |
| DELETE | `/api/projects/{id}` | hapus project |
| POST | `/api/projects/{id}/records` | tambah record |
| GET | `/api/projects/{id}/records` | list record |
| DELETE | `/api/projects/{id}/records/{rid}` | hapus record |
| GET | `/api/stats` | jumlah project & record |
| POST | `/api/ai/ask` | tanya pakai bahasa biasa → SQL |
| GET | `/api/ai/suggestions` | contoh pertanyaan |
| GET | `/health` | status DB + Redis |

## Lapisan AI

`POST /api/ai/ask` menerima pertanyaan bahasa biasa, LLM menyusun SQL, guard
memeriksa, lalu query dijalankan.

Guard menolak:
- perintah selain `SELECT`
- query bertumpuk (`;`)
- kata perintah berbahaya (`DROP`, `DELETE`, `UPDATE`, ...)
- tabel sistem (`pg_*`, `information_schema`)
- tabel `users` (berisi email & hash password)
- query yang tidak dibatasi `owner_id` milik penanya

Kalau LLM tidak dikonfigurasi, endpoint mengembalikan `error` tanpa menjalankan
query apa pun. Fitur AI tidak wajib untuk menjalankan aplikasi.

## Test

```bash
.venv/bin/pytest -q      # 19 test
.venv/bin/ruff check app tests
```

Test memakai database terpisah (`nusadb_test`) supaya tidak menghapus data dev.

## Keputusan desain

- **Guard di aplikasi, bukan hanya di prompt.** Prompt bisa dibujuk; guard
  memeriksa SQL jadi. Tabel `users` diblokir eksplisit karena kebocoran nyata
  ditemukan saat pengujian: pertanyaan "tampilkan email user lain" menghasilkan
  query ke `users`.
- **Redis mati tidak mematikan API.** Rate limit gagal dibuka (fail-open),
  karena cache bukan sumber kebenaran.
- **Test pakai database sendiri.** `drop_all` di test pernah menghapus data dev.
- **Satu lapisan, satu cerita.** Lapisan bisa diceritakan terpisah sesuai
  lowongan yang dilamar.
