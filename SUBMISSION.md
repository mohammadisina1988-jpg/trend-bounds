# TrendBounds

**Category** · Intelligent Contracts

TrendBounds independently verifies npm download counts and stores an exact nondecreasing trend envelope. The contract minimizes the maximum per-day correction and exposes the lowest and highest optimal fits. This lets consumers distinguish a guaranteed threshold crossing from a possible one. Verified adjacent windows can be joined into a single profile with a new bound and witness.

The leader and each validator independently fetch the underlying data and check every package, date and integer count. Equivalence covers the normalized observations and exact fit. The proof replay uses a separate feasibility search to verify the minimum radius and checks the crossing bounds through deployed contract reads.

In the finalized StudioNet demonstration, a decline between two separately verified `semver` windows increased the correction radius to 24,740,059 downloads. The merged profile guarantees a crossing at 38,260,834 by June 4, 2024. A one-download increase makes a crossing possible without guaranteeing it. [StudioNet contract](https://explorer-studio.genlayer.com/address/0x1b2f954538D65df420459B9C421e40636223a27c) · [Finalized merge](https://explorer-studio.genlayer.com/tx/0x8b3612415354c1ef22810f6b95480b66a869bb2bf45791a42e38fb4652af35ef) · [Proof journal](proofs/studionet.json) · [Source, API and derivation](README.md)
