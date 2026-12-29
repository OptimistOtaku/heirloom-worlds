"""Paired one-departure experiments. The recipient never sees the replay archive."""
from collections import OrderedDict
from functools import lru_cache
from hashlib import sha256
import secrets
import struct
from threading import Lock
from time import monotonic

from . import arena_lab, city, lessons
from .corrections import require
from .world import DATA


def index_cases(study, rules, destinations):
    """Reconstruct the exact audited TSV from city evidence and changed codes."""
    exam = study.exam
    rows = [[] for _ in rules]
    masks = [bytearray(exam.n) for _ in rules]
    digest = sha256(b"actual\tbase\tinherited\trevoked\n")
    labels = ("neutral", "loss", "gain")
    offset = pos = 0
    for route, ((station, _, count), length) in enumerate(
            zip(city.catalog()["routes"], exam.lengths, strict=True)):
        sequence = city.replay(route)["rows"]
        require(count == length + 1 == len(sequence))
        order = {stop[0]: i for i, stop in enumerate(sequence)}
        require(len(order) == count)
        for i, (stop, following) in enumerate(zip(sequence, sequence[1:])):
            row = offset + i
            base, actual = stop[4], following[0]
            require(order[base] > i and (actual == base) == (exam.labels[row] == 1))
            flags, _, eligible = struct.unpack_from("<QHH", exam.observations, row * 12)
            selected = base
            if eligible:
                hits = [k for k, rule in enumerate(rules)
                        if flags & (rule["on"] | rule["off"]) == rule["on"]]
                if hits:
                    selected = destinations[pos:pos+2].decode("ascii")
                    pos += 2
                    require(selected != base and order.get(selected, -1) > i and not stop[6])
                    require((selected == actual) == (exam.labels[row] == 2))
                    case = dict(row=row, route=route, station=station, step=i+1, current=stop[0],
                                base=base, alternative=selected, actual=actual, flags=flags,
                                kind=labels[exam.labels[row]])
                    for k in hits:
                        rows[k].append(case)
                        masks[k][row] = 1
            digest.update(f"{actual}\t{base}\t{selected}\t{base}\n".encode("ascii"))
        offset += length
    require(offset == exam.n and pos == len(destinations) == 2 * study.receipt["counts"]["changed"])
    require(digest.hexdigest() == study.receipt["predictions_sha256"], "Replay does not match the audit.")
    return rows, [bytes(mask) for mask in masks]


class Experiment:
    def __init__(self):
        self.study = s = lessons.study()
        rules = arena_lab.analysis()[0]["rules"]
        cases, self.masks = index_cases(s, rules, (DATA / "parallel.bin").read_bytes())
        self.catalog, self.packets = [], []
        for r, rows in zip(rules, cases, strict=True):
            packet = s.teacher.packet([dict(on=r["on"], off=r["off"])])
            require(packet["version"] == r["version"])
            s.gate(packet)
            self.packets.append(packet)
            # Map the previously mined, cross-route pair to unambiguous archive rows.
            pair = {}
            for kind in ("gain", "loss"):
                source = r["pair"][kind]
                matches = [c for c in rows if all(c[key] == val for key, val in source.items())]
                require(len(matches) == 1 and matches[0]["kind"] == kind)
                pair[kind] = matches[0]
            require(pair["gain"]["route"] != pair["loss"]["route"])
            require((pair["gain"]["flags"] ^ pair["loss"]["flags"]).bit_count() == r["pair"]["distance"])
            stats = r["regression"]
            require(len(rows) == stats["changed"] and
                    sum(c["kind"] == "gain" for c in rows) == stats["gains"] and
                    sum(c["kind"] == "loss" for c in rows) == stats["losses"])
            origin = s.gallery[r["example"]-1]
            self.catalog.append(dict(skill=r["example"], version=r["version"], rows=rows,
                cityVersion=city.catalog()["version"], conditions=r["conditions"], cues=s.teacher.names,
                pair={kind:c["row"] for kind,c in pair.items()}, validation=r["validation"],
                regression=stats, screen=r["screen"], scope=s.teacher.scope,
                source=dict(station=origin["station"], step=origin["step"], current=origin["current"],
                            proposal=origin["proposal"]["code"], recorded=origin["actual"]),
                audit=dict(evaluator=s.receipt["evaluator"], comparisons=s.receipt["comparisons"],
                           sha256=s.receipt["predictions_sha256"], bundle=s.frozen["version"])))

    def inherit(self, k):
        trial, switches = self.study.exam.compare(self.packets[k])
        # Counts alone cannot establish that the successor chose these exact stops.
        require(switches == self.masks[k], "The successor disagreed with the archived rule.")
        expected = self.catalog[k]["regression"]
        require(all(trial["totals"][key] == expected[key]
                    for key in ("gains", "losses", "changed", "decisions")))
        return trial

    def revoke(self, trial):
        restored, choices = self.study.exam.revoke(trial)
        require(not any(choices) and restored["totals"]["revoked"] == trial["totals"]["base"])
        return restored


@lru_cache(maxsize=1)
def experiment():
    return Experiment()


class Sessions:
    """A single approved rule per tab. A new tab always begins with the control."""
    def __init__(self, capacity=32):
        self.lock = Lock()
        self.capacity = capacity
        self.sessions = OrderedDict()

    def _save(self, token, k, revision, phase, trial):
        self.sessions[token] = (monotonic(), k, revision, phase, trial)
        self.sessions.move_to_end(token)
        while len(self.sessions) > self.capacity:
            self.sessions.popitem(last=False)
        return dict(session=token, revision=revision, phase=phase, trial=trial,
                    version=experiment().catalog[k]["version"])

    def open(self, skill):
        require(type(skill) is int and 1 <= skill <= 3, "Choose a skill from 1 to 3.")
        with self.lock:
            k = skill - 1
            record = experiment().catalog[k]
            token = secrets.token_urlsafe(24)
            return {**record, **self._save(token, k, 0, "baseline", None)}

    def change(self, req):
        require(set(req) == {"session", "revision", "action", "approval"})
        token = req["session"]
        with self.lock:
            require(type(token) is str and token in self.sessions, "Session expired. Reload the comparison.")
            start, k, rev, phase, trial = self.sessions[token]
            require(monotonic() - start < 1800 and type(req["revision"]) is int
                    and req["revision"] == rev, "This comparison changed or expired. Reload to retry.")
            run = experiment()
            require(req["approval"] == run.packets[k]["version"], "Skill version changed.")
            if req["action"] == "inherit" and phase in ("baseline", "revoked"):
                result = run.inherit(k)
                phase = "inherited"
            elif req["action"] == "revoke" and phase == "inherited":
                result = run.revoke(trial)
                phase = "revoked"
            else:
                raise ValueError("This transition is unavailable.")
            return self._save(token, k, rev+1, phase, result)


lab = Sessions()
