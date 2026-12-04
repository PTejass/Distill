from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_swagger() -> None:
    """Verify /health returns 200 ok and /docs serves OpenAPI UI."""
    client = TestClient(app)

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "ok"}

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "Text Analyzer API" in docs_res.text

    openapi_res = client.get("/openapi.json")
    assert openapi_res.status_code == 200
    paths = openapi_res.json()["paths"]
    assert "/health" in paths
    assert "/auth/signup" in paths
    assert "/submissions" in paths


def test_sql_migrations_present() -> None:
    """Verify SQL schema and RPC migration files exist with required constraints."""
    migrations_dir = Path(__file__).resolve().parents[1] / "migrations"
    schema_sql = (migrations_dir / "001_initial_schema.sql").read_text(encoding="utf-8")
    rpc_sql = (migrations_dir / "002_rpc_create_submission.sql").read_text(encoding="utf-8")

    assert "position BETWEEN 1 AND 10" in schema_sql
    assert "word_count BETWEEN 150 AND 250" in schema_sql
    assert "word_count <= 100" in schema_sql
    assert "CREATE OR REPLACE FUNCTION public.create_submission_with_analysis" in rpc_sql
