"""Synthetic fixtures for C11's single-pass replay arms; no NBA data, no skill claim."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd

from analysis import c11_single as sg
from analysis.c01_core import ContractError
from scripts import backtest, learned_minutes as lm


def rows(skip=None):
    ids = [str(i) for i in range(10) if str(i) != skip]
    return pd.DataFrame({'game_id': 'g1', 'player': ids, **{k: 1. for k in lm.PLAYER}})


def game():
    return SimpleNamespace(day='2026-12-01', ids=[str(i) for i in range(10)], game={'game_id': 'g1'})


class Inputs(unittest.TestCase):
    def test_roster_inputs_are_floats_for_every_player(self):
        out = sg.law_inputs(game(), rows())
        self.assertEqual(out['day'], '2026-12-01')
        self.assertEqual(sorted(out['players']), sorted(game().ids))
        self.assertEqual(set(out['players']['3']), set(lm.PLAYER))

    def test_a_rostered_player_without_feature_rows_is_refused(self):
        with self.assertRaises(ContractError):
            sg.law_inputs(game(), rows(skip='4'))


class Arms(unittest.TestCase):
    """The arms differ only by the engine's minute law, and nothing leaks from one arm into the next."""

    def fake_engine(self, record, fail=False):
        eng = SimpleNamespace(minute_law='previous', last=SimpleNamespace(pts=np.zeros((3, 2, 5))))

        def simulate(g, worlds, seed):
            record['law_during'] = eng.minute_law
            record['inputs_attached'] = getattr(g, 'law_inputs', None)
            if fail:
                raise RuntimeError('simulation failed')
            return {}
        eng.simulate = simulate
        return eng

    def arm(self, law, fail=False):
        record = {}
        eng = self.fake_engine(record, fail)
        g = game()
        with mock.patch.dict(backtest._W, {'engine': eng}, clear=False), \
                mock.patch.object(backtest, 'run_game', side_effect=lambda gid: eng.simulate(g, 3, 1)), \
                mock.patch.object(sg.old, 'capture_arrays', return_value={'ok': True}):
            try:
                result = sg.run_arm('g1', rows(), law)
            except RuntimeError:
                result = None
        return eng, record, result

    def test_native_arm_runs_with_the_option_off_and_restores_it(self):
        eng, record, result = self.arm(None)
        self.assertIsNone(record['law_during'])
        self.assertIsNone(record['inputs_attached'])
        self.assertEqual(eng.minute_law, 'previous')
        self.assertEqual(result[0], {'ok': True})

    def test_law_arm_attaches_inputs_and_times_the_rewrite_then_restores(self):
        law = SimpleNamespace(rewrite=lambda *a, **k: ('tables', 'combo'))
        eng, record, result = self.arm(law)
        self.assertTrue(hasattr(record['law_during'], 'rewrite'))
        self.assertEqual(record['law_during'].rewrite(), ('tables', 'combo'))
        self.assertIn('players', record['inputs_attached'])
        self.assertEqual(eng.minute_law, 'previous')
        self.assertGreaterEqual(result[1], 0.)

    def test_a_failed_simulation_still_restores_the_engine_option(self):
        eng, _, result = self.arm(SimpleNamespace(rewrite=lambda *a, **k: None), fail=True)
        self.assertIsNone(result)
        self.assertEqual(eng.minute_law, 'previous')           # a leaked law would silently contaminate the next arm


if __name__ == '__main__':
    unittest.main()
