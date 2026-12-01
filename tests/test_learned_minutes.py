"""Synthetic fixtures for the learned-minutes engine option; no NBA data, no skill claim. Real-row equality lives in analysis/c11_parity.py."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd

from basketball_common import sha256_file
from scripts import learned_minutes as lm


def synthetic_law(mode='learned', through='2026-11-22'):
    law = lm.Law.__new__(lm.Law)
    rng = np.random.default_rng(3)
    law.mode, law.through, law.weight = mode, through, 0.5
    law.mean = {'normalisation': {'mean': [0.] * len(lm.COLS), 'sd': [1.] * len(lm.COLS)}, 'coef': [0.] * (len(lm.COLS) + 1)}
    law.empirical = [rng.normal(0, 2.5, size=int(rng.integers(8, 13))) for _ in range(6)]
    law.sd = np.full(14, 3.0)
    law.library = {}
    law.artifacts = {}
    return law


def synthetic_game(day='2026-12-05', n=(11, 12)):
    rng = np.random.default_rng(11)
    side = np.array([0] * n[0] + [1] * n[1])
    ids = [str(100 + i) for i in range(len(side))]
    players = {}
    for p in ids:
        healthy = float(rng.uniform(4, 34))
        share = float(rng.uniform(0, 1))
        players[p] = {'n_history': 40., 'last1': healthy, 'mean3': healthy, 'mean10': healthy, 'sd10': 5., 'ewm5': healthy, 'ewm20': healthy, 'start5': share,
                      'start20': share, 'days_since': 2., 'team_changed': 0., 'healthy': healthy, 'cap': healthy + 8, 'priority': healthy + 4 * share,
                      'start_share': share, 'missed': 0., 'k_back': 0.}
    g = SimpleNamespace(day=day, ids=ids, side=side, n=len(ids), law_inputs={'day': day, 'players': players})
    return g


def native_tables(g, avail_world, seed=5):
    """A legal engine-style table pair per world, laid for that world's available players (stand-in for D29 tables)."""
    rng = np.random.default_rng(seed)
    W = len(avail_world)
    tables = np.empty((2 * W, 2880, 5), np.int32)
    for w in range(W):
        for side in (0, 1):
            av = np.flatnonzero((g.side == side) & avail_world[w])
            target = lm.quantise(lm.legal(np.sort(rng.uniform(2, 36, len(av)))[None, :]))[0]
            pref = (rng.random((len(av), 2880)) < .35).astype(float)
            tables[2 * w + side] = av[lm.schedule(target, pref)]
    return tables, np.column_stack([2 * np.arange(W), 2 * np.arange(W) + 1])


class Decoder(unittest.TestCase):
    def test_schedule_is_exact_legal_and_keeps_every_second(self):
        rng = np.random.default_rng(1)
        for _ in range(10):
            n = int(rng.integers(8, 14))
            target = lm.quantise(lm.legal(rng.uniform(0, 40, n))[None, :])[0]
            tab = lm.schedule(target, (rng.random((n, 2880)) < .4).astype(float))
            self.assertEqual(tab.shape, (2880, 5))
            self.assertFalse((np.diff(np.sort(tab, axis=1), axis=1) == 0).any())            # five distinct players every second
            self.assertTrue(np.array_equal(np.bincount(tab.ravel(), minlength=n), lm.seconds(target)))

    def test_illegal_targets_are_refused(self):
        bad = np.full(10, 24.)
        bad[0] = 30.                                                                            # sums to 246
        with self.assertRaises(ValueError):
            lm.seconds(bad)
        with self.assertRaises(ValueError):
            lm.schedule(np.r_[np.full(4, 60.), np.zeros(6)], np.zeros((10, 2880)))               # over 48 minutes each
        with self.assertRaises(ValueError):
            lm.schedule(lm.quantise(lm.legal(np.linspace(5, 40, 9))[None, :])[0], np.zeros((8, 2880)))   # preference for the wrong roster


class Rewrite(unittest.TestCase):
    def setUp(self):
        self.g = synthetic_game()
        rng = np.random.default_rng(9)
        W = 16
        self.avail = np.ones((W, self.g.n), bool)
        self.avail[:4, 3] = False                                   # a rotation player out in some worlds
        self.avail[4:8, 15] = False
        self.avail[8:10, [1, 2]] = False
        self.avail[10:12, 14] = rng.random() < 2                   # (still available) keeps a third pattern cheap
        self.tables, self.combo = native_tables(self.g, self.avail)

    def test_learned_minutes_are_legal_available_and_differ_from_native(self):
        law = synthetic_law()
        out, combo = law.rewrite(self.g, self.tables, self.combo, self.avail, 77)
        self.assertEqual(out.shape, (2 * len(self.avail), 2880, 5))
        moved = 0
        for w in range(len(self.avail)):
            for side in (0, 1):
                tab = out[combo[w, side]]
                self.assertTrue(self.avail[w][tab].all())                                   # nobody unavailable is ever on court
                self.assertTrue((self.g.side[tab] == side).all())
                self.assertEqual(np.bincount(tab.ravel(), minlength=self.g.n).sum(), 14400)   # exactly 240 minutes
                old = np.bincount(self.tables[self.combo[w, side]].ravel(), minlength=self.g.n)
                moved += int((np.bincount(tab.ravel(), minlength=self.g.n) != old).sum())
        self.assertGreater(moved, 0)                                                         # a law that changes nothing is not a law

    def test_bridge_mode_keeps_every_players_native_seconds(self):
        law = synthetic_law('bridge')
        out, combo = law.rewrite(self.g, self.tables, self.combo, self.avail, 77)
        for w in range(len(self.avail)):
            for side in (0, 1):
                self.assertTrue(np.array_equal(np.bincount(out[combo[w, side]].ravel(), minlength=self.g.n),
                                               np.bincount(self.tables[self.combo[w, side]].ravel(), minlength=self.g.n)))

    def test_same_seed_same_tables_and_different_seed_different_tables(self):
        law = synthetic_law()
        a, _ = law.rewrite(self.g, self.tables, self.combo, self.avail, 77)
        b, _ = law.rewrite(self.g, self.tables, self.combo, self.avail, 77)
        c, _ = law.rewrite(self.g, self.tables, self.combo, self.avail, 78)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, c))

    def test_game_dated_on_or_before_the_fit_cutoff_is_refused(self):
        g = synthetic_game(day='2026-11-22')
        avail = np.ones((4, g.n), bool)
        tables, combo = native_tables(g, avail)
        with self.assertRaises(ValueError):
            synthetic_law().rewrite(g, tables, combo, avail, 1)

    def test_missing_or_misdated_inputs_are_refused(self):
        law = synthetic_law()
        g = synthetic_game()
        avail = np.ones((4, g.n), bool)
        tables, combo = native_tables(g, avail)
        del g.law_inputs['players'][g.ids[2]]
        with self.assertRaises(ValueError):
            law.rewrite(g, tables, combo, avail, 1)
        g = synthetic_game()
        g.law_inputs['day'] = '2026-12-04'
        with self.assertRaises(ValueError):
            law.rewrite(g, tables, combo, avail, 1)
        g.law_inputs = None
        with self.assertRaises(ValueError):
            law.rewrite(g, tables, combo, avail, 1)

    def test_fewer_than_five_available_is_refused(self):
        g = synthetic_game()
        avail = np.ones((2, g.n), bool)
        tables, combo = native_tables(g, avail)
        avail[0, :8] = False
        with self.assertRaises(ValueError):
            synthetic_law().rewrite(g, tables, combo, avail, 1)


class Artifacts(unittest.TestCase):
    def folder(self, tmp):
        folder = Path(tmp)
        model = {'mean': {'normalisation': {'mean': [0.] * 23, 'sd': [1.] * 23}, 'coef': [0.] * 24}, 'library': {'empirical': [[0., 1., -1.] * 3], 'sd': [3.] * 14}, 'weight': 0.4}
        (folder / 'model.json').write_text(json.dumps(model))
        (folder / 'fit.json').write_text(json.dumps({'cutoff': '2026-11-22', 'hashes': {'model.json': sha256_file(folder / 'model.json')}}))
        return folder

    def test_loads_and_refuses_a_changed_artifact_or_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.folder(tmp)
            law = lm.Law(folder, '2026-11-22')
            self.assertAlmostEqual(law.weight, 0.4)
            with self.assertRaises(ValueError):
                lm.Law(folder, '2026-11-23')                                                 # cutoff is part of the fit
            (folder / 'model.json').write_text((folder / 'model.json').read_text().replace('0.4', '0.9'))
            with self.assertRaises(ValueError):
                lm.Law(folder, '2026-11-22')

    def test_unknown_mode_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                lm.Law(self.folder(tmp), '2026-11-22', 'guess')


class Serving(unittest.TestCase):
    def history(self):
        rows = []
        for d, day in enumerate(pd.date_range('2026-10-20', '2026-11-30')):
            for gid, team in ((f'g{d}a', 'A'), (f'g{d}b', 'B')):
                for k in range(9):
                    rows.append({'game_id': gid, 'date_et': day.strftime('%Y-%m-%d'), 'season': 2027, 'team': team, 'player': f'{team}{k}', 'starter': k < 5,
                                 'reg': float(32 - 3 * k + (d % 3)), 'sec': 1000.})
        return pd.DataFrame(rows).sort_values(['date_et', 'game_id', 'team', 'player'])

    def test_state_uses_only_earlier_days_and_matches_hand_features(self):
        pg = self.history()
        state = lm.ServingState('2026-12-01', pg)
        mine = state.player('A0', 'A')
        v = pg[pg.player == 'A0'].reg.to_numpy()
        self.assertEqual(mine['n_history'], len(v))
        self.assertAlmostEqual(mine['last1'], v[-1])
        self.assertAlmostEqual(mine['mean10'], v[-10:].mean())
        self.assertAlmostEqual(mine['sd10'], v[-10:].std())
        self.assertEqual(mine['days_since'], 1.)
        self.assertEqual(mine['team_changed'], 0.)
        self.assertEqual(state.player('A0', 'B')['team_changed'], 1.)                       # same player listed with another team

    def test_history_dated_on_the_forecast_day_is_refused(self):
        with self.assertRaises(ValueError):
            lm.ServingState('2026-11-30', self.history())

    def test_future_outcomes_cannot_change_serving_inputs(self):
        pg = self.history()
        early = lm.ServingState('2026-11-20', pg[pg.date_et < '2026-11-20'])
        altered = pg.copy()
        altered.loc[altered.date_et >= '2026-11-20', 'reg'] = 1.                            # later results rewritten
        same = lm.ServingState('2026-11-20', altered[altered.date_et < '2026-11-20'])
        self.assertEqual(early.player('A3', 'A'), same.player('A3', 'A'))
        changed = pg.copy()
        changed.loc[(changed.date_et == '2026-11-19') & (changed.player == 'A3'), 'reg'] = 0.5
        different = lm.ServingState('2026-11-20', changed[changed.date_et < '2026-11-20'])
        self.assertNotEqual(early.player('A3', 'A'), different.player('A3', 'A'))           # the inputs do read the days before

    def test_unseen_player_gets_the_state_pass_defaults(self):
        state = lm.ServingState('2026-12-01', self.history())
        new = state.player('Z9', 'A')
        self.assertEqual((new['n_history'], new['last1'], new['healthy'], new['start_share'], new['missed'], new['k_back']), (0, 10., 10., 0., 0., 0.))


if __name__ == '__main__':
    unittest.main()
