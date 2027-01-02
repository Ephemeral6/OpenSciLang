"""Replay five retrospective HL comparisons using aggregate errors and anonymous ranks."""
import argparse
import csv
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# repetitions, seed, lower quantile, circular block length (0 = iid), rows
SCHEMES = {
    "tide": (50000, 8545240, .025, 14, 365),
    "wind": (640000, 398, .000390625, 7, 51),
    "oxygen": (20000, 3107, .00625, 0, 1793),
    "epc": (100000, 902, .00625, 0, 1831),
}
EXPECTED = {
    "tide": (31.5156363, 33.7511786, -.08545437, 3.28072446),
    "wind": (.14172777, .14517579, -.01449207, .01722493),
    "oxygen": (.17244515, .18360264, .00101836, .02093711),
    "epc": (.03210370, .03355816, -.00043210, .00251542),
    "inversion": (.81938924, .80575666, .00934681, .01776273),
}


def read(name):
    path = HERE / 'evidence' / (name + '.csv')
    with path.open() as stream:
        cols = next(csv.reader(stream))
    values = np.loadtxt(path, skiprows=1, delimiter=',')
    if not np.isfinite(values).all() or len(cols) != values.shape[1]:
        raise ValueError(name)
    return cols, values


def losses(task, full):
    reps, seed, alpha, block, n = SCHEMES[task]
    cols, data = read(task)
    if len(data) != n or cols[:2] != ['weight', 'HL']:
        raise ValueError(task)
    scores = data[:, 1:].sum(axis=0) / data[:, 0].sum()
    best = 1 + np.argmin(scores[1:])
    gap = data[:, 2:] - data[:, [1]]
    limits = []
    if full:
        rng = np.random.default_rng(seed)
        draws = []
        if block:
            daily = np.column_stack([gap, data[:, 0]])
            prefix = np.vstack([np.zeros(len(scores)),
                                np.vstack([daily, daily[:block]]).cumsum(axis=0)])
            lengths = np.minimum(block, n - np.arange(0, n, block))
            for _ in range(reps // 500):
                start = rng.integers(n, size=(500, len(lengths)))
                totals = (prefix[start + lengths] - prefix[start]).sum(axis=1)
                draws.append((totals[:, :-1] / totals[:, [-1]]).min(axis=1))
        else:
            for _ in range(reps // 100):
                take = rng.integers(n, size=(100, n))
                draws.append(gap[take].mean(axis=1).min(axis=1))
        limits = np.quantile(np.concatenate(draws), [alpha, 1-alpha])
    return cols[best+1], [scores[0], scores[best], *limits]


def inversion(full):
    cols, pos = read('inversion-positive')
    names, neg = read('inversion-negative')
    if names != cols or (len(pos), len(neg), len(cols)) != (2993, 3007, 37):
        raise ValueError('rank tables')
    models = []
    scores = []
    for a, b in zip(pos.T, neg.T):
        order = np.argsort(b)
        lower = np.searchsorted(b[order], a)
        upper = np.searchsorted(b[order], a, side='right')
        models.append((order, lower, upper))
        scores.append((lower + upper).mean() / (2*len(b)))
    best = 1 + np.argmax(scores[1:])
    limits = []
    if full:
        rng = np.random.default_rng(4601)
        draws = []
        for _ in range(200):
            ip = rng.integers(len(pos), size=(100, len(pos)))
            ix = rng.integers(len(neg), size=(100, len(neg)))
            counts = np.stack([np.bincount(r, minlength=len(neg)) for r in ix])
            auc = []
            for order, lower, upper in models:
                cdf = np.column_stack([np.zeros(100), counts[:, order].cumsum(axis=1)])
                r = np.arange(100)[:, None]
                auc.append((cdf[r, lower[ip]] + cdf[r, upper[ip]]).mean(1) / (2*len(neg)))
            draws.extend(auc[0] - np.max(auc[1:], axis=0))
        limits = np.quantile(draws, [.0125, .9875])
    return cols[best], [scores[0], scores[best], *limits]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='also replay paired resampling')
    args = parser.parse_args()
    for task, target in EXPECTED.items():
        name, result = inversion(args.full) if task == 'inversion' else losses(task, args.full)
        np.testing.assert_allclose(result, target[:len(result)], atol=2e-7, rtol=0)
        print(task, name, *(f'{x:.8f}' for x in result), flush=True)
