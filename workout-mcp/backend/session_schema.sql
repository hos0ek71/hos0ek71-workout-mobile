CREATE TABLE workout_private_migration_versions (
 version int PRIMARY KEY, checksum text NOT NULL,
 mode text NOT NULL DEFAULT 'legacy' CHECK(mode IN ('legacy','mirror','read','active','paused')),
 epoch bigint NOT NULL DEFAULT 0, recovery_digest text
);
CREATE TABLE workout_private_sessions (
 owner text NOT NULL, session_id uuid NOT NULL, source_kind text NOT NULL,
 start_key uuid, start_digest text, workout_date date, routine_id text NOT NULL,
 capture_mode text NOT NULL, started_at timestamptz, ended_at timestamptz, closed_at timestamptz,
 status text NOT NULL, revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
 routine_version int, baseline_ref text, config jsonb, ordinary_exercise text, native_slot text, native_option text,
 PRIMARY KEY(owner,session_id), UNIQUE(owner,start_key),
 UNIQUE(owner,workout_date,ordinary_exercise), UNIQUE(owner,workout_date,native_slot,native_option),
 FOREIGN KEY(owner,workout_date,ordinary_exercise) REFERENCES workout_private_records,
 FOREIGN KEY(owner,workout_date,native_slot,native_option) REFERENCES workout_private_equipment_records,
 FOREIGN KEY(owner,routine_version) REFERENCES workout_private_routines,
 CHECK(ended_at>=started_at), CHECK(workout_date IS NOT NULL OR (capture_mode='retrospective' AND status IN ('open','cancelled'))),
 CHECK((source_kind='ordinary' AND ordinary_exercise IS NOT NULL AND native_slot IS NULL AND native_option IS NULL)
 OR (source_kind='equipment' AND ordinary_exercise IS NULL AND native_slot IS NOT NULL AND native_option IS NOT NULL)
 OR (source_kind='native' AND ordinary_exercise IS NULL AND native_slot IS NULL AND native_option IS NULL)),
 CHECK((source_kind='native' AND status IN ('open','closed','cancelled') AND start_key IS NOT NULL AND start_digest IS NOT NULL
 AND config IS NOT NULL AND num_nonnulls(routine_version,baseline_ref)=1 AND (status='open')=(closed_at IS NULL)
 AND ((capture_mode='live' AND started_at IS NOT NULL) OR (capture_mode='retrospective' AND started_at IS NULL AND ended_at IS NULL)))
 OR (source_kind<>'native' AND status='legacy_unknown' AND capture_mode='legacy'
 AND num_nonnulls(start_key,routine_version,baseline_ref,started_at,ended_at,closed_at)=0))
);
CREATE TABLE workout_private_exercise_records (
 owner text, session_id uuid NOT NULL, record_id uuid, exercise text NOT NULL, slot_id text, equipment_id text,
 actual_order int CHECK(actual_order>0), performed_at timestamptz, time_source text NOT NULL DEFAULT 'unknown',
 committed_at timestamptz, memo text NOT NULL, record jsonb NOT NULL, target jsonb, token text,
 PRIMARY KEY(owner,record_id), FOREIGN KEY(owner,session_id) REFERENCES workout_private_sessions,
 FOREIGN KEY(owner,token) REFERENCES workout_private_confirmations,
 UNIQUE(owner,session_id,actual_order),
 CHECK((time_source='unknown' AND performed_at IS NULL) OR (time_source IN ('live','user_specified') AND performed_at IS NOT NULL)),
 CHECK((token IS NULL AND session_id=record_id) OR (token IS NOT NULL AND committed_at IS NOT NULL AND target IS NOT NULL))
);
CREATE INDEX workout_private_name_history ON workout_private_exercise_records(owner,exercise);
CREATE TABLE workout_private_set_records (
 owner text,record_id uuid,set_no int CHECK(set_no BETWEEN 1 AND 20),
 reps int NOT NULL CHECK(reps BETWEEN 1 AND 500),load numeric CHECK(load>=0 AND load<'Infinity'),
 unit_state text NOT NULL CHECK(unit_state IN ('kg','lb','unspecified')), completed_at timestamptz,
 PRIMARY KEY(owner,record_id,set_no), FOREIGN KEY(owner,record_id) REFERENCES workout_private_exercise_records
);
CREATE FUNCTION workout_private_check_sets() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE k uuid; a text;
BEGIN
 IF TG_OP='UPDATE' AND (OLD.owner,OLD.record_id)<>(NEW.owner,NEW.record_id) THEN RAISE EXCEPTION 'set identity'; END IF;
 k:=coalesce(NEW.record_id,OLD.record_id); a:=coalesce(NEW.owner,OLD.owner);
 IF (SELECT count(*)<>coalesce(max(set_no),1) OR count(*)<>(SELECT jsonb_array_length(record->'reps') FROM workout_private_exercise_records WHERE owner=a AND record_id=k)
 FROM workout_private_set_records WHERE owner=a AND record_id=k) THEN RAISE EXCEPTION 'set sequence'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER valid_sets AFTER INSERT OR UPDATE OR DELETE ON workout_private_set_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION workout_private_check_sets();
CREATE CONSTRAINT TRIGGER has_sets AFTER INSERT ON workout_private_exercise_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION workout_private_check_sets();
CREATE TABLE workout_private_session_drafts (
 owner text,session_id uuid, revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
 items jsonb NOT NULL DEFAULT '[]', journal jsonb NOT NULL DEFAULT '{}',
 PRIMARY KEY(owner,session_id),FOREIGN KEY(owner,session_id) REFERENCES workout_private_sessions
);
CREATE TABLE workout_private_completion_receipts (
 owner text, original_session_id uuid,event_key uuid, record_id uuid NOT NULL,set_no int NOT NULL CHECK(set_no BETWEEN 0 AND 20),
 received_at timestamptz NOT NULL, delayed boolean NOT NULL,digest text NOT NULL,result jsonb NOT NULL,
 PRIMARY KEY(owner,original_session_id,event_key),UNIQUE(owner,original_session_id,record_id,set_no),
 FOREIGN KEY(owner,original_session_id) REFERENCES workout_private_sessions
);
CREATE TABLE workout_private_daily_targets (
 owner text, workout_date date,routine text,version text,targets jsonb NOT NULL,
 PRIMARY KEY(owner,workout_date,routine,version)
);
CREATE VIEW workout_private_history AS
 SELECT s.owner,workout_date,routine_id AS routine,exercise,slot_id,equipment_id,committed_at AS confirmed_at,
 record,source_kind,s.session_id,e.record_id,s.status,started_at,ended_at,actual_order,performed_at,time_source,target,
 coalesce(routine_version::text,baseline_ref) AS version
 FROM workout_private_sessions s JOIN workout_private_exercise_records e USING(owner,session_id);


-- Check at commit so the two legacy writers can project the entire batch first.
-- Old deployments cannot commit an invisible row even through an already open connection.
CREATE FUNCTION workout_private_require_projection() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE phase text;
BEGIN
 SELECT mode INTO STRICT phase FROM workout_private_migration_versions WHERE version=1 FOR SHARE;
 IF phase='legacy' THEN RETURN NULL; END IF;
 IF phase='paused' OR TG_OP<>'INSERT' THEN RAISE EXCEPTION 'history read only'; END IF;
 IF TG_TABLE_NAME='workout_private_records' THEN
   PERFORM 1 FROM workout_private_history WHERE owner=NEW.owner AND workout_date=NEW.workout_date
    AND source_kind='ordinary' AND exercise=NEW.exercise AND record=NEW.record AND routine=NEW.routine;
 ELSE
   PERFORM 1 FROM workout_private_history WHERE owner=NEW.owner AND workout_date=NEW.workout_date
    AND source_kind='equipment' AND slot_id=NEW.slot_id AND equipment_id=NEW.equipment_id
    AND record=NEW.record AND routine=NEW.routine;
 END IF;
 IF NOT FOUND THEN RAISE EXCEPTION 'missing projection'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER projected_records AFTER INSERT OR UPDATE OR DELETE ON workout_private_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION workout_private_require_projection();
CREATE CONSTRAINT TRIGGER projected_equipment AFTER INSERT OR UPDATE OR DELETE ON workout_private_equipment_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION workout_private_require_projection();

