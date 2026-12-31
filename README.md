# Quote Integrity Kit 1.2.0

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Author/Maintainer: **[Pouria Jamali](https://github.com/pouriajamali)** · MIT · C# / .NET 10

A quiet trade bar can accompany a fresh bid and ask. An active bar can accompany a stale quote. Inspect both clocks and their declared provenance before computing a midpoint.

[Download 1.2.0](https://github.com/pouriajamali/quote-integrity-kit/releases/tag/v1.2.0) · [Input contract and upgrade guide](docs/OBSERVATIONS.md)

```mermaid
flowchart LR
  Q[Bid/ask snapshot and quote clock] --> V[Quote validation]
  B[Trade bar and independent clock] --> T[Bar validation]
  V --> R[JSON and HTML with separate observations]
  T --> R
  M[Missing quote] --> H[HOLD and UNKNOWN freshness]
```

## Run the independent observations example

Extract the Windows x64 package with .NET 10.0.11 or a later 10.0 patch installed.

```powershell
./app/quote-integrity.exe validate-observations fixtures/observations.json "observation run"
```

Expect exit 0 and quote freshness PASS while trade volume is zero.
Open `observation run/report.html` to inspect both sets of times and provenance.
The [upgrade guide](docs/OBSERVATIONS.md) provides stale-quote and missing-quote
controls, schema details, bounds and expected exit codes.

## Try the two-strike example

Extract `quote-integrity-1.1.0-win-x64.zip` on Windows x64 with .NET 10 runtime 10.0.11 or a later 10.0 patch. From that folder, use a fresh output path each time.

```powershell
./app/quote-integrity.exe validate fixtures/instrument-freshness.json "freshness run"
```

| Instrument | Quote age | Effective limit | Decision |
| --- | ---: | ---: | --- |
| SYNTH-20261130-C-100 | 30 s | 29 s | QUARANTINE · STALE |
| SYNTH-20261130-C-110 | 30 s | 30 s | ACCEPT |

Expect exit **2** and dataset decision `REJECT`. Open `freshness run/report.html`. The input contains this configuration:

```json
{
  "maxAgeSeconds": 30,
  "maxAgeSecondsByInstrument": { "SYNTH-20261130-C-100": 29 }
}
```

Change 29 to 30 in the fixture and run again with a different output path. Both quotes pass at equality. An invalid limit such as -1 stops validation with exit 1.

## Migrating from 1.0.0

Keep the required `maxAgeSeconds` default. Omit the optional map for the original single-instrument behavior. Supply the map to enable the two supported fictional strikes and show each effective limit. Unlisted supported instruments use the default. Unknown keys fail validation. Older clients should keep using the original input shape.

Age is measured from `eventTime` to `asOf`. A minute of zero trade volume cannot establish when a bid or ask last changed. The kit accepts quotes for the synthetic profile only. The independent observation envelope is documented in [the 1.2.0 guide](docs/OBSERVATIONS.md).

## Build and verify

Use the source ZIP or this checkout, .NET SDK 10.0.303 with the 10.0.11 reference and host packs, CPython 3.13 and PowerShell 7 on Windows x64. From the repository root run the following with a fresh work directory.

```powershell
./scripts/verify.ps1 -Work ./artifacts/check-120
```

The suite covers literal and numeric cases, CLI results, adapters, properties and the [offline evidence checks](docs/CMP-CONSUMER.md). The release also provides `PouriaJamali.QuoteIntegrity.1.2.0.nupkg` for use as a local package source with the [consumer example](examples/consumer). All tests use synthetic inputs.

## Crossed and stale quotes

Run `./app/quote-integrity.exe demo "my new demo"` from the Windows ZIP. Exit 0 means the example matched its expected outcomes, including two quarantined rows.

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

## Questions, bugs and contributions

Use [GitHub Issues](https://github.com/pouriajamali/quote-integrity-kit/issues)
for non-sensitive questions or bugs. Include the package version, profile/schema,
command, expected versus actual result and a minimal original synthetic input.
For convention proposals, use the existing
[synthetic profile issue form](https://github.com/pouriajamali/quote-integrity-kit/issues/new?template=profile.yml).
Read [CONTRIBUTING](CONTRIBUTING.md) before proposing a change. Keep account data,
vendor datasets and secrets out of issues, pull requests and attachments.

### Security reporting and maintenance scope

Use the [private reporting instructions](SECURITY.md) for security issues.


[Previous release and downloads](https://github.com/pouriajamali/quote-integrity-kit/tree/main/releases/v1.0.0) · [License](LICENSE)
