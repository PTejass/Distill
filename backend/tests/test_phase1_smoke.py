import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.db import Base
from app.main import app
from app.models import Analysis, Submission, SubmissionItem, User


def test_health_and_swagger() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert "/health" in openapi_resp.json()["paths"]


def test_schema_check_constraints() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        user = User(id=uuid.uuid4(), email="test@example.com")
        sub = Submission(id=uuid.uuid4(), user_id=user.id, content_hash="abc123")
        db.add_all([user, sub])
        db.commit()

        # Position 11 must violate CHECK (position BETWEEN 1 AND 10)
        bad_pos = SubmissionItem(
            id=uuid.uuid4(), submission_id=sub.id, position=11, content="text", word_count=150
        )
        db.add(bad_pos)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # Word count 149 must violate CHECK (word_count BETWEEN 150 AND 250)
        bad_wc = SubmissionItem(
            id=uuid.uuid4(), submission_id=sub.id, position=1, content="text", word_count=149
        )
        db.add(bad_wc)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # Analysis word_count 101 must violate CHECK (word_count <= 100)
        bad_analysis = Analysis(
            id=uuid.uuid4(),
            submission_id=sub.id,
            analysis_text="too long",
            word_count=101,
            model_used="gemini-2.5-flash",
        )
        db.add(bad_analysis)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
