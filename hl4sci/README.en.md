# Which leads survive a change of baseline?

[中文与数据来源](README.md) · [Research log in Chinese](progress.md) · [Scoring script](replay.py)

The agent searched over interpretable heuristics on development data. We froze the rules and revisited five selected results with 264 additional baseline configurations. The candidate methods had access to the same task inputs. Search costs differed. These are retrospective comparisons on previously evaluated splits.

## Try the comparison

Run from this folder with Python 3 and NumPy (tested with NumPy 2.0.2).

```sh
shasum -a 256 -c SHA256SUMS
python3 replay.py
python3 replay.py --full
```

The short run picks the best scoring comparator on the whole sample. Before running the full version, predict which leads will stay positive if the strongest comparator can change on each paired bootstrap draw. The last two output columns are the interval endpoints in native units. Positive differences favor HL.

| Task | HL | Best comparator | Interval for lead |
|---|---:|---:|---|
| Three-hour water level, mm MAE | 31.51564 | 33.75118 | 95% [−0.08545, 3.28072] |
| Same-window power, kW MAE | 0.141728 | 0.145176 | 99.921875% [−0.01449, 0.01722] |
| Oxygen ratio, MAE | 0.172445 | 0.183603 | 98.75% [0.00102, 0.02094] |
| Electron–phonon coupling, MAE | 0.032104 | 0.033558 | 98.75% [−0.000432, 0.002515] |
| Crystal inversion, AUROC | 0.819389 | 0.805757 | 97.5% [0.009347, 0.017763] |

Only the oxygen ratio and inversion intervals exclude zero. This concerns database compositions and simulated missing sites with noise. A useful counterexample to generalization is the complete-history water-level subset, where HL lost to the earlier comparator by 8.54%. That subset is outside the supplied aggregate replay.

The six CSVs contain daily error sums with counts, per-system or per-family errors, and aligned ranks within two class files. The script resamples circular blocks of days, systems, families or stratified classes as appropriate. It checks the published numbers within 0.0000002. The tables support score reproduction only. Raw observations, training, test selection and earlier search decisions are outside scope. The different interval levels follow individual protocols and do not establish a joint significance claim. See the [source notes](README.md) for data credits and the public benchmark limitations in the [research log](progress.md).
