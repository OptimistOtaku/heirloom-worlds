"""Mechanical controls on Amazon inputs. No participant data or study outcomes."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tools import human_session as session


def shortest(panel):
    return ''.join('E' if x['travel'] == y['travel'] else 'AB'[x['travel'] > y['travel']]
                   for x, y in panel)


class SessionTests(TestCase):
    def setUp(self):
        space = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(session, 'ROOT', Path(space).resolve() / 'humans'))
        self.enterContext(patch.object(session, 'PROXY_ROOT', Path(space).resolve() / 'proxies'))
        self.key = session.start()
        self.path = session.folder(self.key)
        self.panel = session.read(self.path / 'panel.json')['panel']

    def control(self):
        return session.teach(self.key, 'yes', 'undisclosed', 'travel', shortest(self.panel))

    def test_consent_profile_and_input_boundaries(self):
        for params in [('no', 'other', 'zone', 'E'*8),
                       ('yes', 'unlisted', 'zone', 'E'*8),
                       ('yes', 'other', 'unset', 'E'*8),
                       ('yes', 'other', 'zone', 'X'*8)]:
            with self.assertRaises(ValueError):
                session.teach(self.key, *params)
        self.assertEqual([p.name for p in self.path.iterdir()], ['panel.json'])
        with self.assertRaises(ValueError):
            session.folder('../elsewhere')

    def test_missing_stops_collection_and_blocks_replacement(self):
        record = session.teach(self.key, 'yes', 'other', 'other', 'MEEEEEEE')
        self.assertEqual((record['stage'], record['reason'], record['votes']),
                         ('blocked', 'missing', 'M'))
        self.assertNotIn('panel', record)
        with self.assertRaises(FileExistsError):
            session.teach(self.key, 'yes', 'other', 'other', 'E'*8)
        with self.assertRaises(ValueError):
            session.grade(self.key, session.protocol.digest(record), 'E'*6)

    def test_blind_panel_frozen_before_grading(self):
        record = self.control()
        commitment = session.protocol.digest(record)
        with redirect_stdout(StringIO()) as output:
            session.show(self.key)
        text = output.getvalue()
        self.assertEqual(text.count(' | '), 7)
        self.assertIn(commitment, text)
        for field in ('prediction', 'challenge', 'audit', 'program', 'base', 'station',
                      'role', 'score', 'votes', 'goal', 'route', record['salt']):
            self.assertNotIn(field, text)
        votes = shortest(record['panel'])
        result = session.grade(self.key, commitment, votes)
        self.assertEqual(result['score']['learned'], 6)
        self.assertEqual(result['stage'], 'review')
        self.assertEqual(len(result['travelDeltas']), 6)
        with self.assertRaises(FileExistsError):
            session.grade(self.key, commitment, 'M'*6)
        self.assertEqual(session.read(self.path / 'result.json'), result)

    def test_freeze_integrity_and_wrong_witness(self):
        record = self.control()
        witness = session.protocol.digest(record)
        with self.assertRaises(ValueError):
            session.grade(self.key, 'wrong', 'E'*6)
        record['frozen'][0]['options'].reverse()
        (self.path / 'freeze.json').write_text(session.protocol.canonical(record))
        for key in (witness, session.protocol.digest(record)):
            with self.assertRaises(ValueError):
                session.grade(self.key, key, 'E'*6)
        self.assertFalse((self.path / 'result.json').exists())

    def test_missing_exam_vote_vetoes(self):
        record = self.control()
        result = session.grade(self.key, session.protocol.digest(record),
                               'M' + shortest(record['panel'])[1:])
        self.assertEqual(result['reason'], 'missing')
        self.assertEqual(result['score']['answered'], 5)
        self.assertEqual(result['travelDeltas'], [])

    def test_proxy_is_separate_and_has_no_human_metadata(self):
        key = session.start(proxy=True)
        path = session.folder(key, proxy=True)
        self.assertFalse(session.folder(key).exists())
        votes = shortest(session.read(path / 'panel.json')['panel'])
        with self.assertRaises(ValueError):
            session.teach(key, 'yes', 'other', 'travel', votes, proxy=True)
        record = session.teach(key, None, None, 'travel', votes, proxy=True)
        self.assertFalse({'consent', 'selfReportedRole'} & record.keys())
        self.assertEqual(record['version'], 'proxy/1')
        witness = session.protocol.digest(record)
        with self.assertRaises(FileNotFoundError):
            session.grade(key, witness, 'E'*6)
        result = session.grade(key, witness, 'E'*6, proxy=True)
        self.assertEqual(result['version'], 'proxy/1')
