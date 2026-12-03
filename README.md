> **Version 1.0.0:** [Verified source ZIP, Windows package and NuGet](releases/v1.0.0/README.md). Author/Maintainer: [Pouria Jamali](https://github.com/pouriajamali). The current 1.0.0 source is supplied in the source ZIP; repository source files below retain the earlier preview history.

# Quote Integrity Kit

Inspect an offline option quote snapshot and explain why each row is accepted
or quarantined before analysis.

First profile: an explicitly fictional European USD call with fixed precision,
expiry and multiplier. Bid, ask, mark, midpoint and fill retain separate meanings.
See [the exact profile](docs/PROFILE.md) and [baseline review](docs/REUSE.md).

## Run the offline demo

Requires an installed .NET10 SDK (this source pins10.0.303); no application
packages, secret, account, network feed or paid service. From the repository root:

```powershell
. ./scripts/env.ps1
dotnet run --project src/QuoteIntegrity.Cli -c Release -- demo artifacts/my-demo
```

Use a **new output directory**. The demo deliberately contains1 accepted and2
quarantined rows; exit0 means these expected results matched. Open
`artifacts/my-demo/report.html` and inspect `report.json`. A result is complete
only with both files and no `INCOMPLETE` marker.

```powershell
dotnet run --project src/QuoteIntegrity.Cli -c Release -- validate fixtures/clean.json artifacts/clean-run
dotnet run --project tests/QuoteIntegrity.Checks -c Release -- fixtures/literal-corpus.json
```

For `validate`: exit0=`ADMIT_PROFILE`, exit2=completed `HOLD`/`REJECT`,
exit1=incomplete/malformed/usage/I/O. Unknown data-use rights produce HOLD;
mechanically valid rows cannot fill missing declared coverage. The input bytes
are bound by SHA256; row ordinal/id, exact scaled prices and reasons appear in
both reports. Midpoint5.105 USD is retained without rounding; it is not a fill.

Status: local C# core/CLI/report and original synthetic fixtures implemented.
P1 has39 literal cases and8 framing controls. Published Windows apphost checks
are separate from model validation and hosted CI. No hosted CI, downloadable
executable release or independent adoption is claimed. See
[P1 evidence](docs/P1-EVIDENCE.md) and [P2 evidence](docs/P2-EVIDENCE.md).

The second explicit integer-cents adapter is implemented. Report-v2 records its
source schema, and a local snapshot binds input/report/profile/code digests.
Full shared CMP-04/05 integration remains deferred; see
[P3 scope and migration](docs/P3-STATUS.md). Local snapshots do not claim shared
schema conformance or data admission authority.

Numerical checks compare1072 parser vectors to an independent Python Decimal
reference with zero tolerance, plus1000 paired quote amounts/midpoints/contract
premiums, adapter equivalence, row permutation, late-cutoff revisions and caps.
See [P5 evidence](docs/P5-EVIDENCE.md). These are arithmetic/contract results,
not pricing-model or speed benchmarks. [AI evaluation remains deferred](docs/P4-EVALUATION-PLAN.md).

Local package: `dotnet pack src/QuoteIntegrity -c Release -o artifacts/packages`.
See [the package example and remaining gates](docs/ROADMAP.md), the
[C# consumer](examples/consumer/Program.cs), and the
[Python report reader](examples/consume_report.py). Project-authored examples
are not independent outside adoption. [Contributions](CONTRIBUTING.md) can start
with a small original synthetic convention/fixture case.

Original public synthetic material is MIT licensed and created with AI
assistance. No real market/account data or private implementation is included.
This checks a declared profile; it does not authenticate data, prove legal
rights, price an option or guarantee execution.
