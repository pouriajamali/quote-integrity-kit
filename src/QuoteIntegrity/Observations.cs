// Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace QuoteIntegrity;

public sealed record BarDecision(int Ordinal, string Instrument, string Decision, string[] Reasons,
    string QuoteFreshness, JsonElement Observation);
public sealed record ObservationReport(string Schema, string InputSha256, string AsOf,
    string Decision, string QuoteFreshness, JsonElement? QuoteSnapshot, Assessment? Quotes, BarDecision[] TradeBars);

public static class ObservationEvaluator
{
    public static ObservationReport Assess(byte[] bytes)
    {
        if (bytes.Length is 0 or > Evaluator.MaxInputBytes) throw new InputException("INPUT_SIZE");
        try { _ = new UTF8Encoding(false, true).GetString(bytes); }
        catch (DecoderFallbackException) { throw new InputException("UTF8_INVALID"); }
        JsonDocument doc;
        try { doc = JsonDocument.Parse(bytes, new JsonDocumentOptions { MaxDepth = 10 }); }
        catch (JsonException) { throw new InputException("JSON_INVALID"); }
        using (doc)
        {
            var root = doc.RootElement;
            Evaluator.CheckDuplicateProperties(root);
            Exact(root, ["schema", "asOf", "quoteSnapshot", "tradeBars"]);
            if (Text(root, "schema") != "quote-integrity-observations-v1") throw new InputException("SCHEMA_UNSUPPORTED");
            var cutoff = Text(root, "asOf");
            if (!Evaluator.Time(cutoff, out var asOf)) throw new InputException("ASOF_INVALID");
            var quote = root.GetProperty("quoteSnapshot");
            Assessment? assessed = null;
            if (quote.ValueKind != JsonValueKind.Null)
            {
                assessed = Evaluator.Assess(Encoding.UTF8.GetBytes(quote.GetRawText()));
                if (assessed.AsOf != cutoff) throw new InputException("QUOTE_CUTOFF_MISMATCH");
            }
            var bars = root.GetProperty("tradeBars");
            if (bars.ValueKind != JsonValueKind.Array || bars.GetArrayLength() > 1000) throw new InputException("BAR_COUNT");
            var decisions = bars.EnumerateArray().Select((bar, i) => Bar(bar, i + 1, asOf, quote, assessed)).ToArray();
            var decision = assessed?.Decision ?? "HOLD";
            if (decisions.Any(b => b.Decision == "QUARANTINE")) decision = "REJECT";
            else if (decision == "ADMIT_PROFILE" && decisions.Any(b => b.QuoteFreshness == "UNKNOWN")) decision = "HOLD";
            return new("quote-integrity-observation-report-v1", Convert.ToHexStringLower(SHA256.HashData(bytes)),
                cutoff, decision, assessed?.Freshness ?? "UNKNOWN",
                quote.ValueKind == JsonValueKind.Null ? null : quote.Clone(), assessed, decisions);
        }
    }

    private static BarDecision Bar(JsonElement bar, int ordinal, DateTimeOffset asOf, JsonElement quote, Assessment? assessed)
    {
        Exact(bar, ["instrument", "venue", "currency", "sourceKind", "source", "dataUse",
            "startTime", "endTime", "observedAt", "open", "high", "low", "close", "volume"]);
        var reasons = new SortedSet<string>(StringComparer.Ordinal);
        var instrument = Text(bar, "instrument");
        if (instrument is not ("SYNTH-20261130-C-100" or "SYNTH-20261130-C-110")) reasons.Add("INSTRUMENT_MISMATCH");
        if (Text(bar, "venue") != "FICTIONAL") reasons.Add("VENUE_MISMATCH");
        if (Text(bar, "currency") != "USD") reasons.Add("CURRENCY_MISMATCH");
        if (Text(bar, "sourceKind") is not ("ORIGINAL_SYNTHETIC" or "USER_SUPPLIED_UNVERIFIED")) reasons.Add("SOURCE_KIND");
        var source = Text(bar, "source");
        if (source.Length is 0 or > 128) reasons.Add("SOURCE_LABEL");
        var use = Text(bar, "dataUse");
        if (use is not ("allow" or "unknown" or "deny")) throw new InputException("BAR_DATA_USE");
        if (use != "allow") reasons.Add("BAR_USE_UNRESOLVED_OR_DENIED");
        var startOk = Evaluator.Time(Text(bar, "startTime"), out var start);
        var endOk = Evaluator.Time(Text(bar, "endTime"), out var end);
        var observedOk = Evaluator.Time(Text(bar, "observedAt"), out var observed);
        if (!startOk || !endOk || !observedOk) reasons.Add("BAR_TIMESTAMP_INVALID");
        else
        {
            if (start >= end || end > observed) reasons.Add("BAR_TIME_ORDER");
            if (end > asOf || observed > asOf) reasons.Add("BAR_AFTER_CUTOFF");
            if (asOf >= DateTimeOffset.Parse("2026-11-30T16:00:00Z", CultureInfo.InvariantCulture)) reasons.Add("EXPIRED");
        }
        var prices = new List<long>();
        foreach (var field in new[] { "open", "high", "low", "close" })
        {
            try { var price = Evaluator.ParsePrice(Text(bar, field)); if (price < 0) reasons.Add("BAR_PRICE_NEGATIVE"); prices.Add(price); }
            catch (InputException) { reasons.Add("BAR_PRICE_INVALID"); }
        }
        if (prices.Count == 4 && (prices[2] > prices[1] || prices[0] < prices[2] || prices[0] > prices[1] ||
            prices[3] < prices[2] || prices[3] > prices[1])) reasons.Add("BAR_OHLC_ORDER");
        var volume = Text(bar, "volume");
        if (!Regex.IsMatch(volume, "\\A[0-9]{1,19}\\z") || !long.TryParse(volume, out _)) reasons.Add("BAR_VOLUME_INVALID");
        var freshness = "UNKNOWN";
        if (assessed is not null)
        {
            var matching = quote.GetProperty("quotes").EnumerateArray().Select((row, i) => (row, i))
                .Where(x => x.row.ValueKind == JsonValueKind.Object &&
                    x.row.TryGetProperty("instrument", out var id) && id.ValueKind == JsonValueKind.String &&
                    id.GetString() == instrument).Select(x => assessed.Rows[x.i]).ToArray();
            if (matching.Any(r => r.Reasons.Any(reason => reason is "STALE" or "FUTURE_EVENT" or
                "TIMESTAMP_INVALID" or "EXPIRED" or "NOT_OBSERVED_AT_CUTOFF" or "EVENT_AFTER_OBSERVATION"))) freshness = "FAIL";
            else if (matching.Any(r => r.Decision == "ACCEPT")) freshness = "PASS";
        }
        return new(ordinal, instrument, reasons.Count == 0 ? "ACCEPT" : "QUARANTINE", reasons.ToArray(), freshness, bar.Clone());
    }

    private static string Text(JsonElement row, string field)
    {
        if (row.GetProperty(field).ValueKind != JsonValueKind.String) throw new InputException("OBSERVATION_FIELD_TYPE");
        return row.GetProperty(field).GetString()!;
    }
    private static void Exact(JsonElement row, string[] fields)
    {
        if (row.ValueKind != JsonValueKind.Object || !row.EnumerateObject().Select(p => p.Name).ToHashSet().SetEquals(fields))
            throw new InputException("OBSERVATION_FIELDS");
    }
}
