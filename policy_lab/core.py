"""Evidence retrieval and explicit, date-scoped policy resolution."""

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    source: str
    topic: str
    audience: str
    effective: date
    title: str
    text: str
    replaces: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    status: str
    message: str
    evidence: tuple[str, ...] = ()


def load_rules(path: Path) -> tuple[Rule, ...]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    rules: dict[str, Rule] = {}
    for row in rows:
        rule = Rule(
            source=row["source"],
            topic=row["topic"],
            audience=row["audience"],
            effective=date.fromisoformat(row["effective"]),
            title=row["title"],
            text=row["text"],
            replaces=tuple(row.get("replaces", [])),
        )
        if rule.source in rules:
            raise ValueError(f"duplicate source ID: {rule.source}")
        rules[rule.source] = rule
    for rule in rules.values():
        for old_id in rule.replaces:
            old = rules.get(old_id)
            if (
                old is None
                or (old.topic, old.audience) != (rule.topic, rule.audience)
                or old.effective >= rule.effective
            ):
                raise ValueError(f"invalid replacement: {rule.source} -> {old_id}")
    return tuple(rules.values())


def terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def retrieve(query: str, corpus: tuple[Rule, ...], limit: int = 3) -> list[dict]:
    """Return matching source excerpts, with stable ordering for tied scores."""
    if limit < 1:
        raise ValueError("limit must be positive")
    query_terms = terms(query)
    ranked = []
    for rule in corpus:
        matched = query_terms & terms(f"{rule.title} {rule.text}")
        if matched:
            ranked.append({
                "source": rule.source,
                "scope": rule.audience,
                "effective": rule.effective.isoformat(),
                "score": len(matched),
                "text": rule.text,
            })
    return sorted(ranked, key=lambda row: (-row["score"], row["source"]))[:limit]


def decide(topic: str, audience: str | None, as_of: date, corpus: tuple[Rule, ...]) -> Decision:
    topic_rules = tuple(rule for rule in corpus if rule.topic == topic and rule.effective <= as_of)
    if not topic_rules:
        return Decision("escalate", "No effective source for this topic. Ask the workshop coordinator.")
    if audience is None and any(rule.audience != "*" for rule in topic_rules):
        return Decision("clarify", "Which workshop track or attendance mode applies?")

    scoped = tuple(rule for rule in topic_rules if rule.audience == audience)
    applicable = scoped or tuple(rule for rule in topic_rules if rule.audience == "*")
    if not applicable:
        return Decision("escalate", "No source applies to this audience. Ask the workshop coordinator.")

    superseded = {older for rule in applicable for older in rule.replaces}
    current = tuple(sorted(
        (rule for rule in applicable if rule.source not in superseded),
        key=lambda rule: rule.source,
    ))
    if len(current) != 1:
        return Decision(
            "escalate",
            "Policy sources disagree or lack an explicit precedence rule.",
            tuple(rule.source for rule in current),
        )

    selected = current[0]
    return Decision("answer", selected.text, (selected.source,))


def first_match(topic: str, audience: str | None, as_of: date, corpus: tuple[Rule, ...]) -> Decision:
    """Teaching baseline that returns the first source matching the topic."""
    for rule in corpus:
        if rule.topic == topic:
            return Decision("answer", rule.text, (rule.source,))
    return Decision("escalate", "No source matches the topic.")
