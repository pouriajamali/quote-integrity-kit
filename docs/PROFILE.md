# Synthetic European call profile v1

Audience: a quant or data engineer inspecting a small offline options snapshot
before analysis. The original scenario uses one explicitly fictional contract and
one expiry. The instrument freshness setting also supports a second fictional
strike under the same conventions.

The normative constants are in `profiles/synthetic-european-call-v1.json`.
The options are European cash-settled calls on the fictional SYNTH underlying,
with multiplier 100 and expiry 2026-11-30T16:00:00Z. The original instrument
`SYNTH-20261130-C-100` has strike USD 100. The instrument freshness setting
also permits `SYNTH-20261130-C-110` with strike USD 110. Premiums are USD per
underlying unit. The contract premium in cents is the quoted cents times100,
checked for signed Int64 overflow. No currency conversion, margin, holidays,
delivery, exercise, model calibration or real venue calendar is inferred.

`bid` and `ask` are displayed price observations. They do not promise a fill or
depth. `mark` is an optional informational number; it never substitutes for a
missing bid/ask or enters freshness/coverage evidence. A computed midpoint is
only an arithmetic midpoint: odd bid+ask cents produce half a cent, reported
exactly using decimal arithmetic. Zero is a valid literal price; absent/null is
unknown and never silently becomes zero. Negative option premium is refused.

Timestamp strings are exactly UTC seconds, `yyyy-MM-ddTHH:mm:ssZ`, with valid
calendar dates. Event time must not exceed observed time; observed time must
not exceed the declared historical `asOf`. Event and asOf must be strictly before
expiry. Age is asOf minus event time; age equal to the threshold passes. This is
declared-context freshness, not source clock authentication. No known-at or
publication time is manufactured. `observedAt` means only the caller's assertion
of observation time, not verified receipt or effective time.

Each JSON record retains its native bytes indirectly through the exact input
SHA256 and row ordinal. Its id is a unique caller label, not an execution or
market identifier. Unknown fields are quarantined instead of ignored. A bad
schema, malformed JSON, duplicate JSON property, invalid UTF8 or resource cap
violation makes the whole input incomplete; it does not yield an admissible
prefix. Duplicate row ids or unexpected/missing declared ids fail coverage.

## Input envelope

UTF8 JSON object, no BOM, comments or trailing commas; at most1MiB, depth8,
1..1000 rows,1..1000 expected ids, and ids1..64 ASCII letters/digits/underscore/
hyphen starting with a letter or digit. The envelope has the required fields
below and one optional field. Quote rows have exact fields.

- `schema`: `quote-integrity-v1` (decimal prices) or
  `quote-integrity-scaled-v1` (integer price strings; optional second adapter).
- `profile`: `synthetic-european-call-v1`.
- `sourceKind`: `ORIGINAL_SYNTHETIC` or `USER_SUPPLIED_UNVERIFIED`.
- `dataUse`: `allow`, `deny` or `unknown`. This is an unauthenticated declaration,
  separate from software licensing. Allow never proves legal rights.
- `asOf`: a declared historical UTC instant, not the current system time.
- `maxAgeSeconds`: integer0..604800.
- `maxAgeSecondsByInstrument` (optional): an object mapping supported, case-sensitive
  `instrument` values to integer seconds in 0..604800. Each value uses the same
  digits-only JSON number syntax as the base limit. The exact instrument match
  replaces `maxAgeSeconds` for that row. Omitted keys fall back to the base limit.
  The base field remains required. Null, non-objects, unknown instrument keys
  and invalid limits fail the whole input with `AGE_OVERRIDE`. Duplicate JSON
  keys fail with `DUPLICATE_PROPERTY`.
- `expectedIds`: unique explicit labels. This is only declared-set coverage,
  never market completeness.
- `quotes`: rows with exact fields `id`, `instrument`, `venue`, `currency`,
  `eventTime`, `observedAt`, `bid`, `ask`, `mark`. Each price is a string or null.
  The scaled adapter uses `bidUnits`, `askUnits`, `markUnits` instead.

Decimal syntax: `-?[0-9]+(\.[0-9]{1,2})?`, at most32 characters. No exponent,
whitespace, plus sign, comma, rounding or locale inference. Prices must map
exactly to Int64 cents, and premium times multiplier must fit Int64 cents.
Scaled syntax: `-?[0-9]+` at most32 characters, same numeric range and checks.
The adapter name carries the unit; a numeric JSON token is not a string.

Row results: `ACCEPT` only if all mechanical checks pass; every bad/unknown row
is `QUARANTINE`, with stable sorted reason codes. Whole-dataset decision is
`REJECT` for mechanical failure or denied use, `HOLD` when use is unknown,
otherwise `ADMIT_PROFILE`. RowQuality, coverage, freshness and useDeclaration
remain separate axes. `ADMIT_PROFILE` is permission under this limited caller
policy, not proof of market data authenticity, legal rights, future execution,
numerical model validity, profitability or fitness for every analysis.

## Compare instrument age limits offline

Build or publish the updated local CLI with the pinned SDK. Run the fixture
with its `validate` command from the repository root, using a new output directory.

```powershell
. ./scripts/env.ps1
dotnet run --project src/QuoteIntegrity.Cli -c Release -- validate fixtures/instrument-freshness.json artifacts/instrument-freshness-demo
```

Both quotes are 30 seconds old at the declared cutoff. The full dataset is
`REJECT` with exit 2 because one row is stale.

| Instrument | Limit | Result |
| --- | ---: | --- |
| `SYNTH-20261130-C-100` | 29 s, override | `QUARANTINE` with `STALE` |
| `SYNTH-20261130-C-110` | 30 s, base fallback | `ACCEPT` at equality |

Setting the override to 30 makes both rows pass. Setting it to `-1` yields
`Incomplete: AGE_OVERRIDE`, exit 1, and no report directory.
`fixtures/clean.json` is a legacy control. It uses its existing 60-second
base limit and returns `ADMIT_PROFILE` with exit 0.
The [local verification script](../scripts/verify.ps1) runs these comparisons
alongside the integer-price adapter and existing regressions.

When the optional object is present, JSON rows include `effectiveMaxAgeSeconds`
and the supported `instrument`, and HTML shows the corresponding limit column.
An empty object applies the base limit to both supported instruments. With the
object omitted, the original single-instrument policy and report field set apply.
The snapshot binds the exact input and JSON report bytes in either mode. The age
check uses only the quote's event time and declared cutoff. Trade bars and
volume are outside the quote envelope.

## Independent expected values and tolerances

Fixture expected results are literal decisions/reasons, reviewed from the
contract, not generated by the product. Decimal scaling and checked arithmetic
use zero tolerance. A separate Python Decimal reference exercises exact unit
values and midpoints without calling the C# implementation. No pricing/model
tolerance or arbitrage constraint is imposed outside a declared model.

All public fixtures are newly invented for this project, under MIT. They contain
no downloaded market data, account records or employer implementation. User
input rights remain the user's declaration. Real data support requires a
separate profile and explicit data-use review.
