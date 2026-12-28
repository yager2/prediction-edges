"""Fair price = sum over M of P(M more reviews by close) * P(score clears strike | M).

M is a mixture with one negative binomial per past movie, so the review count is
a range, not a point guess. New-review sentiment is beta-binomial.
"""
import math

# Share of extra reviews gained after the snapshot. Counts read Sat 2026-12-26 19:18 UTC
# (43.7h before close) and again ~3.5h AFTER close, so these run slightly high.
SEED_HOURS = 43.7
SEED = [16 / 147, 5 / 62, 6 / 73, 4 / 25]
DISPERSION = 4.0   # negative-binomial size: smaller = wider range. Assumption.
DISCOUNT = 0.5     # late critics can differ from early ones, so count evidence at half weight. Assumption.
MAX_HOURS = 72     # no arrival evidence further out than this
MIN_REVIEWS = 10


def shown(fresh, total):
    """Displayed Tomatometer, rounding half up."""
    return (200 * fresh + total) // (2 * total)


def _nb(mean, size, cap):
    if mean <= 0:
        return [1.0] + [0.0] * cap
    p = size / (size + mean)
    return [math.exp(math.lgamma(m + size) - math.lgamma(size) - math.lgamma(m + 1)
                     + size * math.log(p) + m * math.log(1 - p)) for m in range(cap + 1)]


def arrivals(total, hours, history=()):
    """P(M more reviews). history = growth shares measured at about this horizon."""
    shares = list(history) if len(history) >= 8 else [s * hours / SEED_HOURS for s in SEED]
    means = [s * total for s in shares]
    cap = int(max(means) * 6 + 20)
    rows = [_nb(m, DISPERSION, cap) for m in means]
    out = [sum(r[i] for r in rows) / len(rows) for i in range(cap + 1)]
    z = sum(out)
    return [x / z for x in out]


def _bb(j, m, a, b):
    L = math.lgamma
    return math.exp(L(m + 1) - L(j + 1) - L(m - j + 1) + L(j + a) + L(m - j + b) - L(m + a + b)
                    + L(a + b) - L(a) - L(b))


def fair_yes(fresh, rotten, strikes, hours, history=()):
    """{strike: P(final score > strike)}, or {} when there is too little evidence."""
    n = fresh + rotten
    if n < MIN_REVIEWS or not 0 <= hours <= MAX_HOURS:
        return {}
    a, b = fresh * DISCOUNT + 1, rotten * DISCOUNT + 1
    scores = {}
    for m, pm in enumerate(arrivals(n, hours, history)):
        if pm < 1e-9:
            continue
        for j in range(m + 1):
            s = shown(fresh + j, n + m)
            scores[s] = scores.get(s, 0) + pm * _bb(j, m, a, b)
    return {k: sum(p for s, p in scores.items() if s > k) for k in strikes}


def fee(p):
    """Kalshi standard taker fee per contract, before rounding."""
    return 0.07 * p * (1 - p)
