# Actual local triage pilot

Author/Maintainer: [Pouria Jamali](https://github.com/pouriajamali).

frozen-cli/ preserves the prompt, grammar,24 related self-authored cases
(8development/16holdout), separate labels and pre-inference protocol. Dataset
seed20261203; inference seed17; temperature0;2 CPU threads;1024 context tokens;
32 output tokens/call;25s/request and180s total. The loop did not read labels.
This holdout is not independent blind data. Development corpus39 was not
relabeled as holdout. Sources/hashes: existing SmolLM2-135M-Instruct Q4_K_M
2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d and
llama.cpp build12777 CPU ZIP e00a9d36b67edec629ed2649e6cf34f3ebcc46aeafc65377e2b85ddb60a8e75d.
No weights/engine are redistributed or automatically downloaded.

[Model](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct),
[quantization revision](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c),
[runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b12777).

| Metric | Rule | Raw model CLI | Framing diagnosis |
| --- | --- | --- | --- |
| False alarms / clean controls |0/2|2/2|2/2|
| Missed issue / issue cases |0/14|14/14|0/14|
| Correct cause |16/16|0/16|2/16|
| Grounded field citation |16/16|0/16|0/16|
| Format errors |0/16|16/16|0/16|

Missed issue means no issue (or unusable format), separate from a correct cause.
The framing diagnosis strips only the exact literal ` [end of text]` suffix
printed by llama-completion. This decoder was diagnosed after inference: not a
second pre-registered model experiment, new inference or prompt/label tuning.
Raw observations and both scores remain in results/. Malformed raw outputs do
not count as valid causes merely because their prefix matches a label.

Actual totals:3237 engine prompt tokens,76 generated eval runs,22632.808ms summed
cold-process wall time. Exact per-case and startup-inclusive times are in the
JSON. Eval runs are not billing tokens. External-provider fee/remote inference
calls=0; hardware/electricity/developer/support costs NOT_MEASURED. All owned
processes exited. An initial server readiness failure produced no completions;
the CLI protocol was frozen before the16 actual calls.

The tiny model did not improve this explanation task. It has no admission,
rights or numerical authority. No market/production/model-pricing conclusion
or generalization to other models follows.

Optional replay with matching already-local model.gguf, engine.zip and engine/:

```powershell
python -B evaluation/pilot.py run --frozen evaluation/frozen-cli --assets <assets> --out <new-run>
python -B evaluation/pilot.py score --frozen evaluation/frozen-cli --out <new-run>
python -B evaluation/score_recorded.py <new-run>/result.json <new-run>/final-score.json
```

The default tests/check_pilot.py only verifies frozen bindings and recorded
scores; it starts no inference. Upstream notices remain applicable to optional
local assets. See NOTICE.md.
