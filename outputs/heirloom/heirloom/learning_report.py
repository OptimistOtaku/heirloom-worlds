"""Present only checked aggregates to the client. Never include private draw IDs."""
from functools import lru_cache
from hashlib import sha256
import json

from .arena import DATA, read
from .corrections import require
from .trial_proof import fingerprint
from .trials import ROUNDS


def checked_report(path):
    packet = json.loads(path.read_bytes())
    require(packet["version"] == fingerprint({k:v for k,v in packet.items() if k != "version"}),
            "Learning receipt changed")
    return packet


@lru_cache(maxsize=1)
def learning():
    from tools.pack_training import SOURCE
    from tools.adapter_artifacts import ADAPTERS, load_adapters
    from tools.evaluate_adapters import check_dev, summarize, TEST, LOCK

    raw = (DATA / "training_preferences.json").read_bytes()
    require(sha256(raw).hexdigest() == SOURCE, "Training manifest changed")
    study = json.loads(raw)
    summary = dict(grades=study["episodes"], contrasts=len(study["pairs"]),
                   cases=study["draws"]*ROUNDS, failures=study["failed_runs"],
                   fit_draws=study["draws"], sdk="0.3.8", test=None, guest=None)
    if not (ADAPTERS / "test.json").exists():
        return summary
    policies, hashes = load_adapters()
    dev = checked_report(ADAPTERS / "dev.json")
    check_dev(dev, hashes)
    report = checked_report(ADAPTERS / "test.json")
    lock = json.loads(LOCK.read_bytes())
    exams = report["exams"]
    require(lock == report["freeze"] and lock["dev"] == dev["version"]
            and lock["draws"] == [e["draw"] for e in exams] and len(set(lock["draws"])) == TEST
            and report["phase"] == "test" and report["sdk"] == summary["sdk"]
            and report["sources"] == dev["sources"] and report["artifacts"] == hashes
            and len(exams) == TEST and report["grades"] == len(policies)*ROUNDS*TEST,
            "Exam does not match the freeze")
    totals = {key:summarize(exams,key) for key in policies}
    require(totals == report["totals"], "Inconsistent learning scores")
    first = {key:sum(r["passed"] for r in exams[0]["runs"][key]) for key in policies}
    summary["test"] = dict(totals=totals, grades=report["grades"], first=first,
                           observations=report["observations"])
    overlap = (ADAPTERS / "overlap.json").read_bytes()
    require(sha256(overlap).hexdigest() ==
            "424759abc2baec6047b5fa3d0bc0b6119a7486944f37a4c420ed139ab48048de",
            "Recheck the public table overlap report")
    coverage = json.loads(overlap)
    require(coverage.pop("test") == report["version"], "Overlap belongs to a different exam")
    summary["test"]["coverage"] = coverage
    if (ADAPTERS / "guest.json").exists():
        guest = checked_report(ADAPTERS / "guest.json")
        require(guest["test"] == report["version"] and guest["draw"] == exams[0]["draw"]
                and guest["grades"] == len(guest["records"]) == ROUNDS
                and guest["correct"] == sum(r["passed"] for r in guest["records"]),
                "Unpaired guest result")
        summary["guest"] = dict(correct=guest["correct"], grades=guest["grades"])
    return summary
