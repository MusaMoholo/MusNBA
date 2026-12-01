"""Learned regulation-minute law for the possession engine (C11 E2). Opt-in: the engine imports this only when its runtime sets `minute_law`.

The engine draws each world's per-player minute targets from the D29 allocator and fits a rotation table to them. This option keeps those
tables' timing but replaces the minute totals with draws from a dated, learned law: a ridge mean over 23 own-history/roster features plus an
empirical whole-team residual library, mixed with the dated legacy-normal law (C05 family C, recipe unchanged). Each world's new table is an exact
second-resolution five-lane schedule (McNaughton wrap) whose order and phase follow the engine's own table. `mode='bridge'` re-lays each table
with its own minutes: the decoder without the law, the registered control. Only players available in that world receive minutes.
Functions below are line-for-line replicas of the audited C04/C05 research code; analysis/c11_parity.py proves them equal on real rows.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from basketball_common import NBA_TEAM_IDS, sha256_file
from scripts import minutes, projection

ROOT = Path(__file__).resolve().parent.parent
OWN = ['n_history', 'last1', 'mean3', 'mean10', 'sd10', 'ewm5', 'ewm20', 'start5', 'start20', 'days_since', 'team_changed', 'healthy', 'cap',
       'priority', 'start_share', 'missed', 'k_back', 'alloc']
ROSTER = ['roster_n', 'healthy_sum', 'healthy_rank', 'mean10_sum', 'alloc_gap']
COLS = OWN + ROSTER
PLAYER = [c for c in OWN if c != 'alloc']          # per-player inputs fixed before tip; alloc and ROSTER depend on who is available
MODES = ('learned', 'bridge')
CUPS = {'401607495', '401734908', '401809839'}      # Cup finals/knockouts are different games (as in C04)
ELIGIBLE = {'regular', 'group'}


# ---------------------------------------------------------------------------------------------------- law arithmetic (C04/C05 replicas)
def legal(x):
    a = np.asarray(x, float)
    if a.ndim not in (1, 2) or a.shape[-1] < 5 or not np.isfinite(a).all():
        raise ValueError('invalid joint-minute targets/roster')
    a = np.atleast_2d(a)
    lo, hi = -np.max(a, axis=1) - 48, 48 - np.min(a, axis=1)
    for _ in range(60):
        mid = (lo + hi) / 2
        low = np.clip(a + mid[:, None], 0, 48).sum(1) < 240
        lo, hi = np.where(low, mid, lo), np.where(low, hi, mid)
    out = np.clip(a + ((lo + hi) / 2)[:, None], 0, 48)
    if not np.allclose(out.sum(1), 240, rtol=0, atol=1e-8):
        raise ValueError('joint-minute conservation failed')
    return out[0] if np.asarray(x).ndim == 1 else out


def ordered(f):
    return f.sort_values(['alloc', 'player'], ascending=[False, True], kind='stable')


def mapped(v, n):
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)


def ridge_mean(f, m):
    x = np.column_stack([f[k] for k in COLS]).astype(float)
    if not np.isfinite(x).all():
        raise ValueError('unknown joint-role feature')
    x = (x - np.array(m['normalisation']['mean'])) / np.array(m['normalisation']['sd'])
    return f.alloc.to_numpy() + np.column_stack([x, np.ones(len(x))]) @ np.array(m['coef'])


def seconds(target):
    x = np.asarray(target, float)
    if x.ndim != 1 or len(x) < 5 or not np.isfinite(x).all() or (x < 0).any() or (x > 48 + 1e-8).any() or abs(x.sum() - 240) > 1e-7:
        raise ValueError('illegal target law')
    raw = x * 60
    v = np.floor(raw + 1e-9).astype(int)
    left = 14400 - v.sum()
    if left < 0 or left > len(v):
        raise ValueError('quantisation budget')
    v[np.argsort(-(raw - v), kind='stable')[:left]] += 1
    return v


def quantise(a):
    return np.stack([seconds(x) / 60 for x in a])


def schedule(target, preference):
    """McNaughton wrap: order players by their original on-court centre, lay their seconds across five lanes, roll to the best original overlap."""
    v = seconds(target)
    n = len(v)
    pref = np.asarray(preference, float)
    if pref.shape != (n, 2880) or not np.isfinite(pref).all():
        raise ValueError('invalid timing preference')
    centres = (pref @ np.arange(2880)) / np.maximum(pref.sum(1), 1)
    order = np.argsort(centres, kind='stable')
    flat = np.empty(14400, np.int16)
    pos = 0
    for i in order:
        flat[pos:pos + v[i]] = i
        pos += v[i]
    tab = flat.reshape(5, 2880).T.copy()
    mask = np.stack([(tab == i).any(1) for i in range(n)]).astype(float)
    overlap = np.fft.irfft(np.sum(np.conj(np.fft.rfft(mask)) * np.fft.rfft(pref), axis=0), n=2880)
    tab = np.roll(tab, int(np.argmax(overlap)), axis=0)
    validate(tab, target)
    return np.sort(tab, axis=1)


def validate(tab, target):
    a = np.asarray(tab)
    v = seconds(target)
    n = len(v)
    if a.shape != (2880, 5) or not np.issubdtype(a.dtype, np.integer) or (a < 0).any() or (a >= n).any() or (np.diff(np.sort(a, axis=1), axis=1) == 0).any():
        raise ValueError('illegal rotation five')
    count = np.bincount(a.ravel(), minlength=n)
    if not np.array_equal(count, v) or np.max(np.abs(count / 60 - np.asarray(target))) > 1 / 60 + 1e-9:
        raise ValueError('target-to-schedule fault')
    return count / 60


# ---------------------------------------------------------------------------------------------------- the fitted law
class Law:
    """Dated family-C minute law and its decoder. Artifacts are hash-checked; a game dated on or before the fit cutoff is refused."""

    def __init__(self, directory, through, mode='learned', guard=True):
        """`guard=False` switches off the future-input refusal; for wiring checks on already-fitted games only, never for a scored forecast."""
        if mode not in MODES:
            raise ValueError('unknown minute-law mode')
        directory = Path(directory)
        if not directory.is_absolute():
            directory = ROOT / directory
        meta = json.loads((directory / 'fit.json').read_text())
        if any(sha256_file(directory / name) != digest for name, digest in meta['hashes'].items()):
            raise ValueError('minute-law artifact changed')
        if meta.get('cutoff', through) != through:
            raise ValueError('minute-law cutoff differs from the fit')
        model = json.loads((directory / 'model.json').read_text())
        self.mode, self.through, self.mean, self.weight = mode, through if guard else '', model['mean'], float(model['weight'])
        self.library = model['library']
        self.empirical = [np.array(v) for v in self.library['empirical']]
        self.sd = np.array(self.library['sd'])
        self.artifacts = {name: digest for name, digest in meta['hashes'].items()}

    @classmethod
    def from_runtime(cls, runtime):
        spec = runtime['minute_law']
        return cls(spec['artifacts'], spec['through'], spec.get('mode', 'learned'))

    def draw(self, f, W, rng):
        """(W, n) regulation minutes in the row order of `f`: each world sums to 240, is whole seconds and within [0, 48]."""
        if (f['date_et'] <= self.through).any():
            raise ValueError('future mean/calibration input')
        original = f.index
        f = ordered(f)
        n = len(f)
        mu = legal(ridge_mean(f, self.mean))
        picks = rng.integers(len(self.empirical), size=W)
        noise = np.stack([mapped(self.empirical[i], n) for i in picks])
        a = quantise(legal(mu[None, :] + noise))
        sd = self.sd[np.digitize(f.alloc, np.arange(0, 50, 4.))]
        b = quantise(legal(mu[None, :] + rng.normal(size=(W, n)) * sd))
        take = rng.random(W) >= self.weight
        a[take] = b[take]
        return a[:, f.index.get_indexer(original)]

    def roster(self, g, available):
        """Law inputs for the players available in one world pattern: fixed per-player inputs plus the roster-dependent allocation and aggregates."""
        inputs = getattr(g, 'law_inputs', None)
        if not inputs or inputs.get('day') != g.day:
            raise ValueError('minute law needs per-player inputs built for this game day')
        ids = [str(g.ids[j]) for j in available]
        missing = [p for p in ids if p not in inputs['players']]
        if missing:
            raise ValueError(f'minute-law inputs missing for {missing[:3]}')
        f = pd.DataFrame([inputs['players'][p] for p in ids])[PLAYER].astype(float)
        f['player'], f['date_et'] = ids, g.day
        f['alloc'] = minutes.allocate(f.healthy.to_numpy(), f.cap.to_numpy(), f.priority.to_numpy(), gamma=0, room=1)
        f['roster_n'] = len(f)
        f['healthy_sum'] = f.healthy.sum()
        f['mean10_sum'] = f.mean10.sum()
        f['healthy_rank'] = f.healthy.rank(method='average', ascending=False) / len(f)
        f['alloc_gap'] = f.alloc - f.alloc.mean()
        return f

    def rewrite(self, g, tables, combo, avail_world, seed):
        """New (tables, combo): every world's two rotation tables re-laid with learned (or, in bridge mode, their own) regulation minutes."""
        W = len(avail_world)
        out = np.empty((2 * W, 2880, 5), np.int16)
        for side in (0, 1):
            ids = np.flatnonzero(g.side == side)
            patterns = {}
            for w in range(W):
                patterns.setdefault(tuple(avail_world[w, ids]), []).append(w)
            for k, (pattern, worlds) in enumerate(patterns.items()):
                av = ids[np.array(pattern, bool)]
                if len(av) < 5:
                    raise ValueError('fewer than five available players on a side')
                native = tables[combo[worlds, side]]
                if self.mode == 'learned':
                    rng = np.random.default_rng(projection.seed_for('learned-minutes-v1', int(seed), side, k))
                    targets = self.draw(self.roster(g, av), len(worlds), rng)
                else:
                    targets = np.stack([[(t == p).sum() / 60 for p in av] for t in native])
                for e, w in enumerate(worlds):
                    pref = np.stack([(native[e] == p).any(1) for p in av]).astype(float)
                    out[2 * w + side] = av[schedule(targets[e], pref)]
        new = np.column_stack([2 * np.arange(W), 2 * np.arange(W) + 1])
        for side in (0, 1):                                   # final legality: five distinct available teammates every second, 240 minutes
            five = out[new[:, side]]
            if not avail_world[np.arange(W)[:, None, None], five].all() or (g.side[five] != side).any() or (np.diff(np.sort(five, axis=2), axis=2) == 0).any():
                raise ValueError('rewritten table is not five distinct available teammates')
        return out, new


# ---------------------------------------------------------------------------------------------------- serving inputs (fixed before tip)
def player_games(last):
    """Regular-season/Cup-group player-games from 2022-12-01 through `last`, as the C04 rows were built (participants only)."""
    derived = ROOT / 'data/derived'
    minute_cols = [f'm{k:02d}' for k in range(1, 49)]
    columns = ['game_id', 'date_et', 'season', 'season_type', 'team', 'player', 'pos', 'starter', 'sec'] + minute_cols
    teams = NBA_TEAM_IDS
    frames = []

    def frame(on_court, segments, first, exclude=()):
        seg = segments[(segments.date_et >= first) & (segments.date_et <= last) & (segments.season_type == 2)]
        ids = seg.loc[seg.game_ok & seg.offense.isin(teams) & seg.defense.isin(teams) & ~seg.game_id.isin(CUPS) & ~seg.game_id.isin(exclude), 'game_id'].unique().tolist()
        f = on_court[on_court.game_id.isin(ids) & (on_court.date_et >= first) & (on_court.date_et <= last) & (on_court.season_type == 2)].copy()
        for k in ('game_id', 'team', 'player'):
            f[k] = f[k].astype(str)
        f = f[f.team.isin(teams) & f.sec.gt(0)].copy()
        f['reg'] = f[minute_cols].sum(axis=1)
        return f.drop(columns=minute_cols)

    for year in range(2023, 2027):
        filters = [('date_et', '>=', '2022-12-01'), ('date_et', '<=', last), ('season_type', '==', 2)]
        seg = pd.read_parquet(derived / f'history/{year}/segments.parquet', columns=['game_id', 'date_et', 'season_type', 'game_ok', 'offense', 'defense'], filters=filters)
        on = pd.read_parquet(derived / f'history/{year}/on_court.parquet', columns=columns, filters=filters)
        frames.append(frame(on, seg, '2022-12-01'))
    if last >= '2026-10-01':
        fixtures = pd.read_csv(ROOT / 'data/master_fixtures.csv', dtype={'game_id': str})
        other = set(fixtures[(fixtures.season == '2026-27') & ~fixtures.competition.isin(ELIGIBLE)].game_id)
        seg = pd.read_parquet(derived / 'segments.parquet', columns=['game_id', 'date_et', 'season_type', 'game_ok', 'offense', 'defense'])
        on = pd.read_parquet(derived / 'rotations/on_court.parquet', columns=columns)
        frames.append(frame(on, seg, '2026-10-01', exclude=other))
    pg = pd.concat(frames, ignore_index=True).sort_values(['date_et', 'game_id', 'team', 'player'])
    if pg.duplicated(['game_id', 'player']).any() or not pg.reg.between(0, 48).all():
        raise ValueError('invalid minute source rows')
    return pg


class ServingState:
    """Own-history and healthy-role state of every player through the day before `day`, in the C04 population. Nothing dated `day` or later is read."""

    def __init__(self, day, pg=None):
        last = (pd.Timestamp(day) - pd.Timedelta(days=1)).strftime('%Y-%m-%d')
        pg = player_games(last) if pg is None else pg
        if len(pg) and pg.date_et.max() >= day:
            raise ValueError('history includes the forecast day')
        self.day = day
        _, self.latest, self.team_dates = minutes.state_pass(pg, ramp=None)
        self.params = {**minutes.MINUTES}
        self.history = {pid: part for pid, part in pg[['player', 'date_et', 'reg', 'starter', 'team']].groupby('player', sort=False)}

    def player(self, pid, team):
        """The 17 per-player inputs exactly as C04's features() would emit them for this player's game on `day`."""
        P, day, pid, team = self.params, self.day, str(pid), str(team)
        h = self.history.get(pid)
        v = np.array(h.reg.tolist(), float) if h is not None else np.zeros(0)   # fresh arrays, as C04 builds them: BLAS dot is order-sensitive in the last bit
        starts = np.array(h.starter.astype(float).tolist(), float) if h is not None else np.zeros(0)

        def ew(a, half_life, default):
            if not len(a):
                return default
            w = np.exp2(-np.arange(len(a) - 1, -1, -1) / half_life)
            return float(w @ a / w.sum())

        f = dict(n_history=len(v), last1=v[-1] if len(v) else 10., mean3=v[-3:].mean() if len(v) else 10., mean10=v[-10:].mean() if len(v) else 10.,
                 sd10=v[-10:].std() if len(v) > 1 else 6., ewm5=ew(v, 5, 10), ewm20=ew(v, 20, 10), start5=ew(starts, 5, 0), start20=ew(starts, 20, 0),
                 days_since=min(365, (pd.Timestamp(day) - pd.Timestamp(h.date_et.iloc[-1])).days) if len(v) else 365,
                 team_changed=float(bool(len(v)) and str(h.team.iloc[-1]) != team))
        s = self.latest.get(pid)
        if s is None:                                           # never seen: the state pass's own defaults
            hv, st, spell, k = P['prior_min'], 0.0, 0, 0
            cap = float(np.clip(max(hv + 8, hv + 2.0, P['cap_floor']), 0, P['cap_ceiling']))
        else:
            hv, st, cap = s['healthy'], s['start_share'], s['cap']
            missed = len([d for d in self.team_dates.get(team, []) if s['last_date'] < d < day])
            spell, k = (missed, 1) if missed > 0 else (s['spell_n'], s['k_back'] + 1) if s['k_back'] > 0 else (0, 0)
        f.update(healthy=float(hv), cap=float(cap), priority=float(hv + P['start_bonus'] * st), start_share=float(st), missed=float(spell if k > 0 else 0), k_back=float(k))
        return {key: float(f[key]) for key in PLAYER}

    def inputs(self, g):
        """`g.law_inputs` for a Game: per-player inputs for everyone on its roster, with provenance."""
        if g.day != self.day:
            raise ValueError('learned-minutes history state was built for a different day')
        teams = {i: str(g.game[f'{side}_id']) for i, side in enumerate(g.sides)}
        return {'day': g.day, 'history_through': self.day, 'players': {str(pid): self.player(pid, teams[int(g.side[j])]) for j, pid in enumerate(g.ids)}}
