# prediction-edges

Looks for small, high-probability edges in prediction markets. Everything here is read-only and paper traded. No keys, no real orders.

## How a movie price is worked out

```
exact fresh / rotten counts ──┐
                              ├─► chance of each final score ─► fair price per strike ─► compare with Kalshi
how many more reviews by      │
Monday 10 am ET (a range) ────┘
```

Fair price = sum over M of P(M more reviews) × P(score clears the strike, given M more). Code: `edge/model.py`.

## What runs

`.github/workflows/track.yml` runs hourly for movies closing within 14 days.

| File | Contents |
|---|---|
| `data/reviews.csv` | exact fresh and rotten counts |
| `data/prices.csv` | bid, ask, size and fair price for every strike |
| `data/paper.csv` | simulated trades, settled automatically |
| `config/slugs.json` | which Rotten Tomatoes page belongs to each market; edit to fix a wrong match |

Paper rules, fixed on 2026-12-28 before any results. Each fires once per contract side, spread 5¢ or less:

- `late_favorite`: last 24 hours, ask of 90 to 98¢.
- `model_edge`: fair price beats the ask plus fee by 5¢ or more.

Run locally: `python -m edge.track`. Tests: `python -m unittest discover -s tests`. Python 3.12, no packages.

## What is known and what is guessed

- **Arrival range is thin.** It starts from four movies over one Christmas weekend: 4 to 16 more reviews, 8 to 16% growth, from about 44 hours out. The second reading came 3.5 hours after close, so it is slightly high. Growth is assumed to shrink in a straight line toward close.
- **It learns.** With 8 finished movies logged near a given horizon, it switches to the logged growth.
- **Assumptions:** negative-binomial size 4, half weight on current sentiment, no fair price beyond 72 hours or under 10 reviews.
- **Not modeled:** which critics are still to review, removed reviews, and embargo times.
- A model close to the market price is not evidence of an edge. The paper log is the test.

## Backtest (`research/`)

102 settled movies in 2026, hourly quotes, not real fills. Buying the first 90 to 98¢ ask in the last 24 hours won 211 of 214, +4.05% after fees (95% range +2.2% to +5.6%). The later half of the movies returned +2.6% (range -1.4% to +5.8%). The window was chosen after viewing several.

Did not hold up on a second sample: esports, 15-minute markets, Challenger tennis. See `research/findings.html`.

The research scripts are kept as they were run. They expect the unzipped `research/data/*.json.gz` files beside them; `an.py`, `pool.py` and `conf2.py` also need the raw trade samples and `series.json`, which are not stored, so rerun `tr.py` and `conf1.py` and download Kalshi's `/series` first.
