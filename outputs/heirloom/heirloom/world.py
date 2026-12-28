"""Read-only evidence for the full Amazon study. Raw observations stay server-side."""
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import threading

from .skill import Planner

DATA = Path(__file__).resolve().parents[1]/"data"


@lru_cache(maxsize=8)
def load(name):
    return json.loads((DATA/name).read_bytes())


def packet():
    return load("skill.json")


def public_report(run):
    report = load(run)
    if report["version"] != packet()["version"]:
        raise ValueError("Evaluation and model revisions differ")
    examples = [{k:v for k,v in case.items() if k not in ("observation","winner")}
                for case in report["cases"]]
    return {**report, "cases":examples}


def local_paths():
    work = DATA.parents[2] / "work"
    return work/"fi-local", work/"amazon-full"/"predictions.tsv"


def local_available():
    sdk, tsv = local_paths()
    return (sdk/"fi").is_dir() and tsv.is_file()


_audit_lock = threading.Lock()


def rerun_audit(approval):
    if approval != packet()["version"] or not local_available():
        raise ValueError("Requires approval, the isolated evaluation SDK and the full prediction file.")
    if not _audit_lock.acquire(blocking=False):
        raise ValueError("An evaluation is already running.")
    sdk, tsv = local_paths()
    try:
        run = subprocess.run([sys.executable,"-I","-S","-B","tools/evaluate_local.py",
                              "--sdk",str(sdk),"--predictions",str(tsv)],
                             cwd=DATA.parent, capture_output=True, text=True, timeout=240)
        if run.returncode:
            raise ValueError("The local evaluation failed. Check the offline SDK and prediction file.")
        fresh = json.loads(run.stdout)
        if fresh != load("fi_receipt.json"):
            raise ValueError("Local evaluation differs from the saved audit. Review the data and SDK versions.")
        return fresh
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError) as err:
        raise ValueError("Could not verify the local SDK output.") from err
    finally:
        _audit_lock.release()


def verified_audit():
    receipt = DATA/"fi_receipt.json"
    if not receipt.exists():
        return None
    proof = load(receipt.name)
    report = load("full_report.json")
    checks = [proof["scope"] == "full_holdout",
              proof["report_sha256"] == hashlib.sha256((DATA/"full_report.json").read_bytes()).hexdigest(),
              proof["predictions_sha256"] == report["predictions_sha256"]]
    checks.extend(proof["counts"][name]==report["totals"][name]
                  for name in ("decisions","baseline","inherited","gains","losses","wave1","zone_first"))
    if not all(checks):
        raise ValueError("Future AGI receipt is stale. Re-run the independent audit.")
    return {"name":f'Agent Learning Kit {proof["agent_learning_kit"]}',
            "checks":len(checks),"passed":sum(checks),"runnable":local_available(),
            "message":f'Equals independently scored four policies for {report["totals"]["decisions"]:,} '
                      'holdout decisions offline. The checks verify input identity and matching totals.'}


def train():
    files = load("inputs.json")
    audit = load("partition_audit.json")
    return dict(packet={k:v for k,v in packet().items() if k!="model_text"},
                training=public_report("full_training.json"), holdout=audit["eval"]["routes"],
                hashes={k:v["sha256"] for k,v in files.items()},fi_local=verified_audit(),
                credit="2021 Amazon Last Mile Routing Research Challenge Dataset. "
                       "Copyright Amazon.com, Inc. or its affiliates. Adapted under CC BY-NC 4.0.")


def transfer(approval):
    if approval != packet()["version"]:
        raise ValueError("Review the current skill before transfer.")
    # Independent pure-Python interpreter. It receives candidate feature rows only.
    agent = Planner(json.loads(json.dumps(packet())))
    result = public_report("full_report.json")
    examples = load("full_report.json")["cases"]
    for case in examples:
        if agent.choose(case["observation"]) != case["winner"]:
            raise ValueError("Native and portable rankings disagree on a replay.")
    cohort = load("zone_check.json")
    if (cohort["version"] != approval or cohort["predictions_sha256"] != result["predictions_sha256"]
            or cohort["counts"]["decisions"] != result["totals"]["decisions"]):
        raise ValueError("The within-zone comparison must be regenerated.")
    return {**result,"live_checks":len(examples),"zone_check":cohort["counts"],
            "receipt":load("fi_receipt.json") if verified_audit() else None}


def trace(report,branch):
    """Keep the cloud trace small. Chunked counts avoid per-route timing or identity."""
    if branch not in ("baseline","inherited"):
        raise ValueError("Unknown scoring branch.")
    events = []
    routes = report["routes"]
    for start in range(0,len(routes),128):
        part = routes[start:start+128]
        events.append(dict(kind="route_batch",decisions=sum(r["decisions"] for r in part),
                           matches=sum(r[branch] for r in part)))
    t = report["totals"]
    return dict(branch=branch,metrics=dict(decisions=t["decisions"],matches=t[branch],
                trees=packet()["trees"] if branch=="inherited" else 0,
                candidates=packet()["candidates"] if branch=="inherited" else 1),
                events=events)
