"""Fresh CPU recipient. Input is one program over stdin, never a teaching session."""
import json
from pathlib import Path
import sys


def examine(program):
    from heirloom import dispatch, dispatch_rank, synthesis
    from heirloom.expert_protocol import panel, facts, cue
    synthesis.validate(program)
    out = []
    for kind, case in panel(program):
        world = dispatch_rank.manifest(case.route)
        lane = dispatch.initial(world)
        lane['visited'] = list(case.prefix)

        def choose(rule):
            lane['rule'] = rule
            dispatch.plan(world, lane)
            return lane['target']

        base = choose(None)
        inherited = choose(program)
        pair = facts(case)
        index = synthesis.vote(program, pair)
        # A tie or missing observation defers to the original planner.
        assert_choice = case.rows[index if index is not None else 0]['code']
        dispatch.check(inherited == assert_choice and base == case.rows[0]['code'])
        # Remove a required operand. Never replace it with an invented value.
        for option in pair:
            option[cue(program)] = None
        withdrawn = synthesis.vote(program, pair)
        restored = choose(None)
        dispatch.check(withdrawn is None and restored == base)
        out.append(dict(route=case.route, step=len(case.prefix), kind=kind, base=base,
                        prediction=inherited, options=[r['code'] for r in case.rows],
                        withdrawn=withdrawn, restored=restored))
    return out


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    print(json.dumps(examine(json.load(sys.stdin)), allow_nan=False))
