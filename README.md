# Quote Integrity Kit — version 1.0.0

Author/Maintainer: **[Pouria Jamali](https://github.com/pouriajamali)**.

**Know which quotes can enter your analysis — and why.**

An option quote can parse correctly and still have crossed prices, stale timing,
or incompatible units. Quote Integrity Kit checks an offline snapshot against an
explicit profile, preserves exact scaled arithmetic, and records row decisions
and dataset gates in traceable JSON and readable HTML.

**[Run the shipped demo](#try-the-shipped-windows-demo)** ·
**[Get version 1.0.0](releases/v1.0.0/README.md)** ·
[Checksums](releases/v1.0.0/SHA256SUMS.txt) · [MIT license](LICENSE)

![Synthetic Quote Integrity Kit demo: q1 is accepted, q2 is quarantined for crossed prices, and q3 for staleness. The dataset is rejected; JSON and HTML retain the decisions and input SHA256.](docs/images/quote-integrity-demo.svg)

*Diagram of the existing 1.0.0 synthetic demo, not a live feed or trading signal.
Row acceptance and dataset admission are separate decisions.*

| What you inspect | What the kit makes explicit |
| --- | --- |
| Quote conventions | Currency, scale, multiplier, instrument identity and profile version. |
| Numeric and time integrity | Bid/ask ordering, exact midpoint, missing versus zero, freshness, cutoff and expiry. |
| Decision evidence | Row reasons, declared coverage/use rights, input SHA256 and JSON/HTML output. |

Scope: a declared synthetic option profile and offline validation. This does not
authenticate market data, prove legal rights, price an option or guarantee a fill.
Production deployment, live feeds and outside adoption are not claimed.

## Choose your 1.0.0 download

Choose the existing 1.0.0 download for your task. These are the same immutable
packages listed in [the release notes](releases/v1.0.0/README.md) and
[SHA256SUMS](releases/v1.0.0/SHA256SUMS.txt).

| Download | Use it for | Prerequisites |
| --- | --- | --- |
| [Windows x64 app ZIP](https://github.com/pouriajamali/quote-integrity-kit/blob/main/releases/v1.0.0/quote-integrity-1.0.0-win-x64.zip?raw=true) | Run the existing CLI and generate JSON/HTML reports. Extract the whole ZIP. | Windows x64 and installed .NET 10.0.11 or a later 10.0 patch; tested with 10.0.15. This is framework-dependent, **not a bundled .NET runtime**. Plain demo/validation needs no SDK, Python or model. CMP checks additionally need CPython 3.13. |
| [Source ZIP](https://github.com/pouriajamali/quote-integrity-kit/blob/main/releases/v1.0.0/quote-integrity-1.0.0-source.zip?raw=true) | Inspect, build or run the full tests for the final 1.0.0 source. | .NET SDK 10.0.303 with reference/host pack 10.0.11; CPython 3.13 for the full suite and CMP integration. A new model run needs separate matching local assets and is optional. |
| [NuGet library package](https://github.com/pouriajamali/quote-integrity-kit/blob/main/releases/v1.0.0/PouriaJamali.QuoteIntegrity.1.0.0.nupkg?raw=true) | Reference the validation library from your .NET 10 application using the downloaded package as a local NuGet source. | A compatible .NET SDK to restore/build the consuming application and .NET 10 runtime to run it. Core library use needs no Python or model. This is a library package, not a standalone CLI or a claim of NuGet.org publication. |

## Try the shipped Windows demo

From the **extracted Windows ZIP** (not the historical preview checkout):

```powershell
./app/quote-integrity.exe --version
./app/quote-integrity.exe demo "my new demo"
```

Use a new output directory. Expected: version `1.0.0`; demo exit `0`,
**1 accepted and 2 quarantined**. Exit 0 means the demo matched its expected
outcomes, not that every quote passed. Open `my new demo/report.html` and
`report.json`; a complete result has no `INCOMPLETE` marker.

Two rows excerpted from that existing synthetic demo:

| Row id | Bid / ask (USD per underlying unit) | Row decision | Reason |
| --- | --- | --- | --- |
| `q1` | `5.10 / 5.11` | `ACCEPT` | No row reasons; arithmetic midpoint is exactly `5.105`. |
| `q2` | `5.12 / 5.11` | `QUARANTINE` | `CROSSED`: bid exceeds ask. |

The full demo also contains a third quarantined row with reason `STALE`;
its dataset decision is `REJECT`. The table is a two-row excerpt, not a new
fixture. These are fictional option observations, not live market prices or
fills. An arithmetic midpoint is not an executable quote. Data-use declarations
remain separate from verified legal rights.

For `validate`, exit 0 is `ADMIT_PROFILE`, exit 2 is a completed `HOLD` or
`REJECT`, and exit 1 is incomplete/usage/I/O failure. The release's source ZIP
contains the current full-suite guide and accepted CMP-04/05 path.

## Questions, bugs and contributions

Use [GitHub Issues](https://github.com/pouriajamali/quote-integrity-kit/issues)
for non-sensitive questions or bugs. Include the package version, profile/schema,
command, expected versus actual result and a minimal original synthetic input.
For convention proposals, use the existing
[synthetic profile issue form](https://github.com/pouriajamali/quote-integrity-kit/issues/new?template=profile.yml).
Read [CONTRIBUTING](CONTRIBUTING.md) before proposing a change. Keep account data,
vendor datasets and secrets out of issues, pull requests and attachments.

### Security reporting and maintenance scope

As checked on 2026-12-10, this repository has **no verified private security
reporting channel**: GitHub private vulnerability reporting is disabled and no
alternative private contact is documented. Do not post vulnerability details or
secrets in public issues. A private destination needs to be established by the
maintainer before confidential reports can be accepted; no private endpoint or
response time is promised here.

The downloads above identify the current packaged 1.0.0 release. The loose source
below is historical. No security support window, automatic updates or production
support commitment is claimed.

## Historical preview source

The loose source files on GitHub `main` retain the **earlier 0.2.0 preview**.
The final 1.0.0 source is in the download above. The preserved notes below,
including their deferred CMP/AI work and pre-release status, describe that old
preview only; they are not the status or prerequisites of the 1.0.0 packages.

<details>
<summary>Earlier 0.2.0 preview notes (historical)</summary>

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

</details>
