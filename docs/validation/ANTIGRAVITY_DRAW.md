# Antigravity brief · blind draw review v1

Pull main, read AGENTS.md and PROGRESS.md, then check open PRs #30 and
#31 and the latest benchmark branch feat/card-understanding-benchmark.
Use a separate feature branch off main and a draft PR. No merges without joint review.

Prioritize card understanding before R5 and ratings. Codex owns parser
experiments. You own independent review and counterexamples. Review #30 and
#31 for actor, optionality and alternative costs. Record concrete failures.
Leave parser code, simulator, API, ratings and UI unchanged.

## Independent review

1. Record the benchmark commit. Use a private copy of
   [draw_review.csv](../../engine/benchmarks/draw_review.csv) on the benchmark
   branch, or export the same records with text from engine using
   `python -m benchmarks.draw_study oracle.jsonl.gz --blind > review.json`.
   Use the December 14 Oracle snapshot pinned in mechanics_audit.json. For
   a different local source, resolve by Oracle ID and check the SHA-256 of
   UTF-8 normalized front text, trimmed before the first // separator.
   Flag mismatches and resolve against the pinned source before scoring.
2. Keep the two reviewers blind to each other's labels and all predictions.
   Request a second human review. If unavailable, report single-review status
   and defer adjudication. Keep labels and raw Oracle data out of Git.
3. Answer one question per card. Can a front-face spell or ability directly
   cause its controller to draw at least one card in any legal situation?
   Count self-targeting, shared draws, intrinsic keywords and conditional
   draws. Exclude opponent-only draws, draw restrictions, replacement-only
   effects, putting a card into hand without drawing, and actions on separate
   objects such as Clues. Ignore unrelated external effects. For a triggered
   ability, distinguish the condition from what it instructs players to do.
4. Fill label with true or false. Preserve IDs, names and hashes. Mark
   uncertainty in notes and leave the label empty until adjudication. Record
   agreement before adjudication and resolve differences with cited evidence.
   Freeze the code and reconciled labels before sharing results. Run
   `python -m benchmarks.draw_study oracle.jsonl.gz --score answers.csv`
   or supply the labeled JSON export. Do not tune on this sample afterward.
5. Report sample size, commit, disagreements, unresolved cases and
   recommendations in docs/validation/ and update PROGRESS.md. Leave a
   fresh evaluation set for future iterations.
