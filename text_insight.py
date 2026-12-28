"""Text Insight Studio: extractive summary, keywords, and action items.

A small, dependency-free, rule-based tool. It does not use a language model:
summaries are sentences selected from the original text, and action items are
matched with transparent patterns. Everything runs locally.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOPWORDS = {
    "a", "about", "above", "after", "again", "all", "also", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "could", "did", "do",
    "does", "doing", "down", "during", "each", "few", "for", "from", "further",
    "had", "has", "have", "having", "he", "her", "here", "hers", "him", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "just", "me", "more",
    "most", "my", "no", "nor", "not", "now", "of", "off", "on", "once", "only",
    "or", "other", "our", "out", "over", "own", "same", "she", "should", "so",
    "some", "such", "than", "that", "the", "their", "them", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "until",
    "up", "very", "was", "we", "were", "what", "when", "where", "which",
    "while", "who", "whom", "why", "will", "with", "would", "you", "your",
}

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")

ACTION_PATTERNS = [
    re.compile(r"\b(?:TODO|Action(?: item)?)\s*[:\-]\s*([^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b([A-Z][a-z]+ will [^.!?\n]+)"),
    re.compile(r"\b((?:We|I|You|The team) (?:need to|must|should) [^.!?\n]+)", re.IGNORECASE),
    re.compile(r"\b(Please [^.!?\n]+)", re.IGNORECASE),
]


@dataclass
class Insight:
    summary: list[str]
    keywords: list[str]
    action_items: list[str]
    word_count: int
    sentence_count: int
    reading_minutes: float


def tokenize(text: str) -> list[str]:
    return [word.lower().strip("'-") for word in WORD_RE.findall(text)]


def content_words(text: str) -> list[str]:
    return [w for w in tokenize(text) if len(w) > 2 and w not in STOPWORDS]


def split_sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    parts = [part.strip() for part in SENTENCE_RE.split(normalized) if part.strip()]
    return parts


def extract_keywords(text: str, limit: int = 8) -> list[str]:
    counts = Counter(content_words(text))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


def summarize(text: str, sentence_limit: int = 3) -> list[str]:
    sentences = split_sentences(text)
    if sentence_limit < 1:
        raise ValueError("sentence_limit must be at least 1")
    if len(sentences) <= sentence_limit:
        return sentences

    frequencies = Counter(content_words(text))
    if not frequencies:
        return sentences[:sentence_limit]
    max_frequency = max(frequencies.values())

    scored: list[tuple[float, int, str]] = []
    for index, sentence in enumerate(sentences):
        words = content_words(sentence)
        if not words:
            continue
        score = sum(frequencies[word] / max_frequency for word in words)
        score /= math.sqrt(len(words))
        # Earlier sentences usually carry context; give a small, bounded bonus.
        score *= 1.0 + 0.15 / (index + 1)
        scored.append((score, index, sentence))

    chosen = sorted(scored, reverse=True)[:sentence_limit]
    return [sentence for _, _, sentence in sorted(chosen, key=lambda item: item[1])]


def _clean_action(raw: str) -> str:
    action = raw.strip().strip("-*• ").rstrip(".")
    if not action:
        return ""
    return action[0].upper() + action[1:] + "."


def extract_action_items(text: str, limit: int = 10) -> list[str]:
    actions: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines() or [text]:
        for pattern in ACTION_PATTERNS:
            for match in pattern.finditer(line):
                action = _clean_action(match.group(1))
                key = action.lower()
                if action and key not in seen:
                    seen.add(key)
                    actions.append(action)
                    if len(actions) >= limit:
                        return actions
    return actions


def analyze(text: str, sentence_limit: int = 3) -> Insight:
    if not text or not text.strip():
        raise ValueError("Please provide some text to analyze.")
    words = tokenize(text)
    sentences = split_sentences(text)
    return Insight(
        summary=summarize(text, sentence_limit=sentence_limit),
        keywords=extract_keywords(text),
        action_items=extract_action_items(text),
        word_count=len(words),
        sentence_count=len(sentences),
        reading_minutes=round(max(len(words) / 200, 0.1), 1) if words else 0.0,
    )


def build_markdown_report(insight: Insight, title: str = "Text Insight Report") -> str:
    summary = " ".join(insight.summary) if insight.summary else "_No summary available._"
    keywords = ", ".join(insight.keywords) if insight.keywords else "_None found._"
    actions = (
        "\n".join(f"- [ ] {item}" for item in insight.action_items)
        if insight.action_items
        else "_No action items detected._"
    )
    average = (
        round(insight.word_count / insight.sentence_count, 1)
        if insight.sentence_count
        else 0
    )
    return (
        f"# {title}\n\n"
        f"## Summary\n\n{summary}\n\n"
        f"## Keywords\n\n{keywords}\n\n"
        f"## Action items\n\n{actions}\n\n"
        f"## Reading stats\n\n"
        f"- Words: {insight.word_count}\n"
        f"- Sentences: {insight.sentence_count}\n"
        f"- Average words per sentence: {average}\n"
        f"- Estimated reading time: {insight.reading_minutes} minutes\n\n"
        f"_Generated locally by Text Insight Studio. The summary is extractive: "
        f"every summary sentence comes from the original text._\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Summarize text, extract keywords and action items, and write a Markdown report."
    )
    parser.add_argument("input", nargs="?", help="Text file to analyze. Reads stdin when omitted.")
    parser.add_argument("-n", "--sentences", type=int, default=3,
                        help="Maximum number of summary sentences (default: 3).")
    parser.add_argument("-o", "--output", help="Write the Markdown report to this file.")
    args = parser.parse_args(argv)

    try:
        text = Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.read()
        report = build_markdown_report(analyze(text, sentence_limit=args.sentences))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
