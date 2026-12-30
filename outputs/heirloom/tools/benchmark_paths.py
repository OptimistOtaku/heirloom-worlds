"""Blind to recorded order. Rebuild a fixed Amazon panel and emit private plans."""
import argparse
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from struct import unpack

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import compile_dispatch as compiler
from heirloom import dispatch, dispatch_rank as rank

SEED = 13052026
PANEL = tuple(sorted(random.Random(SEED).sample(
    [n for n in range(1, 3053) if n not in compiler.ROUTES], 128)))


def world(record):
    w, raw = record
    w['_index'] = {c: i for i, c in enumerate(w['stops'])}
    n = len(w['stops']) ** 2
    w['_seconds'] = unpack(f'<{n}f', compiler.pack(f'<{n}f', *(i/10 for i in unpack(f'<{n}H', raw))))
    return w


def records(folder):
    # The original reader verifies raw byte counts, digests and route count.
    for row in compiler.sources(folder, PANEL):
        yield compiler.compile_route(*row)


def routes(record):
    w = world(record)
    plans = {}
    for policy in ('nearest', 'base', 'dream'):
        lane = dispatch.initial(w)
        lane['skills'] = policy == 'dream'
        if policy == 'nearest':
            path = lane['visited']
            left = set(w['stops']) - set(path)
            while left:
                nxt = min(left, key=lambda c: (rank.travel(w, path[-1], c), c))
                path.append(nxt)
                left.remove(nxt)
        else:
            path = [w['depot']] + dispatch.project(w, lane, None)['path']
        if set(path) != w['stops'].keys() or len(path) != len(w['stops']):
            raise ValueError('Invalid route')
        plans[policy] = path
    return dict(route=w['route'], plans=plans)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    with args.out.open('x', encoding='ascii') as target, ProcessPoolExecutor(args.workers) as pool:
        for i, result in enumerate(pool.map(routes, records(args.folder)), 1):
            print(json.dumps(result), file=target, flush=True)
            if i % 16 == 0:
                print(i, 'manifests complete', flush=True)
