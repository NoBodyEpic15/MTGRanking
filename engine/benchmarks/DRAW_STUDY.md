# Draw recipient pilot v1

[Reviewer instructions](../../docs/validation/ANTIGRAVITY_DRAW.md)
and [blank manifest](draw_review.csv). Pin the commit before labeling.
Run from engine with the same compressed snapshot as the mechanics audit.

```sh
python -m benchmarks.draw_study oracle.jsonl.gz > result.json
diff -u draw_results.json result.json
python -m pytest -q tests/test_draw_study.py
```

[Development judgments](draw_development.json) cover 46 positives and 30
negatives chosen to challenge draw recipient detection. These are familiar
examples, including prior audit cards. Grammar development saw these examples.
The binary task excludes replacement-only draw and counts conditional direct
draw even when it also helps opponents. A positive does not predict net cards,
play quality, timing or whether the conditions will actually occur.

| Method | Correct / 76 | False positives | False negatives | Abstentions |
| --- | ---: | ---: | ---: | ---: |
| Existing draw provider tag | 51 | 4 | 21 | 0 |
| Restricted clause grammar | 65 | 0 | 0 | 11 |
| Offline multinomial naive Bayes | 63 | 7 | 6 | 0 |
| Grammar with ML fallback | 73 | 3 | 0 | 0 |

[Disagreements](draw_results.json) include one positive and ten negatives
where grammar abstains. Recall includes abstained positives in its denominator.
Hybrid mislabels Forced Fruition, Sheoldred, the Apocalypse and Underworld
Dreams. Keep uncertain results available for review. No production change.

The grammar recognizes a few subjects and trigger forms using regular
expressions. It cannot resolve arbitrary pronouns or nested conditions.
ML uses word and bigram counts with Laplace smoothing, no remote inference.
Each development prediction excludes the current normalized text group from
training. Fingerprints strip basic reminder and quoted text and fold common
numbers. Similar paraphrases can still leak. This is a small NLP baseline,
not an evaluation of large models or full mechanical extraction.

The blind set selects 100 legal front texts mentioning draw or draws by
SHA-256 order on draw-v1 and Oracle ID separated by a colon. Exclude the
development and prior audited names and matching fingerprints. Keep only
one example per fingerprint. No predictions enter sample selection. This
sample cannot evaluate implicit draws with no matching word. Blind scoring
fits ML on all development examples. Missing or duplicate answers fail.
Compare false positives, missed providers and abstentions before deciding
whether any automatic fallback is justified. Evaluate latency and costs on
the selected workload before deploying. No scoring weights are trained here.
