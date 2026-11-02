from pathlib import Path
import sys,json
SS=Path(__file__).resolve().parent
sys.path.insert(0,str(SS))
from core_schemas import PEV_EDGES, export_json_schema
(SS/'core_contracts.schema.json').write_text(json.dumps(export_json_schema(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
edges=json.dumps({k:sorted(v) for k,v in PEV_EDGES.items()},separators=(',',':'))
block=r'''
-- BEGIN GENERATED PEV GUARD from core_schemas.PEV_EDGES
CREATE FUNCTION fm_v14.task_update_guard() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,fm_v14 AS $$
DECLARE edges jsonb:='__EDGES__'::jsonb;
BEGIN
 IF NEW.tenant_id<>OLD.tenant_id OR NEW.subject_person_id<>OLD.subject_person_id OR NEW.task_id<>OLD.task_id THEN
   RAISE EXCEPTION 'Immutable task identity'; END IF;
 IF NEW.task_version<>OLD.task_version+1 THEN RAISE EXCEPTION 'STALE_VERSION'; END IF;
 IF NEW.max_steps_per_turn>OLD.max_steps_per_turn THEN RAISE EXCEPTION 'Budget escalation forbidden'; END IF;
 IF NEW.runtime_state<>OLD.runtime_state AND NOT coalesce((edges->OLD.runtime_state) ? NEW.runtime_state,false) THEN
   RAISE EXCEPTION 'Illegal PEV edge'; END IF;
 IF NEW.runtime_state='REPAIRING' AND OLD.runtime_state<>'REPAIRING'
    AND (OLD.repair_count<>0 OR NEW.repair_count<>OLD.repair_count+1) THEN
   RAISE EXCEPTION 'Exactly one counted semantic repair is permitted'; END IF;
 IF NEW.turn_id=OLD.turn_id AND NEW.runtime_state='EXECUTING' AND OLD.runtime_state<>'EXECUTING'
    AND NEW.steps_used<>OLD.steps_used+1 THEN
   RAISE EXCEPTION 'Entering execution must atomically consume one step'; END IF;
 IF NEW.turn_id=OLD.turn_id THEN
   IF NEW.steps_used<OLD.steps_used OR NEW.repair_count<OLD.repair_count
      OR NEW.natural_language_question_rounds<OLD.natural_language_question_rounds THEN
     RAISE EXCEPTION 'Budget counters cannot roll back'; END IF;
 ELSE
   -- This reference must be authenticated by middleware against a registered
   -- NEW user input event. A custom GUC alone is not proof of authenticity.
   IF OLD.runtime_state<>'WAIT_USER' OR NEW.runtime_state<>'GUARDED'
      OR nullif(current_setting('fm_v14.new_user_turn_event_ref',true),'') IS NULL THEN
     RAISE EXCEPTION 'Unverified turn reset'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER task_transition_guard BEFORE UPDATE ON fm_v14.m04_tasks
 FOR EACH ROW EXECUTE FUNCTION fm_v14.task_update_guard();
REVOKE ALL ON FUNCTION fm_v14.task_update_guard() FROM PUBLIC;
-- END GENERATED PEV GUARD
'''.replace('__EDGES__',edges)
p=SS/'core_contracts.sql';s=p.read_text(encoding='utf-8')
start=s.find('-- BEGIN GENERATED PEV GUARD')
if start>=0:
 end=s.index('-- END GENERATED PEV GUARD',start)+len('-- END GENERATED PEV GUARD')
 s=s[:start]+s[end:]
s=s.replace('\nCOMMIT;',block+'\nCOMMIT;')
p.write_text(s,encoding='utf-8')
print('Generated SQL PEV transition and monotone budget guard from Python edge source')
