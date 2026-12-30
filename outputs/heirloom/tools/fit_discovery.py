"""Fit only the seven teaching routes. Commit the packet before opening the screen."""
import argparse
import json
from pathlib import Path
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from heirloom import city, dispatch_rank, succession, synthesis
from heirloom.discovery_data import recorded, observations, identity
from heirloom.world import DATA, packet


def fit():
    samples = []
    total = 0
    for case, actual in recorded(succession.TEACH):
        total += 1
        for index, row in enumerate(case.rows):
            if row['code'] == actual:
                samples.append((observations(case.rows), index))
    program = synthesis.fit(samples)[0]
    return dict(protocol='discover/1', id=identity(program), program=program,
                model=packet()['version'], archive=city.catalog()['version'],
                manifest=dispatch_rank.DIGEST, routes=list(succession.TEACH),
                pairs=len(samples), skipped=total-len(samples))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = fit()
    raw = (json.dumps(result, indent=2, allow_nan=False)+'\n').encode('ascii')
    target = DATA/'discovery_skill.json'
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('Frozen discovery fit differs')
    else:
        with target.open('xb') as f:
            f.write(raw)
    print(result)
    print(synthesis.describe(result['program']))
