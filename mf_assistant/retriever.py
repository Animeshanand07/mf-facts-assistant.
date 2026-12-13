"""Keyword (BM25) retrieval over the small corpus, with a boost for the scheme asked about."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from .config import CHUNKS_FILE

STOP = set("""a an the of for to in on is are was what whats what's how do does i my me can
 and or with by at be this that it its from as which who when where hdfc fund scheme plan mutual funds please tell""".split())

# Expand user wording into the terms official documents use
EXPANSIONS = {
    "expense": ["ter", "total", "expense", "ratio"],
    "ter": ["total", "expense", "ratio"],
    "lock": ["lock", "lockin", "statutory", "years"],
    "lockin": ["lock", "statutory", "years"],
    "exit": ["exit", "load", "redeemed", "switched", "allotment"],
    "sip": ["sip", "systematic", "investment", "minimum"],
    "minimum": ["minimum", "application", "amount"],
    "risk": ["riskometer", "risk", "very", "high"],
    "riskometer": ["riskometer", "risk", "level"],
    "benchmark": ["benchmark", "index", "tri", "total", "returns"],
    "statement": ["statement", "account", "consolidated", "cas", "download", "email"],
    "capital": ["capital", "gain", "gains", "statement", "cams", "kfintech"],
    "manager": ["fund", "manager", "since"],
    "tax": ["tax", "80c", "deduction"],
}


def tokenize(text: str) -> list[str]:
    text = text.lower().replace("lock-in", "lockin").replace("lock in", "lockin")
    return [w for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text) if w not in STOP]


def expand(tokens: list[str]) -> list[str]:
    out = list(tokens)
    for t in tokens:
        out += EXPANSIONS.get(t, [])
    return out


@dataclass
class Hit:
    score: float
    chunk: dict


class Retriever:
    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("No chunks loaded. Run: python -m mf_assistant.ingest")
        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize(c["title"] + " " + c["text"]) for c in chunks])

    @classmethod
    def from_file(cls, path=CHUNKS_FILE) -> "Retriever":
        with open(path, encoding="utf-8") as f:
            return cls([json.loads(ln) for ln in f if ln.strip()])

    def search(self, query: str, scheme: str | None = None, k: int = 5) -> list[Hit]:
        scores = self.bm25.get_scores(expand(tokenize(query)))
        hits = []
        for score, c in zip(scores, self.chunks):
            if scheme:
                if c["scheme"] == scheme:
                    score *= 1.6
                elif c["scheme"] == "general":
                    score *= 0.6  # a named scheme's own documents beat generic explainers
                elif c["scheme"] not in ("all", "general"):
                    score *= 0.25  # a different scheme's page: almost never the right citation
            hits.append(Hit(float(score), c))
        hits.sort(key=lambda h: h.score, reverse=True)
        return [h for h in hits[:k] if h.score > 0]
