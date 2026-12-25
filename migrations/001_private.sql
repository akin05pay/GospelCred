BEGIN; CREATE SCHEMA IF NOT EXISTS gc_private; REVOKE ALL ON SCHEMA gc_private FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.profiles (
	id VARCHAR NOT NULL,
	created INTEGER,
	name VARCHAR,
	phone VARCHAR,
	sms BOOLEAN,
	whatsapp BOOLEAN,
	consent INTEGER,
	pending VARCHAR,
	expires INTEGER,
	attempts INTEGER,
	sent INTEGER,
	PRIMARY KEY (id),
	UNIQUE (phone)
)

;
ALTER TABLE gc_private.profiles ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.profiles FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.quotas (
	id VARCHAR NOT NULL,
	created INTEGER,
	count INTEGER,
	PRIMARY KEY (id)
)

;
ALTER TABLE gc_private.quotas ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.quotas FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.audit (
	id VARCHAR NOT NULL,
	subject VARCHAR,
	org VARCHAR,
	created INTEGER,
	event VARCHAR NOT NULL,
	source VARCHAR NOT NULL,
	correlation VARCHAR NOT NULL,
	version INTEGER,
	dedup VARCHAR,
	detail JSON NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(subject) REFERENCES gc_private.profiles (id),
	UNIQUE (dedup)
)

;
CREATE INDEX ix_gc_private_audit_org ON gc_private.audit (org);
CREATE INDEX ix_gc_private_audit_subject ON gc_private.audit (subject);
ALTER TABLE gc_private.audit ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.audit FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.cases (
	id VARCHAR NOT NULL,
	subject VARCHAR NOT NULL,
	org VARCHAR NOT NULL,
	kind VARCHAR NOT NULL,
	external VARCHAR,
	created INTEGER,
	stamp INTEGER,
	state VARCHAR NOT NULL,
	review VARCHAR,
	active VARCHAR,
	PRIMARY KEY (id),
	FOREIGN KEY(subject) REFERENCES gc_private.profiles (id),
	UNIQUE (external),
	UNIQUE (active)
)

;
CREATE INDEX ix_gc_private_cases_org ON gc_private.cases (org);
CREATE INDEX ix_gc_private_cases_subject ON gc_private.cases (subject);
ALTER TABLE gc_private.cases ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.cases FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.memberships (
	id VARCHAR NOT NULL,
	subject VARCHAR NOT NULL,
	org VARCHAR NOT NULL,
	permission VARCHAR NOT NULL,
	created INTEGER,
	PRIMARY KEY (id),
	UNIQUE (subject, org, permission),
	FOREIGN KEY(subject) REFERENCES gc_private.profiles (id)
)

;
CREATE INDEX ix_gc_private_memberships_org ON gc_private.memberships (org);
CREATE INDEX ix_gc_private_memberships_subject ON gc_private.memberships (subject);
ALTER TABLE gc_private.memberships ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.memberships FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.sessions (
	id VARCHAR NOT NULL,
	subject VARCHAR NOT NULL,
	created INTEGER,
	expires INTEGER NOT NULL,
	revoked INTEGER,
	device VARCHAR,
	PRIMARY KEY (id),
	FOREIGN KEY(subject) REFERENCES gc_private.profiles (id)
)

;
CREATE INDEX ix_gc_private_sessions_subject ON gc_private.sessions (subject);
ALTER TABLE gc_private.sessions ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.sessions FROM PUBLIC, anon, authenticated;

CREATE TABLE gc_private.notifications (
	id VARCHAR NOT NULL,
	subject VARCHAR NOT NULL,
	created INTEGER,
	event VARCHAR NOT NULL,
	template VARCHAR NOT NULL,
	channel VARCHAR NOT NULL,
	status VARCHAR,
	sid VARCHAR,
	attempts INTEGER,
	due INTEGER,
	sent INTEGER,
	delivered INTEGER,
	error VARCHAR,
	read INTEGER,
	PRIMARY KEY (id),
	UNIQUE (event, channel),
	FOREIGN KEY(subject) REFERENCES gc_private.profiles (id),
	FOREIGN KEY(event) REFERENCES gc_private.audit (id),
	UNIQUE (sid)
)

;
CREATE INDEX ix_gc_private_notifications_due ON gc_private.notifications (due);
CREATE INDEX ix_gc_private_notifications_subject ON gc_private.notifications (subject);
ALTER TABLE gc_private.notifications ENABLE ROW LEVEL SECURITY; REVOKE ALL ON gc_private.notifications FROM PUBLIC, anon, authenticated;
CREATE FUNCTION gc_private.immutable_log() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$ BEGIN RAISE EXCEPTION 'append only'; END $$;
CREATE TRIGGER immutable_log BEFORE UPDATE OR DELETE OR TRUNCATE ON gc_private.audit FOR EACH STATEMENT EXECUTE FUNCTION gc_private.immutable_log();
COMMIT;
