"""Fit the same eight action features directly, for comparison with both adapters."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.action_policy import ATOMS
from heirloom.arena import DATA
from tools.pack_training import SOURCE


def main():
    import numpy as np
    import scipy
    from scipy.optimize import linprog
    payload = (DATA / "training_preferences.json").read_bytes()
    if sha256(payload).hexdigest() != SOURCE:
        raise ValueError("Training evidence changed")
    evidence = json.loads(payload)
    if evidence["atoms"] != list(ATOMS):
        raise ValueError("Vocabulary changed")
    differences = np.array([row for row, _ in evidence["pairs"]], dtype=float)
    unit = differences / np.linalg.norm(differences, axis=1)[:, None]
    # Split each signed coefficient into nonnegative positive/negative parts.
    solution = linprog(np.ones(2*len(ATOMS)), A_ub=np.hstack((-unit, unit)),
                       b_ub=-np.ones(len(unit)), method="highs")
    if not solution.success:
        raise ValueError(solution.message)
    positive, negative = np.split(solution.x, 2)
    weights = positive - negative
    if (unit @ weights).min() < 1 - 1e-6:
        raise ValueError("Unsatisfied training constraints")
    info = dict(method="minimum L1, unit margin on normalized differences",
                scipy=scipy.__version__, evidence=SOURCE, logits=weights.tolist(),
                comparisons=len(unit), min_margin=float((unit @ weights).min()))
    target = DATA / "adapters/linear.json"
    target.parent.mkdir(exist_ok=True)
    with target.open("x", encoding="utf8", newline="\n") as file:
        json.dump(info, file, indent=2)
        file.write("\n")
    print(info)


if __name__ == "__main__":
    main()
