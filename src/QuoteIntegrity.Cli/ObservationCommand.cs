// Copyright (c) 2026 Pouria Jamali. SPDX-License-Identifier: MIT
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using QuoteIntegrity;

internal static class ObservationCommand
{
    public static int Run(string input, string output)
    {
        try
        {
            using var stream = File.OpenRead(input);
            var bytes = new byte[Evaluator.MaxInputBytes + 1];
            var count = stream.ReadAtLeast(bytes, bytes.Length, throwOnEndOfStream: false);
            var report = ObservationEvaluator.Assess(bytes[..count]);
            var options = new JsonSerializerOptions { WriteIndented = true, PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
            var json = JsonSerializer.Serialize(report, options) + "\n";
            var quote = JsonSerializer.Serialize(report.Quotes, options);
            var provenance = JsonSerializer.Serialize(report.QuoteSnapshot, options);
            var bars = JsonSerializer.Serialize(report.TradeBars, options);
            var html = "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">" +
                "<title>Trade bars and quote observations</title><style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:1rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3f7;padding:1rem}</style>" +
                "<h1>Trade bars and quote observations</h1><p>" + WebUtility.HtmlEncode(report.Decision) +
                " · Quote freshness " + report.QuoteFreshness + "</p><p>Input SHA256 " + report.InputSha256 +
                "</p><h2>Quote time and provenance</h2><pre>" + WebUtility.HtmlEncode(provenance) +
                "</pre><h2>Quote assessment and midpoint</h2><pre>" + WebUtility.HtmlEncode(quote) +
                "</pre><h2>Independent trade bars</h2><pre>" + WebUtility.HtmlEncode(bars) + "</pre></html>\n";
            if (Encoding.UTF8.GetByteCount(json) > 4 * 1024 * 1024 || Encoding.UTF8.GetByteCount(html) > 4 * 1024 * 1024)
                throw new InputException("REPORT_SIZE");
            if (Directory.Exists(output) || File.Exists(output)) throw new InputException("OUTPUT_EXISTS");
            Directory.CreateDirectory(output);
            File.WriteAllText(Path.Combine(output, "INCOMPLETE"), "Output pending");
            File.WriteAllText(Path.Combine(output, "report.html"), html, new UTF8Encoding(false));
            var snapshot = new {
                schema = "quote-integrity-observation-snapshot-v1", report.InputSha256,
                reportSha256 = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(json))),
                coreAssemblySha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(typeof(Evaluator).Assembly.Location))),
                cliAssemblySha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(typeof(ObservationCommand).Assembly.Location))),
                cmp04 = "NOT_REQUESTED", cmp05 = "NOT_REQUESTED"
            };
            File.WriteAllText(Path.Combine(output, "snapshot.json"), JsonSerializer.Serialize(snapshot, options), new UTF8Encoding(false));
            File.WriteAllText(Path.Combine(output, "report.pending.json"), json, new UTF8Encoding(false));
            File.Move(Path.Combine(output, "report.pending.json"), Path.Combine(output, "report.json"));
            File.Delete(Path.Combine(output, "INCOMPLETE"));
            Console.WriteLine(report.Decision + " · quote freshness " + report.QuoteFreshness);
            return report.Decision == "ADMIT_PROFILE" ? 0 : 2;
        }
        catch (InputException e) { Console.Error.WriteLine("Incomplete: " + e.Code); return 1; }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        { Console.Error.WriteLine("Incomplete: IO_OR_PATH_FAILURE"); return 1; }
    }
}
