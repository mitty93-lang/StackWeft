# PromptBlockOrder v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Order independent AI prompts to maximize consecutive whole-block token reuse.

Supply block as a positive integer and prompts as up to 4096 arrays of up to 8192 nonnegative integer token IDs. Only complete aligned prefix blocks shared with the immediately preceding request count. Output indices start at zero. For each distinct block prefix occurring m times, at most m minus one adjacent transitions can reuse it. Lexicographic sorting puts each prefix in one interval and attains every bound simultaneously. The uncached token count assumes this simplified cache. Use only reorderable requests with a shared model, tokenizer and authorization boundary. No model calls or billing estimates.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"block": 2, "prompts": [[1, 2, 3], [9], [1, 2, 4]]}
```

Expected output

```json
{"order": [0, 2, 1], "original_hits": 0, "optimal_hits": 2, "uncached_tokens": 5}
```
