"""Pure task-state rules. Persistence is GitHub expected-head CAS, not this module."""
import copy
import re
from datetime import datetime, timedelta, timezone

ROLES = {"A", "B", "C", "D", "E"}
STATES = {"READY", "RUNNING", "WAITING", "BLOCKED", "DONE", "FAILED"}
ID = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,79}$")

def stamp(t):
    if t.tzinfo is None: raise ValueError("UTC offset required")
    return t.astimezone(timezone.utc).isoformat()

def validate(board):
    if board.get("schema") != 1 or type(board.get("revision")) is not int:
        raise ValueError("invalid schema/revision")
    tasks = board.get("tasks", {})
    if not isinstance(tasks, dict): raise ValueError("invalid task map")
    for key, task in tasks.items():
        if not ID.fullmatch(key) or task.get("role") not in ROLES or task.get("status") not in STATES:
            raise ValueError("invalid task")
        deps = task.get("depends_on", [])
        if len(set(deps)) != len(deps) or any(d not in tasks or d == key for d in deps):
            raise ValueError("invalid dependencies")
        if (task["status"] == "RUNNING") != bool(task.get("lease")):
            raise ValueError("inconsistent lease")
        if task["status"] == "DONE" and not task.get("evidence"):
            raise ValueError("missing completion evidence")
    def visit(k, path):
        if k in path: raise ValueError("dependency cycle")
        for d in tasks[k].get("depends_on", []): visit(d, path | {k})
    for k in tasks: visit(k, set())
    return board

def claim(board, key, role, token, now, seconds=240):
    validate(board)
    if not token or not 1 <= seconds <= 600: raise ValueError("invalid lease")
    out = copy.deepcopy(board)
    task = out["tasks"][key]
    if task["role"] != role or task["status"] != "READY":
        raise ValueError("not eligible; expired leases require reconciliation")
    if any(out["tasks"][d]["status"] != "DONE" for d in task.get("depends_on", [])):
        raise ValueError("dependency incomplete")
    resources = set(task.get("exclusive", []))
    if any(t["status"] == "RUNNING" and resources.intersection(t.get("exclusive", []))
           for t in out["tasks"].values()): raise ValueError("resource conflict")
    task.update(status="RUNNING", lease={"owner": role, "token": token,
                "expires": stamp(now + timedelta(seconds=seconds))})
    out["revision"] += 1
    return validate(out)

def finish(board, key, role, token, now, status, evidence, blocker=None):
    validate(board)
    out = copy.deepcopy(board); t = out["tasks"][key]; l = t.get("lease")
    if not l or l["owner"] != role or l["token"] != token or now >= datetime.fromisoformat(l["expires"]):
        raise ValueError("lease invalid or expired")
    if status not in {"DONE","WAITING","BLOCKED","FAILED"} or not evidence:
        raise ValueError("evidence and terminal/paused state required")
    if status in {"WAITING","BLOCKED","FAILED"} and not blocker:
        raise ValueError("reason required")
    t.update(status=status, evidence=evidence, blocker=blocker, lease=None)
    out["revision"] += 1
    return validate(out)

def reconcile(board, key, now, evidence, external_work_clear):
    validate(board)
    out=copy.deepcopy(board); t=out["tasks"][key]; l=t.get("lease")
    if not l or now < datetime.fromisoformat(l["expires"]) or not evidence or external_work_clear is not True:
        raise ValueError("cannot recover without verified external reconciliation")
    t.update(status="READY", lease=None, recovery=evidence)
    out["revision"] += 1
    return validate(out)

def metrics(events):
    """Deduplicate by immutable run ID, never treat skipped or missing runs as productive."""
    byid={}
    for e in events:
        k=e["run_id"]
        if k in byid and byid[k]!=e: raise ValueError("conflicting duplicate run")
        byid[k]=e
    rows=list(byid.values())
    eligible=[e for e in rows if e.get("eligible") is True]
    productive=[e for e in eligible if e.get("outcome")=="DELIVERED" and e.get("evidence")]
    visible=[e for e in productive if e.get("product_visible") is True]
    return {"recorded":len(rows),"eligible":len(eligible),"productive":len(productive),
            "productive_rate":len(productive)/len(eligible) if eligible else None,
            "visible_rate":len(visible)/len(productive) if productive else None,
            "blocked":sum(e.get("outcome")=="BLOCKED" for e in rows)}

def resume(board, key, role, evidence, external_work_clear):
    """Resume only a resolved waiting/blocked task, without stealing active work."""
    validate(board)
    out=copy.deepcopy(board);t=out["tasks"][key]
    if t["role"]!=role or t["status"] not in {"WAITING","BLOCKED"} or t.get("lease"):
        raise ValueError("not a resumable task")
    if external_work_clear is not True or not evidence:
        raise ValueError("verified resolution required")
    t.update(status="READY", recovery=evidence, blocker=None)
    out["revision"]+=1
    return validate(out)
