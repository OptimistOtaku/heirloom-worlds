"""Keep only the destinations changed by the frozen, audited correction bundle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def compile_switches(source):
    raw = source.read_bytes()
    receipt = json.loads((DATA / "lesson_receipt.json").read_bytes())
    if sha256(raw).hexdigest() != receipt["predictions_sha256"]:
        raise ValueError("Expected the audited lesson predictions.")
    header, *rows = raw.splitlines()
    if header != b"actual\tbase\tinherited\trevoked" or len(rows) != receipt["counts"]["decisions"]:
        raise ValueError("Unexpected lesson rows.")
    result = bytearray()
    for line in rows:
        _, base, after, revoked = line.split(b"\t")
        if base != revoked:
            raise ValueError("The source did not restore its original proposal.")
        if base != after:
            result.extend(after)
    if len(result) != 2 * receipt["counts"]["changed"]:
        raise ValueError("Invalid destination count.")
    return bytes(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the audited lessons.tsv")
    codes = compile_switches(parser.parse_args().source)
    (DATA / "parallel.bin").write_bytes(codes)
    print(len(codes) // 2, "changed departures,", len(codes), "bytes")
