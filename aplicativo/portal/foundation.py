"""Dados privados do portal integrado. Migração controlada fora da função web."""

import time
import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    ForeignKey,
    Integer,
    MetaData,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base(metadata=MetaData(schema="gc_private"))


def now():
    return int(time.time())


def uid():
    return str(uuid.uuid4())


def key():
    return Column(String, primary_key=True, default=uid)


def owner():
    return Column(String, ForeignKey("profiles.id"), index=True, nullable=False)


class Profile(Base):
    __tablename__ = "profiles"
    id = key()
    created = Column(Integer, default=now)
    name = Column(String)
    phone = Column(String, unique=True)
    sms = Column(Boolean, default=False)
    whatsapp = Column(Boolean, default=False)
    consent = Column(Integer)
    pending = Column(String)
    expires = Column(Integer, default=0)
    attempts = Column(Integer, default=0)
    sent = Column(Integer, default=0)


class Membership(Base):
    __tablename__ = "memberships"
    id = key()
    subject = owner()
    org = Column(String, nullable=False, index=True)
    permission = Column(String, nullable=False)
    created = Column(Integer, default=now)
    __table_args__ = (UniqueConstraint("subject", "org", "permission"),)


class SessionRecord(Base):
    __tablename__ = "sessions"
    id = key()
    subject = owner()
    created = Column(Integer, default=now)
    expires = Column(Integer, nullable=False)
    revoked = Column(Integer)
    device = Column(String)


class Case(Base):
    __tablename__ = "cases"
    id = key()
    subject = owner()
    org = Column(String, nullable=False, index=True)
    kind = Column(String, nullable=False)
    external = Column(String, unique=True)
    created = Column(Integer, default=now)
    stamp = Column(Integer, default=0)
    state = Column(String, nullable=False)
    review = Column(String, default="PENDING")
    active = Column(String, unique=True)


class Audit(Base):
    __tablename__ = "audit"
    id = key()
    subject = Column(String, ForeignKey("profiles.id"), index=True)
    org = Column(String, index=True)
    created = Column(Integer, default=now)
    event = Column(String, nullable=False)
    source = Column(String, nullable=False)
    correlation = Column(String, nullable=False)
    version = Column(Integer, default=1)
    dedup = Column(String, unique=True)
    detail = Column(JSON, nullable=False)


class Notice(Base):
    __tablename__ = "notifications"
    id = key()
    subject = owner()
    created = Column(Integer, default=now)
    event = Column(String, ForeignKey("audit.id"), nullable=False)
    template = Column(String, nullable=False)
    channel = Column(String, nullable=False)
    status = Column(String, default="CREATED")
    sid = Column(String, unique=True)
    attempts = Column(Integer, default=0)
    due = Column(Integer, default=now, index=True)
    sent = Column(Integer)
    delivered = Column(Integer)
    error = Column(String)
    read = Column(Integer)
    __table_args__ = (UniqueConstraint("event", "channel"),)


class Quota(Base):
    __tablename__ = "quotas"
    id = key()
    created = Column(Integer, default=now)
    count = Column(Integer, default=0)


if __name__ == "__main__":
    from sqlalchemy.dialects import postgresql
    from sqlalchemy.schema import CreateIndex, CreateTable

    print(
        "BEGIN; CREATE SCHEMA IF NOT EXISTS gc_private; REVOKE ALL ON SCHEMA gc_private FROM PUBLIC, anon, authenticated;"
    )
    for t in Base.metadata.sorted_tables:
        for stmt in [
            CreateTable(t),
            *[CreateIndex(i) for i in sorted(t.indexes, key=lambda i: i.name)],
        ]:
            print(str(stmt.compile(dialect=postgresql.dialect())) + ";")
        print(
            f"ALTER TABLE {t.fullname} ENABLE ROW LEVEL SECURITY; REVOKE ALL ON {t.fullname} FROM PUBLIC, anon, authenticated;"
        )
    print("""CREATE FUNCTION gc_private.immutable_log() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$ BEGIN RAISE EXCEPTION 'append only'; END $$;
CREATE TRIGGER immutable_log BEFORE UPDATE OR DELETE OR TRUNCATE ON gc_private.audit FOR EACH STATEMENT EXECUTE FUNCTION gc_private.immutable_log();
COMMIT;""")
