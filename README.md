# TrendBounds

**Test a monotone trend against every optimal fit of a verified time series.**

[![GenVM checks](https://github.com/mohammadisina1988-jpg/trend-bounds/actions/workflows/checks.yml/badge.svg)](https://github.com/mohammadisina1988-jpg/trend-bounds/actions/workflows/checks.yml)
[Contract](contracts/trend_bounds.py) · [Direct tests](tests/direct) · [Submission](SUBMISSION.md)

TrendBounds fits a nondecreasing sequence to daily npm downloads while minimizing the largest correction to any observation. It publishes the lowest and highest optimal fits. A downstream contract can use those bounds to tell whether a threshold crossing is possible or guaranteed under the model. Two adjacent verified windows can be joined onchain. A decline across their shared boundary can change the result for the entire period.

```mermaid
flowchart LR
    N[npm downloads API] --> L[Leader fetches counts and verifies dates]
    N --> V[Validators independently fetch and fit]
    L --> E{Exact observations and fit agreement}
    V --> E
    E --> R[Store evidence by content ID]
    R --> M[Join adjacent verified windows]
    M --> Q[Query threshold crossings]
    R --> Q
```

## Evidence and consensus

`observe` accepts an unscoped package, an ISO UTC date from January 10, 2015 through 2089, and a span of 1–14 days. Each node fetches the package's range from npm and requires the exact package, inclusive date range, and one nonnegative integer count per day. The leader and each validator calculate the same evidence, fit bounds, and largest-decline witness. A disagreement of even one download rejects equivalence, including when the optimal radius is unchanged. [npm Downloads API](https://github.com/npm/registry/blob/main/docs/download-counts.md) · [GenLayer equivalence principle](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle)

Profiles are immutable and keyed by the SHA-256 digest of compact, sorted-key JSON containing `package`, `samples`, and `start`. Updated upstream counts can coexist as separate profiles. Merging requires adjacent date ranges and a shared package. The contract reuses the accepted sample data, so the same evidence yields the same ID whether observed directly or reconstructed by joining shorter windows.

## Exact bounds

For a nondecreasing fit, a decline `a[i] − a[j]` with `i ≤ j` needs a correction of at least half the decline. The smallest integer radius is `ceil(max_decline / 2)`. At that radius, the pointwise lowest fit is the running maximum of the lower interval endpoints, clamped at zero. The highest fit is the right-to-left running minimum of the upper endpoints. Both sequences are themselves feasible and optimal. The contract computes the bounds and a largest-decline witness in linear time.

The first crossing of the highest fit is the earliest possible crossing. The first crossing of the lowest fit is the latest guaranteed crossing. A `null` value means the corresponding crossing may be absent. Indices start at zero. These bounds describe a specified mathematical fit to historical downloads.

| Method | Result |
| --- | --- |
| `observe(package, start, days)` | Independently fetch, verify and record a profile. |
| `merge(left_id, right_id)` | Join two verified windows of the same package, up to 28 days total. |
| `get_profile(id)` | Read counts, fit bounds, correction radius and the witness. |
| `crossing(id, threshold)` | Read the earliest possible and latest guaranteed crossing indices. |

## StudioNet demonstration

The `semver` counts for June 1–14, 2024 have a 63,000,893-download peak on June 4, followed by 13,520,776 on June 8. This cross-window decline raises the merged radius to **24,740,059**, from 5,784,781 and 4,323,762 for the separate windows.

| Threshold | Earliest possible | Latest guaranteed |
| ---: | --- | --- |
| 38,260,834 | June 1 | June 4 |
| 38,260,835 | June 1 | May remain uncrossed |
| 100,000,000 | Unreachable | Unreachable |

## Reproduce

```sh
python -m pip install -r requirements-dev.txt
genvm-lint download --version v0.2.16
genvm-lint check contracts/trend_bounds.py
python -m pytest tests/direct -q
npm ci
npm run preflight
```
