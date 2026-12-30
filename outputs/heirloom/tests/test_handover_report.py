import json
import unittest

from tools.handover_report import handover_trace, render


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.study = json.loads(handover_trace.STUDY.read_text(encoding='utf8').removeprefix('export default '))
        self.spans = [dict(name=name, parent=parent, counts=counts, start_ns=0, end_ns=20, duration_ns=20)
                      for name, parent, counts in handover_trace.phases(self.study)]

    def test_only_aggregate_counts_and_timings(self):
        page = render(self.study, self.spans)
        self.assertEqual(page.count('SDK startup'), 1)
        self.assertIn('Second commitment verified', page)
        self.assertIn('46.4%', page)
        self.assertNotIn('<script', page)
        for seal in self.study['seals']:
            self.assertNotIn(seal, page)

    def test_rejects_extra_span_and_invalid_duration(self):
        with self.assertRaises(ValueError):
            render(self.study, self.spans + [self.spans[0]])
        self.spans[0]['duration_ns'] = -1
        with self.assertRaises(ValueError):
            render(self.study, self.spans)
