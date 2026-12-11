# TrendBounds

**Category** · Intelligent Contracts

TrendBounds independently verifies npm download counts and stores an exact nondecreasing trend envelope. The contract minimizes the maximum per-day correction and exposes the lowest and highest optimal fits. This lets consumers distinguish a guaranteed threshold crossing from a possible one. Verified adjacent windows can be joined into a single profile with a new bound and witness.

The leader and each validator independently fetch the underlying data and check every package, date and integer count. Equivalence covers the normalized observations and exact fit. The proof replay uses a separate feasibility search to verify the minimum radius and checks the crossing bounds through deployed contract reads.

In June 2024, a decline between two separately verified `semver` windows increased the correction radius to 24,740,059 downloads. A one-download increase in the query threshold changed the result from guaranteed to merely possible. [Source, API and derivation](README.md)
