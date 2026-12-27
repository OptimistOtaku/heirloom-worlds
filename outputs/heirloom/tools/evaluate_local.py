"""Run the local Future AGI evaluator in an isolated CLI process."""

import argparse
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise RuntimeError("Network access is disabled for offline evaluation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="Rescore the bundled Amazon sample")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--predictions", type=Path, help="TSV of all held-out next-stop decisions")
    parser.add_argument("--sdk", type=Path, help="Isolated Python installation directory")
    args = parser.parse_args()
    if args.sample and (args.report or args.predictions):
        parser.error("--sample uses only the bundled Amazon data")
    sys.addaudithook(offline)
    os.environ = {k: os.environ[k] for k in ("SystemRoot", "APPDATA", "USERPROFILE", "HOME", "PATH")
                  if k in os.environ}
    os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", LITELLM_TELEMETRY="False",
                      DO_NOT_TRACK="1", PYTHON_DOTENV_DISABLED="1", HF_HUB_OFFLINE="1")
    if args.sdk:
        sys.path[:0] = [str(args.sdk / "imports"), str(args.sdk)]
    sys.path.insert(0, str(ROOT))
    from heirloom.fi_local import evaluate_file, evaluate_sample

    try:
        if args.sample:
            result = evaluate_sample()
        else:
            result = evaluate_file(args.report or ROOT / "data" / "full_report.json", args.predictions)
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as exc:
        parser.error(f"{exc} (see FI_LOCAL.md)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
