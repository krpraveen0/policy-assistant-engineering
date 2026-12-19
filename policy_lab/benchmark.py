"""Score decisions against a checked-in synthetic behavior contract."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .core import Decision, Rule


@dataclass(frozen=True)
class Case:
    name: str
    topic: str
    audience: str | None
    as_of: date
    status: str
    evidence: tuple[str, ...]
    contains: str


DecisionFn = Callable[[str, str | None, date, tuple[Rule, ...]], Decision]


def load_cases(path: Path) -> tuple[Case, ...]:
    return tuple(Case(
        name=row["name"],
        topic=row["topic"],
        audience=row["audience"],
        as_of=date.fromisoformat(row["as_of"]),
        status=row["status"],
        evidence=tuple(row["evidence"]),
        contains=row["contains"],
    ) for row in json.loads(path.read_text(encoding="utf-8")))


def score(outcome: Decision, case: Case) -> tuple[str, ...]:
    failures = []
    if outcome.status != case.status:
        failures.append("status")
    if outcome.evidence != case.evidence:
        failures.append("evidence")
    if case.contains.casefold() not in outcome.message.casefold():
        failures.append("content")
    return tuple(failures)


def evaluate(
    engine: DecisionFn, cases: tuple[Case, ...], corpus: tuple[Rule, ...]
) -> list[tuple[str, tuple[str, ...]]]:
    return [
        (case.name, score(engine(case.topic, case.audience, case.as_of, corpus), case))
        for case in cases
    ]
