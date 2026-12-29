"""Offline Track 05 reward. Open once per isolated training or evaluation process."""

from copy import deepcopy
from pathlib import Path

from heirloom.corrections import require
from heirloom.learning_cases import env_for
from heirloom.trials import Case
from tools.audit_arena import invoke
from tools.audit_search import offline_metric
from tools.audit_trials import exact, verify_episode


def open_reward(sdk: Path):
    """Install process-wide offline guards before loading the local ALK adapter."""
    matches = offline_metric(sdk)
    from fi.alk.simulate import ToolMockEnvironment

    def score(case: Case, actions: list):
        """Replay one complete record. Protocol losses earn zero, broken records raise."""
        require(type(actions) is list and 1 <= len(actions) <= 8, "Invalid action count")
        record = deepcopy(actions)
        env = env_for(case)
        adapter = ToolMockEnvironment({
            "reset": lambda args, context: {"result": env.reset(**args)},
            "step": lambda args, context: env.step(args["move"]),
        })
        adapter.reset()
        state = invoke(adapter, "reset", dict(level=case.level, seed=case.seed))
        require(state["level"] == case.level and state["seed"] == case.seed, "Wrong exercise")
        events = []
        for action in record:
            require(not state["done"], "Action after terminal")
            move = deepcopy(action)
            after, reward, done, _ = invoke(adapter, "step", dict(move=move))
            require(exact(move, action), "Action changed in transport")
            events.append(dict(state=state, action=action, next=after, reward=reward, done=done))
            state = after
        require(state["done"], "Incomplete episode")
        require(exact(record, actions), "Action record changed during replay")
        passed = verify_episode(events, matches)
        result = state["result"]
        require(passed is result["passed"], "Disagreeing independent verdict")
        score.comparisons += 1
        return dict(passed=result["passed"], reward=int(result["reward"]),
                    correct=result["optimal"], chosen=result["chosen"], reason=result["reason"])

    score.comparisons = 0
    return score
