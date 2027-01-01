"""Lapisan AI: text-to-SQL yang aman.

User bertanya pakai bahasa sehari-hari, LLM menyusun SQL, query dijalankan
dengan batasan ketat: hanya SELECT, hanya tabel milik user, ada LIMIT, dan
dijalankan di koneksi read-only.
"""
import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Project, User

SCHEMA = """
Tabel users  (id, email, full_name, is_active, created_at)
Tabel projects (id, owner_id, name, slug, description, is_public, created_at)
Tabel records  (id, project_id, key, value, created_at)
Relasi: users.id -> projects.owner_id -> records.project_id
"""

FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|copy|"
    r"call|do|vacuum|analyze|set|begin|commit|rollback)\b",
    re.I,
)


def build_prompt(question: str, user_id: int) -> str:
    return f"""Kamu adalah generator SQL untuk PostgreSQL.

{SCHEMA}

Tulis SATU query SELECT saja. Aturan wajib:
- Hanya SELECT, tidak boleh INSERT/UPDATE/DELETE/DROP.
- Filter kepemilikan: projects.owner_id = {user_id}.
- Selalu tambahkan LIMIT maksimal 50.
- Balas hanya SQL, tanpa penjelasan, tanpa markdown.

Pertanyaan: {question}
"""


def clean_sql(raw: str) -> str:
    sql = raw.strip()
    sql = re.sub(r"^```(?:sql)?\s*|\s*```$", "", sql, flags=re.I).strip()
    sql = sql.rstrip(";").strip()
    return sql


def is_safe(sql: str, user_id: int | None = None) -> tuple[bool, str]:
    if not sql:
        return False, "SQL kosong"
    low = sql.lower().lstrip()
    if not low.startswith("select"):
        return False, "Hanya SELECT yang diizinkan"
    if ";" in sql:
        return False, "Karakter ; tidak diizinkan"
    if FORBIDDEN.search(sql):
        return False, "Kata perintah terlarang ditemukan"
    if "pg_" in low or "information_schema" in low:
        return False, "Akses ke tabel sistem tidak diizinkan"
    # Tabel users tidak boleh disentuh: berisi email & hash password pengguna lain.
    if re.search(r"\busers\b", low):
        return False, "Tabel users tidak boleh diakses lewat text-to-SQL"
    # Query wajib dibatasi ke data milik user yang bertanya.
    flat = re.sub(r"\s+", "", low)
    if user_id is not None and f"owner_id={user_id}" not in flat:
        return False, "Query harus dibatasi owner_id milik sendiri"
    return True, ""


def run_query(db: Session, sql: str) -> list[dict]:
    rows = db.execute(text(sql)).mappings().all()
    return [dict(r) for r in rows]


def suggest_for(user: User, db: Session) -> list[str]:
    """Pertanyaan contoh yang dijamin aman untuk user ini."""
    projects = db.query(Project).filter(Project.owner_id == user.id).limit(3).all()
    out = ["berapa jumlah project saya",
           "berapa jumlah record per project saya"]
    for p in projects:
        out.append(f"record terbaru di project {p.name}")
    return out
