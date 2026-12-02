# prompt-cache-ttl-cost-eval-kit

A deterministic, stdlib-only simulation of **prompt prefix-cache TTL economics
for coding-agent sessions** — and the pause length at which keepalive pings
stop paying for themselves.

## What this proves

- Cache behaviour can be modelled, measured, and pinned with golden evals
  without calling any live API: seeded synthetic workloads, exact arithmetic,
  and a byte-stable report.
- The interesting question is not "is caching good?" — it is **how much of a
  Claude-style bill is cache rebuilds** under a given work rhythm, and where
  the keepalive break-even sits.
- Engineering judgement about a vendor feature: model first, read the
  crossover, then choose a strategy per work pattern — not by folklore.

## Motivation (not a result)

A Requesty analysis published Dec 1, 2026 discussed how much of agent-session
spend can come from cache rebuilds after TTL expiry. That analysis is the
*motivation* for building this kit. This repo does **not** reproduce, cite, or
target any figure from it as a result — every number below comes only from
this kit's own seeded simulation and its stated parameters.

## Headline finding

The pause length at which keepalive pings start costing more than the rebuild
they avoid, per pause pattern (golden-pinned in `run_evals.py` and the tests):

| Pattern | Mean prefix (tokens) | Mean pause (min) | Break-even pings | Crossover pause (min) | Reading |
|---|---|---|---|---|---|
| rapid | 12,907.4 | 2.18 | 46.386 | **185.5441** | No benefit — pauses are already inside the 5-minute TTL, so any ping is pure overhead |
| bursty | 13,072.7 | 19.33 | 46.9799 | **187.9196** | Pays off — every pause is well below the crossover |
| overnight | 13,440.9 | 153.89 | 48.3033 | **193.2132** | Does not pay off for long pauses — 480–600 min pauses cost far more in pings than the rebuild they avoid |

Formula: `crossover = (mean_prefix × (write − read) / ping_cost) × ping_interval`.

Under `ttl_5min`, rebuilds are 89.3% of the bursty bill and 89.2% of the
overnight bill in this simulation (the extra write-vs-read cost of misses,
divided by the total bill) — versus 14.1% for rapid sessions, which mostly hit.

## Model

- Each turn carries a growing cached **prefix** (tokens) plus new tokens.
- A **hit** pays the cache-read cost for the prefix; a **miss** after TTL
  expiry rebuilds it at the cache-write cost.
- Strategies: `ttl_5min`, `ttl_60min`, and `keepalive` (breakpoint-refresh:
  a tiny ping is scheduled every 4 minutes during a pause to refresh a
  5-minute TTL; each ping costs a small write cost).
- Workloads (seeded, synthetic only): `rapid` pauses 0.5–4.5 min,
  `bursty` pauses 5–30 min, `overnight` mixed pauses with 480–600 min gaps.

### Pricing parameters (illustrative)

Pricing multipliers are **parameters, not claims**: cache write = **1.25×**
base input, cache read = **0.1×** base input, base = 1.0 normalised unit per
token, ping = 256 tokens at the write cost. Change `Pricing` and re-run the
evals to model different parameters — the golden values will (correctly) fail
until you re-pin them deliberately.

## How to run

```bash
python3 demo.py                      # headline demo, exits 0
python3 -m cache_ttl_eval demo       # same via the CLI
python3 -m cache_ttl_eval report     # full JSON report
python3 -m cache_ttl_eval check      # sanity check
python3 run_evals.py                 # golden evals -> eval_report.json (byte-stable)
python3 -m pytest tests/ -q          # test suite
```

No dependencies beyond the Python standard library (pytest only for tests).

## Honest limits

- This is a **simulation**, not a measurement of any real provider bill.
  Real TTLs, breakpoint rules, and prices differ and change; the multipliers
  here are illustrative parameters.
- Pings are modelled as proactively scheduled every 4 minutes during a pause;
  a smarter client that predicts the next turn could ping less.
- Prefix growth, pause distributions, and new-token counts are synthetic
  seeded choices made for reproducibility, not traces from real sessions.
- Costs are linear in tokens; no rate limits, latency, or quality effects
  (e.g. a stale vs fresh context) are modelled.

## POC framing

This is a proof-of-concept eval kit: a small, fully reproducible model meant
to make one decision — *when does keepalive stop paying?* — answerable with
pinned numbers. It is not a billing tool and should not be used to forecast
a real invoice.

## License

MIT — see `LICENSE`. Copyright (c) 2026 Akash Bhargava.
