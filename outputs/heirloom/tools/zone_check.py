"""Within-zone comparison of the original and learned policies on the recorded prefixes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from audit_full import DEFAULT_ROOT, PROJECT


def compare(root):
    report = json.loads((PROJECT/"data/full_report.json").read_bytes())
    path = root/"predictions.tsv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != report["predictions_sha256"]:
        raise ValueError("Predictions do not match the frozen report")
    folder = root/"eval"
    # These are descriptive diagnostics after scoring. Membership uses the two
    # proposals and current zone, never whether the next recorded stop was correct.
    routes = json.loads((folder/"route_data.json").read_bytes())
    labels = json.loads((folder/"actual_sequences.json").read_bytes())
    counts = dict(decisions=0, same_zone_disagreements=0, skill_only=0,
                  original_only=0, neither=0, routes_with_disagreements=0)
    with path.open(encoding="ascii") as f:
        predictions = csv.DictReader(f,delimiter="\t")
        for summary in report["routes"]:
            key = summary["id"]
            stops = routes[key]["stops"]
            order = labels[key]["actual"]
            keys = sorted(order,key=order.get)
            seen = False
            score = dict(baseline=0, zone_first=0, wave1=0, inherited=0)
            for current, actual in zip(keys,keys[1:]):
                row = next(predictions)
                if row["actual"] != actual:
                    raise ValueError("Visit history does not match")
                counts["decisions"] += 1
                for name in score:
                    if order[row[name]] <= order[current]:
                        raise ValueError("Already visited candidate")
                    score[name] += int(row[name]==actual)
                original, learned = row["wave1"],row["inherited"]
                z = stops[current].get("zone_id")
                if (isinstance(z,str) and z and original != learned
                    and stops[original].get("zone_id")==z and stops[learned].get("zone_id")==z):
                    seen = True
                    counts["same_zone_disagreements"] += 1
                    counts["skill_only" if learned==actual else
                           "original_only" if original==actual else "neither"] += 1
            if any(v!=summary[k] for k,v in score.items()):
                raise ValueError("Incorrect route subtotal")
            counts["routes_with_disagreements"] += int(seen)
        if next(predictions,None) is not None:
            raise ValueError("Unexpected rows at end of predictions")
    return {"version":report["version"],"counts":counts,
            "predictions_sha256":report["predictions_sha256"]}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=DEFAULT_ROOT)
    result=compare(cli.parse_args().root)
    content=json.dumps(result,indent=2)
    (PROJECT/"data/zone_check.json").write_text(content+"\n",encoding="utf8",newline="\n")
    print(content)
