# Policy Grounding Checker

A small, stdlib-only Python tool that compares each sentence-like claim in an answer with the closest sentence in a policy. It returns `supported`, `uncertain`, `unsupported`, or `contradicted`, with a score, evidence sentence, and short reason.

## Run

```sh
python checker.py examples/policy.txt examples/uncertain.txt
python -m unittest -v
```

Example output:

```text
[UNCERTAIN] score=0.79  Members can renew a book once if no one else has requested it, and the renewal is available online.
  Evidence: Members can renew a book once if no one else has requested it.
  Reason: Some terms match (book, can, else, has, if, members, no, once, one, renew, requested), but the claim adds or changes details.
```

Sample inputs live in `examples/` against `examples/policy.txt`: `supported.txt`, `unsupported.txt`, `uncertain.txt`, and `contradicted.txt`.

## How it works

The checker splits on sentence punctuation, semicolons, and contrastive `, but` / `, however` boundaries. It ignores a small list of common words, then measures how much of each claim's remaining vocabulary appears in its best-matching policy sentence. A high-overlap match with a changed negation marker or a different number/unit is marked `contradicted`. Thresholds, negation markers, and stopwords are visible constants in `checker.py`.

## Demo

Open `docs/index.html` directly or publish the `docs` folder with GitHub Pages. Presets are embedded inline, so no server or network access is needed.

The JavaScript demo mirrors the Python rules and thresholds. Keeping two implementations in sync is a maintenance limitation: changes to tokenization, splitting, constants, or conflict handling need to be made in both places.

## Limits

This is a transparent lexical heuristic, not a language model or a proof of truth. It can miss paraphrases, be fooled by shared vocabulary, and misread scope or negation (especially when the wording differs). Exact-token matching also misses word forms (for example, `member` vs `members` and `renew` vs `renewal`), and the light stopword list lets words like `can`, `has`, and `if` count toward overlap scores. `uncertain` means there is a partial vocabulary match but not enough coverage to call the claim supported. A human should review important decisions.

## What I'd change

With more time, I would run the checker from a single shared rule set (instead of maintaining Python and JavaScript mirrors) and add lightweight semantic/paraphrase matching for borderline `uncertain` claims, along with better negation-scope handling.
