"""Interactive skill discovery. All programs are fitted server-side."""
from functools import lru_cache

from . import dispatch, dispatch_rank as model, succession, synthesis
from .discovery_data import identity, observations


@lru_cache(maxsize=len(succession.TRIAL))
def _base(route):
    world = model.manifest(route)
    return dispatch.project(world, dispatch.initial(world), None)['travel']


def trials(program):
    """Start a new autonomous planner per route, with no historical prefix."""
    synthesis.validate(program)
    results = []
    for route in succession.TRIAL:
        world = model.manifest(route)
        before = _base(route)
        after = dispatch.project(world, dispatch.initial(world), program)
        results.append(dict(route=route, before=before, after=after['travel'],
                            delta=round(after['travel']-before, 1), switches=after['changes']))
    return results
