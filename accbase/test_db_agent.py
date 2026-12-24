"""The queue must work with the packages the job installs. Run: pytest accbase"""
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session, create_engine, select

import db_agent
from db_agent import AccbaseDBAgent, QueuedSample


@pytest.fixture
def agent(monkeypatch):
    engine = create_engine("sqlite://")
    monkeypatch.setattr(db_agent, "create_engine", lambda *args, **kwargs: engine)
    return AccbaseDBAgent(host="none", user="none", password="none")


def get_sample(agent):
    with Session(agent.engine) as session:
        return session.exec(select(QueuedSample)).one()


def as_utc(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def test_queue_sample_and_update_status(agent):
    assert agent.queue_sample("s1", "gse1", "accbase/gse1:samples")
    assert not agent.queue_sample("s1", "gse1", "accbase/gse1:samples")

    queued = get_sample(agent)
    now = datetime.now(timezone.utc)
    assert queued.status == "pending"
    assert abs(now - as_utc(queued.created_at)) < timedelta(minutes=1)

    assert agent.update_status("s1", "gse1", "processing")
    updated = get_sample(agent)
    assert updated.status == "processing"
    assert as_utc(updated.updated_at) >= as_utc(queued.updated_at)
