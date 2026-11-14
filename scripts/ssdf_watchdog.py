#!/usr/bin/env python3
"""SSDF watchdog v0.2: fail-closed task, evidence, registry and baseline checks.

SHA-256 detects drift; it is not a signature. Baseline PASS requires an
OWNER_APPROVED record and the exact baseline-file digest in protected Actions
repository variable SSDF_APPROVED_BASELINE_SHA256. The event hash is an
unkeyed SCAR-compatible integrity field, not a signed/durable ledger.
"""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
POLICY_PATH=ROOT/".github"/"ssdf-policy.json"
TASK_RE=re.compile(r"^\s*- task:\s*([A-Z]{2}\.\d+\.\d+)\s*$",re.M)
MAP_RE=re.compile(r"\{\s*task:\s*([A-Z]{2}\.\d+\.\d+).*?implementation_status:\s*([A-Z_]+)")
STATUSES={"PASS","FAIL","BLOCKED","NOT_RUN","STALE","UNPROVEN"}
HEX=re.compile(r"^[0-9a-f]{64}$")

def scalar(value):
    if value is None: return None
    value=value.strip()
    return value[1:-1] if len(value)>=2 and value[0]==value[-1] and value[0] in "\"'" else value

def field(block,name):
    match=re.search(rf"(?m)^\s+{re.escape(name)}:\s*(.*?)\s*$",block)
    return scalar(match.group(1)) if match else None

def parse_tasks(source,status_field="status"):
    matches=list(TASK_RE.finditer(source)); tasks=[]
    for index,match in enumerate(matches):
        block=source[match.start():matches[index+1].start() if index+1<len(matches) else len(source)]
        raw=field(block,"evidence")
        try: evidence=json.loads(raw) if raw is not None else None
        except json.JSONDecodeError: evidence=None
        tasks.append({"task":match.group(1),"status":field(block,status_field),"evidence":evidence,
                      "verified_by":field(block,"verified_by"),"verified_at":field(block,"verified_at")})
    return tasks

def aware_timestamp(value):
    if not isinstance(value,str) or not value.strip(): return False
    try: parsed=datetime.fromisoformat(value.strip().replace("Z","+00:00"))
    except ValueError: return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None

def safe_evidence_path(value):
    if not isinstance(value,str) or not value or "\\" in value: return None
    candidate=Path(value)
    if candidate.is_absolute() or any(part in {"",".",".."} for part in candidate.parts): return None
    resolved=(ROOT/candidate).resolve()
    try: resolved.relative_to(ROOT.resolve())
    except ValueError: return None
    return resolved if resolved.is_file() else None

def validate_pass_evidence(task,failures):
    task_id=task["task"]; evidence=task.get("evidence")
    if not isinstance(evidence,list) or not evidence: failures.append(f"TASK_PASS_EVIDENCE_EMPTY:{task_id}")
    else:
        for item in evidence:
            if not isinstance(item,dict) or set(item)!={"path","sha256"}:
                failures.append(f"TASK_PASS_EVIDENCE_RECORD_INVALID:{task_id}"); continue
            path=safe_evidence_path(item.get("path")); digest=item.get("sha256")
            if path is None: failures.append(f"TASK_PASS_EVIDENCE_INVALID:{task_id}:{item.get('path')}")
            elif not isinstance(digest,str) or not HEX.fullmatch(digest): failures.append(f"TASK_PASS_EVIDENCE_HASH_INVALID:{task_id}")
            elif hashlib.sha256(path.read_bytes()).hexdigest()!=digest: failures.append(f"TASK_PASS_EVIDENCE_HASH_MISMATCH:{task_id}:{item.get('path')}")
    verifier=task.get("verified_by")
    if not isinstance(verifier,str) or not verifier.strip() or verifier.lower() in {"null","~"}: failures.append(f"TASK_PASS_VERIFIER_MISSING:{task_id}")
    if not aware_timestamp(task.get("verified_at")): failures.append(f"TASK_PASS_TIMESTAMP_NOT_TIMEZONE_AWARE:{task_id}")

def registry(path,status_field,label,failures):
    if not path.is_file(): failures.append(f"{label}_FILE_MISSING"); return {}
    source=path.read_text(encoding="utf-8")
    if label=="MAPPING":
        tasks=[{"task":m.group(1),"status":m.group(2)} for line in source.splitlines() if (m:=MAP_RE.search(line))]
    else: tasks=parse_tasks(source,status_field)
    ids=[task["task"] for task in tasks]
    if not tasks: failures.append(f"{label}_TASKS_MISSING")
    if len(ids)!=len(set(ids)): failures.append(f"{label}_TASK_IDS_DUPLICATE")
    return {task["task"]:task for task in tasks}

def cross_check(checklist,classification,mapping,failures):
    id_sets=(set(checklist),set(classification),set(mapping))
    if not id_sets[0]==id_sets[1]==id_sets[2]: failures.append("TASK_REGISTRY_ID_SET_MISMATCH")
    for task_id in id_sets[0]&id_sets[1]:
        if checklist[task_id].get("status")!=classification[task_id].get("status"):
            failures.append(f"TASK_CLASSIFICATION_STATUS_MISMATCH:{task_id}")
    for task_id,record in mapping.items():
        if record.get("status") not in STATUSES: failures.append(f"MAPPING_IMPLEMENTATION_STATUS_INVALID:{task_id}:{record.get('status')}")

def verify_baseline(path,policy,workflows,artifacts,failures,checks):
    if not path.is_file(): failures.append("BASELINE_FILE_MISSING"); return "BLOCKED"
    raw=path.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    env_name=policy.get("baseline_approval_env"); pin=os.environ.get(env_name,"") if isinstance(env_name,str) else ""
    if not pin: failures.append("BASELINE_EXTERNAL_OWNER_PIN_MISSING"); pin_status="BLOCKED"
    elif not HEX.fullmatch(pin): failures.append("BASELINE_EXTERNAL_OWNER_PIN_INVALID"); pin_status="FAIL"
    elif pin!=digest: failures.append("BASELINE_EXTERNAL_OWNER_PIN_MISMATCH"); pin_status="FAIL"
    else: checks.append({"check":"baseline_external_owner_pin","status":"PASS","sha256":digest}); pin_status="PASS"
    try: baseline=json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError,json.JSONDecodeError): failures.append("BASELINE_JSON_INVALID"); return "FAIL"
    if baseline.get("status")!="OWNER_APPROVED":
        failures.append("BASELINE_NOT_OWNER_APPROVED"); return "FAIL" if pin_status=="FAIL" else "BLOCKED"
    approval=baseline.get("approval")
    if (not isinstance(approval,dict) or not all(isinstance(approval.get(key),str) and approval[key].strip()
        for key in ("approved_by","approved_at","approval_reference")) or not aware_timestamp(approval.get("approved_at"))):
        failures.append("BASELINE_APPROVAL_RECORD_INVALID"); return "FAIL" if pin_status=="FAIL" else "BLOCKED"
    if pin_status!="PASS": return pin_status
    expected_workflows=baseline.get("expected_workflow_sha256"); expected_artifacts=baseline.get("expected_artifact_sha256")
    if not isinstance(expected_workflows,dict) or set(expected_workflows)!=set(workflows):
        failures.append("BASELINE_WORKFLOW_INVENTORY_MISMATCH"); return "FAIL"
    if not isinstance(expected_artifacts,dict) or set(expected_artifacts)!=set(artifacts):
        failures.append("BASELINE_ARTIFACT_INVENTORY_MISMATCH"); return "FAIL"
    for kind,expected,actual in (("workflow",expected_workflows,workflows),("artifact",expected_artifacts,artifacts)):
        for name,value in expected.items():
            if not isinstance(value,str) or not HEX.fullmatch(value): failures.append(f"BASELINE_HASH_INVALID:{name}")
            elif actual.get(name)!=value: failures.append(f"BASELINE_HASH_MISMATCH:{kind}:{name}")
    if any(item.startswith("BASELINE_HASH_") for item in failures): return "FAIL"
    checks.append({"check":"approved_baseline_content","status":"PASS","sha256":digest})
    return "PASS"

def evaluate(root=None):
    global ROOT,POLICY_PATH
    if root is not None: ROOT=Path(root).resolve(); POLICY_PATH=ROOT/".github"/"ssdf-policy.json"
    failures=[]; checks=[]
    if not POLICY_PATH.is_file(): return {"result":"FAIL","failures":["POLICY_FILE_MISSING"],"checks":[]},1
    try: policy=json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError): return {"result":"FAIL","failures":["POLICY_JSON_INVALID"],"checks":[]},1
    try: head=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True,stderr=subprocess.PIPE).strip()
    except (subprocess.CalledProcessError,FileNotFoundError): head="unknown"; failures.append("FULL_COMMIT_SHA_UNAVAILABLE")
    if not re.fullmatch(r"[0-9a-f]{40}",head): failures.append("FULL_COMMIT_SHA_INVALID")
    required=policy.get("required_workflows")
    if not isinstance(required,list) or not required: failures.append("REQUIRED_WORKFLOW_POLICY_INVALID"); required=[]
    workflows={}
    for relative in required:
        if not isinstance(relative,str) or not relative.startswith(".github/workflows/") or ".." in Path(relative).parts:
            failures.append(f"REQUIRED_WORKFLOW_PATH_UNSAFE:{relative}"); continue
        path=ROOT/relative
        if not path.is_file(): failures.append(f"REQUIRED_WORKFLOW_MISSING:{relative}"); continue
        workflows[relative]=hashlib.sha256(path.read_bytes()).hexdigest()
        checks.append({"check":"required_workflow_sha256","status":"CALCULATED_NOT_TRUSTED","path":relative,"sha256":workflows[relative]})
    workflow_dir=ROOT/".github"/"workflows"
    if not workflow_dir.is_dir(): failures.append("WORKFLOW_DIRECTORY_MISSING")
    else:
        for path in list(workflow_dir.glob("*.yml"))+list(workflow_dir.glob("*.yaml")):
            content=path.read_text(encoding="utf-8"); relative=path.relative_to(ROOT).as_posix()
            if re.search(r"(?im)^\s*continue-on-error\s*:\s*true\s*(?:#.*)?$",content): failures.append("CONTINUE_ON_ERROR_BYPASS:"+relative)
            if re.search(r"(?m)\|\|\s*(?:true|:)(?:\s|$)",content): failures.append("SHELL_SUCCESS_BYPASS:"+relative)
            if re.search(r"(?im)^\s*uses\s*:\s*actions/checkout(?:@|\s|$)",content): failures.append("EXTERNAL_CHECKOUT_ACTION:"+relative)
    paths={}
    for key in ("mapping_path","checklist_path","classification_path","baseline_path"):
        value=policy.get(key)
        if not isinstance(value,str) or not value or Path(value).is_absolute() or ".." in Path(value).parts:
            failures.append(f"POLICY_PATH_INVALID:{key}"); paths[key]=ROOT/"__invalid__"
        else: paths[key]=ROOT/value
    artifacts={}
    for key in ("mapping_path","checklist_path","classification_path"):
        path=paths[key]
        if path.is_file():
            name=path.relative_to(ROOT).as_posix(); artifacts[name]=hashlib.sha256(path.read_bytes()).hexdigest()
            checks.append({"check":"compliance_artifact_sha256","status":"CALCULATED_NOT_TRUSTED","path":name,"sha256":artifacts[name]})
        else: failures.append(f"COMPLIANCE_FILE_MISSING:{key}")
    checklist=registry(paths["checklist_path"],"status","CHECKLIST",failures)
    classification=registry(paths["classification_path"],"classification","CLASSIFICATION",failures)
    mapping=registry(paths["mapping_path"],"implementation_status","MAPPING",failures)
    cross_check(checklist,classification,mapping,failures)
    count=policy.get("required_task_count")
    if not isinstance(count,int) or count<=0: failures.append("REQUIRED_TASK_COUNT_INVALID")
    elif len(checklist)!=count: failures.append(f"TASK_CHECKLIST_COUNT_INVALID:{len(checklist)}_expected_{count}")
    for task_id,task in checklist.items():
        status=task.get("status")
        if status not in STATUSES: failures.append(f"TASK_STATUS_INVALID:{task_id}:{status}")
        elif status=="FAIL": failures.append(f"TASK_EXPLICIT_FAIL:{task_id}")
        elif status=="PASS": validate_pass_evidence(task,failures)
        else: failures.append(f"TASK_NOT_PASS:{task_id}:{status}")
    baseline=verify_baseline(paths["baseline_path"],policy,workflows,artifacts,failures,checks)
    explicit=any(item.startswith("TASK_EXPLICIT_FAIL:") for item in failures)
    integrity=any(item.startswith(("BASELINE_HASH_MISMATCH","BASELINE_EXTERNAL_OWNER_PIN_MISMATCH","BASELINE_EXTERNAL_OWNER_PIN_INVALID","TASK_PASS_EVIDENCE_HASH_MISMATCH")) for item in failures)
    hard=("POLICY_","FULL_COMMIT_SHA_","REQUIRED_WORKFLOW_POLICY_INVALID","REQUIRED_WORKFLOW_PATH_UNSAFE","REQUIRED_WORKFLOW_MISSING","WORKFLOW_DIRECTORY_MISSING","CONTINUE_ON_ERROR_BYPASS","SHELL_SUCCESS_BYPASS","EXTERNAL_CHECKOUT_ACTION","COMPLIANCE_FILE_MISSING","TASK_REGISTRY_ID_SET_MISMATCH","TASK_CLASSIFICATION_STATUS_MISMATCH","TASK_STATUS_INVALID","TASK_CHECKLIST_COUNT_INVALID","TASK_PASS_","MAPPING_IMPLEMENTATION_STATUS_INVALID","MAPPING_FILE_MISSING","CLASSIFICATION_FILE_MISSING","CHECKLIST_FILE_MISSING","MAPPING_TASKS_MISSING","CLASSIFICATION_TASKS_MISSING","CHECKLIST_TASKS_MISSING","MAPPING_TASK_IDS_DUPLICATE","CLASSIFICATION_TASK_IDS_DUPLICATE","CHECKLIST_TASK_IDS_DUPLICATE","BASELINE_JSON_INVALID","BASELINE_WORKFLOW_INVENTORY_MISMATCH","BASELINE_ARTIFACT_INVENTORY_MISMATCH","BASELINE_HASH_INVALID")
    structural=any(item.startswith(hard) for item in failures)
    if explicit or integrity or structural or baseline=="FAIL": result,code="FAIL",1
    elif failures or baseline=="BLOCKED": result,code="BLOCKED",2
    else: result,code="PASS",0
    event={"schema":"scar-compatible-event/v1","event_type":"SSDF_POLICY_WATCHDOG","policy_version":policy.get("policy_version"),
      "who":os.environ.get("GITHUB_ACTOR","local-operator"),"what":"evaluate_ssdf_enforcement",
      "when":datetime.now().astimezone().isoformat(),"where":os.environ.get("GITHUB_REPOSITORY","local")+"@"+head,
      "why":"fail-closed SSDF 1.1 enforcement","how":"scripts/ssdf_watchdog.py",
      "authorization":"read-only CI evaluation; no mutation authority","memory_loaded":False,
      "network_accessed":bool(os.environ.get("GITHUB_ACTIONS")),"files_changed":[],"result":result,
      "workflow_sha256_calculated":workflows,"compliance_artifact_sha256_calculated":artifacts,
      "baseline_status":baseline,"checks":checks,"failures":failures}
    canonical=json.dumps(event,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    event["event_hash"]="sha256:"+hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return event,code

def main():
    event,code=evaluate()
    print("SSDF_POLICY_VERSION="+str(event.get("policy_version","UNKNOWN")))
    print("SSDF_WATCHDOG_RESULT="+event["result"])
    print(json.dumps(event,sort_keys=True,separators=(",",":"),ensure_ascii=False))
    for failure in event.get("failures",[]): print("SSDF_FAILURE="+failure,file=sys.stderr)
    return code

if __name__=="__main__": raise SystemExit(main())
