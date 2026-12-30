"""Readback must match the stored identity and the entire exported tree."""
import unittest
from copy import deepcopy
import json

from tools.verify_handover import handover_trace as trace, verify


class Readback(unittest.TestCase):
    def setUp(self):
        self.key = '1' * 32
        study = json.loads(trace.STUDY.read_text(encoding='utf8').removeprefix('export default '))
        groups = {None: []}
        for name, parent, _ in trace.phases(study):
            groups[name] = []
            groups[parent].append(dict(observation_span=dict(name=name), children=groups[name]))
        self.rows = dict(trace=dict(id=self.key, name=trace.NAME), observation_spans=groups[None])

    def test_tree(self):
        self.assertEqual(verify(self.rows, self.key), dict(verified=True, spans=15, parent_links=14))

    def test_rejects_wrong_trace_or_wrong_parent_or_duplicate_or_missing(self):
        with self.assertRaises(ValueError):
            verify(self.rows, '2'*32)
        for kind in ('move', 'duplicate', 'missing'):
            copy = deepcopy(self.rows)
            children = copy['observation_spans'][0]['children']
            if kind == 'move':
                children[1]['children'].append(children.pop())
            elif kind == 'duplicate':
                children.append(children[0])
            else:
                children.pop()
            with self.assertRaises(ValueError):
                verify(copy, self.key)
