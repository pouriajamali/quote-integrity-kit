# G5 consumer acceptance of CMP-04 / CMP-05

This is the G5-owned local acceptance path, introduced in CLI0.3.0. It uses
TimeLeak1.1.0's fixed offline public-source kit; it does not launch CI or require
a live G1 service. The producer package and contracts are unchanged.

## Actual entry point

```powershell
. ./scripts/env.ps1
dotnet restore src/QuoteIntegrity.Cli --locked-mode
dotnet publish src/QuoteIntegrity.Cli -c Release --no-restore --no-self-contained -o artifacts/cmp-publish
artifacts/cmp-publish/quote-integrity.exe validate-gated --python C:/Python313/python.exe `
  --input <original-option.json> --context <evaluation-context.json> `
  --cmp04-run <complete-recipe-result-directory> --cmp05-case <admission-case-directory> `
  --kit-zip <timeleak-offline-1.1.0.zip> --ack-declaration --output <new-output-directory>
```

CPython3.13 and a compatible installed .NET10 runtime are required. The apphost
passes fixed native executable/assembly/profile paths to its shipped
`integration/quote_evidence.py`; user arguments cannot select an arbitrary
callback/executable in a recipe. Only after both gates pass does it invoke the
existing native `validate` command on captured **option** bytes. Ordinary
`validate` remains a standalone profile check and makes no CMP-acceptance claim.

## Pins and closed contracts

- TimeLeak1.1.0 archive SHA256:
  `011fc84f72566d5160272d895bd5eec04fb608a91eea572780ee3bfe19d71435`.
- Producer handoff SHA256:
  `79becf5a3bd8380833e8c9898df4bb632d14b7398edd09adfd2dac3a6d38dc1f`.
- Manifest contract `urn:timeleak:manifest:v1`:
  `145ae4bf34b173f38284486de8f4f937a8e7b246a3911e9bd0d7fca0413d8a83`.
- Recipe, profile and admission-report schema identities and digests are also
  checked against the exact archive before any producer module is imported.

The `quote-integrity.evaluation-context/v1` context is a closed G5 object with
purpose, quote, code, optionProfileSha256, cmp04 and cmp05 fields. It binds exact
option bytes; semantic configuration (asOf, grid, age threshold, profile, schema,
data-use declaration); explicit option identity/currency/venue; native host,
CLI/core and consumer code bytes; the declared expected **native report byte**
digest; and the CMP recipe, contracts, cutoff, dataset/config/code and result.
The expected report is independently declared before execution. Byte equality
is checked without newline normalization; report formatting/runtime changes
require a reviewed expectation/context change.

Include `maxAgeSecondsByInstrument` in the canonical quote configuration
hashed as `configSha256` whenever that field is present in the input. The
expected native report then includes the effective age limit. Omission
preserves the legacy configuration projection and native JSON report shape.
Context code and profile digests identify the local build in either mode.
The gated context still binds one instrument, `SYNTH-20261130-C-100`.
Use ordinary `validate` for the two-instrument freshness sample.

CMP-04 verifies the producer's closed recipe and complete manifest, then really
reproduces it from pinned data/config/code in the observed environment. Its
revision cutoff16 and null publication metadata remain distinct from the option
snapshot's UTC asOf. The producer recipe is auxiliary reproduction evidence,
**not an option evaluator**. The G5 compound context then connects its exact
native code/input/config and expected output, and the final acceptance receipt
binds the actual native report and snapshot. It does not assert that the G1
manifest itself evaluated option prices or authenticated a publication time.

CMP-05 recomputes admission from the exact JSONL/profile, checks raw hashes,
semantic profile hash, profile/policy versions, completion and all five axes,
and compares with the supplied expected report. Unknown/denied declarations
do not become allow. Without explicit per-invocation acknowledgment, the gate
remains HOLD. Rights, authenticity, identity, finality and external freshness
limitations are retained verbatim in the acceptance receipt.

The chain/OHLC dataset is a **separate auxiliary gate**. It is not transformed
or passed to the option evaluator. Its scale100 ticks, grid and timestamps are
not option units, currency, identity or asOf. The original G5 synthetic European
option fixture keeps its own profile and byte-bound configuration. CMP-05 ADMIT
does not override the option fixture's own unknown data-use rights; native
validation then returns HOLD. No real quote-to-chain-profile mapping is claimed.

## Completion and refusal

Only a complete `gate-receipt.json` with outcome `ADMIT_EVALUATION`, matching
context/report/snapshot digests and native exit0 represents this gated
evaluation's success. It is not a trade, model, data-authentication or legal
authorization. Exit2 represents CMP HOLD/REJECT or native quote HOLD/REJECT;
exit1 is incomplete/binding/IO/verification failure. Missing receipts never
authorize downstream execution.

All four required CMP-04 negative cases stop before the native evaluator:
wrong-contract-digest, wrong-cutoff, changed-output and incomplete. CMP-05
unknown-rights=HOLD, unknown-grid=HOLD and reorg-unknown-grid=REJECT also cause
zero native invocations. Valid evidence allows exactly one native evaluation,
whose output must match the predeclared report digest. A changed actual native
output is detected after that invocation and never produces acceptance.

Run `python -B tests/check_cmp_acceptance.py --cli <published-apphost> --handoff
<pinned-handoff-directory> --work <fresh-directory>`. The test authors its own
literal expected option report and context, executes the actual G5 entry point,
and uses process spies to verify no launch on required negative paths. It does
not run the G1 consumer-qualification wrapper. All output stays local; producer
files and prior evidence remain unchanged.
