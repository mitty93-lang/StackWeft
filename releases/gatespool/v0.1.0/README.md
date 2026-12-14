# GateSpool v0.1.0

GateSpool runs a fixed model locally behind a declared gateway policy. The policy names one route, exact model digest, input vector dimension and lifetime distinct-request quota. SQLite retains state, caches identical inputs and writes a receipt containing only request IDs, input hashes and results. Replaying an identical ID returns the original result without consuming quota. A new ID consumes one call even if its prediction is cached.

    python gatespool.py invoke gateway.sqlite verified-run/fixture-policy.json verified-run/weights.json verified-run/fixture-input.json
    python gatespool.py invoke gateway.sqlite verified-run/fixture-policy.json verified-run/weights.json verified-run/fixture-input.json
    python -m unittest -v

The first invocation evaluates authentic held-out signatures; repeating it returns replay receipts. An invalid route, exhausted budget, mismatched model, or conflicting request ID rejects the entire batch. Hit states describe local persisted behavior, not remote caching or an authorization assertion.

Catalogue SW-09-04, [Cloudflare AI Gateway SWO-0205](https://developers.cloudflare.com/ai-gateway/) bounded local gateway pattern: known route, structural validation, cache, quota and receipts. No server, remote traffic, provider authentication, timers or hosted compatibility.

[Model card](MODEL-CARD.md) · [Measured data source](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
