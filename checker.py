"""Small, deterministic policy-grounding checker."""
from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

SUPPORTED_THRESHOLD = 0.85
UNCERTAIN_THRESHOLD = 0.35
CONFLICT_OVERLAP_THRESHOLD = 0.50
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
    "it", "of", "on", "or", "that", "the", "their", "this", "to", "with", "your",
})
NEGATION_WORDS = frozenset({"not", "no", "never", "without", "cannot", "only"})
NUMBER_UNIT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(days?|weeks?|months?|years?|hours?|minutes?|business days?)\b", re.I)


@dataclass
class ClaimVerdict:
    claim: str
    verdict: str
    score: float
    evidence: Optional[str]
    reason: str


def split_sentences(text: str) -> list[str]:
    """Split at sentence punctuation, semicolons, and contrastive comma clauses."""
    chunks = re.split(r"(?<=[.!?])\s+|;\s*|,\s+but\s+|,\s+however\s+", text.strip(), flags=re.I)
    return [part.strip() for part in chunks if part.strip()]


def terms(text: str) -> set[str]:
    return {w.lower() for w in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)?|\d+(?:\.\d+)?", text)
            if w.lower() not in STOPWORDS}


def _negation_signature(text: str) -> set[str]:
    words = re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)?", text.lower())
    result = {w for w in words if w in NEGATION_WORDS}
    if any(w.startswith("non-") for w in words):
        result.add("non-")
    return result


def _number_units(text: str) -> set[tuple[str, str]]:
    return {(number, re.sub(r"s$", "", unit.lower())) for number, unit in NUMBER_UNIT_RE.findall(text)}


def check_answer(policy: str, answer: str) -> list[dict]:
    policy_sentences = split_sentences(policy)
    results: list[dict] = []
    for claim in split_sentences(answer):
        claim_terms = terms(claim)
        best_sentence: Optional[str] = None
        best_coverage = 0.0
        best_overlap = 0.0
        best_shared: set[str] = set()
        for sentence in policy_sentences:
            sent_terms = terms(sentence)
            shared = claim_terms & sent_terms
            coverage = len(shared) / len(claim_terms) if claim_terms else 0.0
            overlap = len(shared) / len(claim_terms | sent_terms) if claim_terms or sent_terms else 0.0
            if (coverage, overlap) > (best_coverage, best_overlap):
                best_sentence, best_coverage, best_overlap, best_shared = sentence, coverage, overlap, shared

        evidence_terms = terms(best_sentence or "")
        reason = "No meaningful terms matched the policy." if not best_shared else f"Matched terms: {', '.join(sorted(best_shared))}."
        verdict = "unsupported"
        score = round(best_coverage, 2)
        if best_sentence and best_overlap >= CONFLICT_OVERLAP_THRESHOLD:
            policy_neg = _negation_signature(best_sentence)
            claim_neg = _negation_signature(claim)
            policy_nums = _number_units(best_sentence)
            claim_nums = _number_units(claim)
            if policy_neg != claim_neg and bool(policy_neg or claim_neg):
                verdict, reason = "contradicted", "High-overlap match reverses a policy negation or limitation."
                score = round(max(best_coverage, best_overlap), 2)
            elif policy_nums and claim_nums and policy_nums.isdisjoint(claim_nums):
                verdict, reason = "contradicted", "High-overlap match gives a conflicting number or unit."
                score = round(max(best_coverage, best_overlap), 2)
            elif best_coverage >= SUPPORTED_THRESHOLD:
                verdict = "supported"
            elif best_coverage >= UNCERTAIN_THRESHOLD:
                verdict, reason = "uncertain", f"Some terms match ({', '.join(sorted(best_shared))}), but the claim adds or changes details."
        elif best_coverage >= SUPPORTED_THRESHOLD:
            verdict = "supported"
        elif best_coverage >= UNCERTAIN_THRESHOLD:
            verdict, reason = "uncertain", f"Some terms match ({', '.join(sorted(best_shared))}), but the claim adds or changes details."
        results.append(asdict(ClaimVerdict(claim, verdict, score, best_sentence, reason)))
    return results


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python checker.py <policy> <answer>", file=sys.stderr)
        return 2
    policy_path, answer_path = map(Path, argv[1:])
    results = check_answer(policy_path.read_text(encoding="utf-8"), answer_path.read_text(encoding="utf-8"))
    for item in results:
        print(f"[{item['verdict'].upper()}] score={item['score']:.2f}  {item['claim']}")
        print(f"  Evidence: {item['evidence'] or 'None'}")
        print(f"  Reason: {item['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
