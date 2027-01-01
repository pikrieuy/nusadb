from app.ai import sql_guard


def test_clean_sql_strips_markdown_fence():
    assert sql_guard.clean_sql("```sql\nSELECT 1;\n```") == "SELECT 1"


def test_rejects_non_select():
    ok, reason = sql_guard.is_safe("DROP TABLE users")
    assert not ok
    assert "SELECT" in reason


def test_rejects_stacked_queries():
    ok, _ = sql_guard.is_safe("SELECT 1; DROP TABLE projects")
    assert not ok


def test_rejects_forbidden_keywords():
    ok, _ = sql_guard.is_safe("SELECT * FROM projects WHERE owner_id = 1 AND 1=1 DELETE")
    assert not ok


def test_rejects_system_tables():
    ok, _ = sql_guard.is_safe("SELECT * FROM pg_shadow")
    assert not ok


def test_rejects_users_table():
    ok, reason = sql_guard.is_safe(
        "SELECT u.email FROM users u JOIN projects p ON p.owner_id = 1", user_id=1
    )
    assert not ok
    assert "users" in reason


def test_requires_owner_filter():
    ok, reason = sql_guard.is_safe("SELECT * FROM projects LIMIT 5", user_id=1)
    assert not ok
    assert "owner_id" in reason


def test_accepts_scoped_query():
    ok, _ = sql_guard.is_safe(
        "SELECT COUNT(*) FROM records r JOIN projects p ON p.id = r.project_id "
        "WHERE p.owner_id = 1 LIMIT 50",
        user_id=1,
    )
    assert ok


def test_owner_filter_tolerates_no_spaces():
    ok, _ = sql_guard.is_safe(
        "SELECT * FROM projects p WHERE p.owner_id=1 LIMIT 5", user_id=1
    )
    assert ok
