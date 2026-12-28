"""One user-requested, aggregate-only export. No automated retries or browser trigger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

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
        sys.exit(0 if result["sent"] else 1)
