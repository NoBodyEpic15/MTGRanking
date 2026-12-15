# Reusing printed card profiles

The default path caches the last 4,096 printed profiles per process. Each
caller gets its own object and commander flag. The key includes name, layout,
type line, text, mana cost, mana value, colors, keywords and ordered face data.
Quantity, user deck data, tags unused by this extractor, images and prices
are excluded. When introducing a new rule input, update the key and its tests.

## Optional offline preparation

From engine, using the [V2 input](V2.md#external-reference-audit) and a trusted
local output directory outside Git, run

```sh
python -m benchmarks.build_profiles /data/oracle.jsonl.gz /data/profiles.gz
python -m benchmarks.check_profiles /data/oracle.jsonl.gz /data/profiles.gz
```

Set PROFILE_SNAPSHOT_PATH to the absolute output path and restart workers
only after successful verification. Keep it unset to run with the bounded
cache alone. The extra snapshot is read into memory once per worker on first
use. Measure memory and first-load latency before enabling it in production.
The atomic builder preserves the previous file on failure. Use trusted files
only. A SHA-256 digest of the extraction modules and a format version reject
obsolete builds. A card content mismatch falls back to fresh extraction.
Restart after changing the file. The snapshot cannot replace PostgreSQL
for resolving names or Commander Spellbook for combo lookups.

## Local measurement on the December 14 Oracle input

All 39,414 records matched fresh extraction, covering 39,325 distinct keys.
Of 248 sample catalog records, 243 had an exact key in the offline file.
After one warmup, median time across seven runs on this worker was 32.81 ms
for fresh extraction, 5.35 ms with the file already loaded and the bounded
cache reset per run, and 2.41 ms with a warm cache. This measures only profile
extraction for the sample catalog. It excludes loading, deck parsing, network,
simulation and graph construction. No deployment latency claim follows.
