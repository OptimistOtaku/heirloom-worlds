"""Read-only world projection. Only the selected route crosses the loopback API."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import zlib

DATA = Path(__file__).resolve().parents[1]/"data"


@lru_cache(maxsize=1)
def archive():
    content = (DATA/"city.json").read_bytes()
    index = json.loads(content)
    payload = (DATA/"city.bin").read_bytes()
    receipt = json.loads((DATA/"search_receipt.json").read_bytes())
    if (index["format"] != 1 or len(index["routes"]) != 3052
            or index["planner"] != receipt["predictions_sha256"]
            or sha256(payload).hexdigest() != index["sha256"]):
        raise ValueError("City evidence mismatch")
    offsets, entries = [0], []
    for station,date,count,length in index["routes"]:
        entries.append([station,date,count])
        offsets.append(offsets[-1]+length)
    if offsets[-1] != len(payload):
        raise ValueError("Truncated city archive")
    return dict(version=sha256(content).hexdigest()[:16],routes=entries),offsets,payload


def catalog():
    return archive()[0]


def replay(number):
    meta, offsets, payload = archive()
    if type(number) is not int or not 0 <= number < len(meta["routes"]):
        raise ValueError("Unknown route")
    rows = json.loads(zlib.decompress(payload[offsets[number]:offsets[number+1]]))
    if len(rows) != meta["routes"][number][2]:
        raise ValueError("Invalid stop count")
    return dict(version=meta["version"],number=number,rows=rows)
