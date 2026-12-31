# Independent trade bars and bid/ask observations

Author/Maintainer [Pouria Jamali](https://github.com/pouriajamali). MIT.

Version 1.2.0 adds `validate-observations <input.json> <new-output-directory>`
and the library entry `ObservationEvaluator.Assess(byte[])`.
The input schema is `quote-integrity-observations-v1`.
Its exact fields are `schema`, `asOf`, `quoteSnapshot`, and `tradeBars`.
`quoteSnapshot` accepts the existing decimal or scaled snapshot, or null.
`tradeBars` is an array of at most 1000 bars. Input is bounded to 1 MiB.
Duplicate properties, malformed fields and incompatible snapshot cutoffs stop
processing with exit 1. Complete REJECT/HOLD returns 2. ADMIT_PROFILE returns 0.

Each bar has instrument, venue, currency, sourceKind, source, dataUse,
startTime, endTime, observedAt, open, high, low, close and volume.
The two fictional strikes from the existing profile are supported.
Price strings retain the existing cents syntax. Volume is a non-negative
Int64 integer string representing declared contracts traded during the bar.
OHLC values must lie between low and high.
`startTime < endTime <= observedAt <= asOf` is required, using strict UTC seconds.
All source and observation timestamps are declarations. Quotes keep their own
eventTime, observedAt, sourceKind and dataUse. Their cutoff must equal the
outer asOf. Bar source labels are limited to 128 characters.

The report schema is `quote-integrity-observation-report-v1`. It preserves
the quote snapshot and bar observations independently with their decisions.
Per-bar quote freshness uses an exact instrument match against quote rows.
A missing match is UNKNOWN and holds otherwise admissible analysis.
Missing quote snapshots yield HOLD and UNKNOWN. The quote assessment is null,
so no midpoint is generated. Positive volume has no effect on the quote clock.
Zero volume has no effect on the quote clock. A stale quote remains quarantined.
Invalid bar values are quarantined and reject the combined report.
Unresolved or denied bar-use declarations also quarantine the bar.
Quote unknown-rights HOLD and denied-rights REJECT retain their existing behavior.

Snapshot output binds exact outer input bytes, report bytes and assembly digests.
The nested quote assessment binds the embedded JSON representation returned by
GetRawText as UTF8. It is distinct from a standalone file with different spacing.
HTML escapes observations and shows quote and bar provenance in separate panels.
Complete output requires report.json, report.html, snapshot.json and no INCOMPLETE.
Existing output directories are refused.

## Upgrade from 1.1.0

Existing validate, demo, decimal/scaled inputs, per-instrument limits and
validate-gated contracts retain their meanings. Existing quote report JSON/HTML
is unchanged for the same input bytes. Assembly and snapshot version digests
identify the new build. Rebind gated evaluation contexts to that build.
The combined observation command has no CMP admission authority. CMP checks
continue through the existing validate-gated command on quote snapshots.
The documented fictional profile, declared rights and coverage limits apply.

## Offline example

Extract the Windows package and run from its root with .NET 10.0.11 or a later
10.0 patch installed.

```powershell
./app/quote-integrity.exe validate-observations fixtures/observations.json "observation run"
```

Expect ADMIT_PROFILE, quote freshness PASS and exit 0 with volume "0".
Change volume to "99" and quote eventTime to "2026-11-20T11:58:59Z".
Expect REJECT, FAIL and exit 2. Set quoteSnapshot to null for HOLD, UNKNOWN
and exit 2. Use a fresh output directory for every run.
Local controls in scripts/check_observations.py include exact age equality,
independent bar times, future observations, identity, rights, missing fields,
HTML encoding and input/report hash bindings.
