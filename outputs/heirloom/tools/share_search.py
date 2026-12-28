"""One user-requested, aggregate-only export. No automated retries or browser trigger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import re

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from heirloom import observe

FIELDS = ("decisions","base","expanded","missing","recovered","rescued",
          "asked","asked_errors","auto_matches","gains","losses")


def trace():
    raw = (PROJECT/"data/search.json").read_bytes()
    receipt = json.loads((PROJECT/"data/search_receipt.json").read_bytes())
    totals = json.loads(raw)["totals"]
    if (sha256(raw).hexdigest()!=receipt["search_sha256"] or
            any(receipt["counts"][k]!=totals[k] for k in (*FIELDS,"proposal"))):
        raise ValueError("Regenerate and verify the search evidence before exporting")
    counts = {k:totals[k] for k in FIELDS}
    counts["matches"] = totals["proposal"]
    return dict(branch="adaptive_search",metrics=counts,events=[])


def save_acceptance(result):
    """Retain the actual HTTP acknowledgement locally, separately from project data."""
    if result.get("sent") is not True or not re.fullmatch("[0-9a-f]{32}",result.get("trace_id","")):
        raise ValueError("Missing accepted trace ID")
    folder = PROJECT.parents[1]/"work"/"future-agi"
    folder.mkdir(exist_ok=True,parents=True)
    receipt = dict(trace_id=result["trace_id"],branch="adaptive_search",sent=True,
                   report_sha256=sha256((PROJECT/"data/search.json").read_bytes()).hexdigest())
    (folder/"search-accepted.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--send-once",action="store_true",help="Explicitly publish one aggregate trace")
    args = cli.parse_args()
    item = trace()
    if not args.send_once:
        print(json.dumps(item,indent=2))
    else:
        result = observe.publish(item)
        print(json.dumps(result))
        if result["sent"]:
            try:
                save_acceptance(result)
            except (OSError,ValueError):
                print("Accepted, but could not save the local receipt. Do not resend.",file=sys.stderr)
        sys.exit(0 if result["sent"] else 1)
