"""Route the question, retrieve, answer in 3 sentences or fewer, and attach one citation."""
from __future__ import annotations
import json
import os
import re
from dataclasses import dataclass, field

from .config import EDU_LINK_ADVICE, EDU_LINK_PII, GROQ_MODEL, SCHEMES, TOP_K
from .guard import classify
from .retriever import Hit, Retriever, expand, tokenize

SCHEME_WORDS = {"large", "mid", "midcap", "flexi", "cap", "elss", "saver", "taxsaver", "direct", "top", "100", "regular"}

SYSTEM_PROMPT = """You are a facts-only assistant for mutual fund scheme information.
Rules:
- Use ONLY the numbered context passages. Never use outside knowledge.
- Find the exact fact asked (expense ratio, exit load, minimum SIP, lock-in, riskometer, benchmark, statements, etc.).
- Answer in at most 3 short sentences. Plain, neutral wording. No opinions, no recommendations, no return figures.
- If an expense ratio comes from a Direct Plan page, say it is for the Direct Plan.
- Do not write URLs; the app adds the source link.
- If the passages do not contain the answer, set "found" to false.
Reply as JSON only: {"found": true|false, "answer": "...", "source": <passage number you used>}"""


@dataclass
class Reply:
    kind: str
    text: str
    url: str | None = None
    updated: str | None = None
    used_llm: bool = False
    debug: list = field(default_factory=list)

    def render(self) -> str:
        parts = [self.text]
        if self.url:
            parts.append(f"Source: {self.url}")
        if self.updated:
            parts.append(f"Last updated from sources: {self.updated}")
        return "\n\n".join(parts)


def limit_sentences(text: str, n: int = 3) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    # split on sentence ends followed by a capital letter, so "Rs. 100" and "1.00%" stay intact
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    return " ".join(parts[:n]).strip()


def strip_urls(text: str) -> str:
    return re.sub(r"https?://\S+", "", text).strip()


class Assistant:
    def __init__(self, retriever: Retriever, groq_client=None):
        self.retriever = retriever
        self.client = groq_client
        if self.client is None and os.getenv("GROQ_API_KEY"):
            from groq import Groq
            self.client = Groq(api_key=os.environ["GROQ_API_KEY"])
        self._page_by_scheme = {}
        for c in retriever.chunks:
            self._page_by_scheme.setdefault(c["source_id"], c)

    # ---------- refusals ----------
    def _scheme_page(self, scheme: str | None) -> tuple[str | None, str | None]:
        if not scheme:
            return None, None
        c = self._page_by_scheme.get(SCHEMES[scheme]["page"])
        return (c["url"], c["fetched"]) if c else (None, None)

    def ask(self, question: str) -> Reply:
        route = classify(question)
        if route.kind == "pii":
            return Reply("pii",
                         f"Please don't share personal details like a {route.detail}. I don't need them, and I don't store them. "
                         "For anything about your own folio or statements, use the official HDFC Mutual Fund service page.",
                         url=EDU_LINK_PII)
        if route.kind == "advice":
            return Reply("advice",
                         "I can only share facts, not investment advice, so I can't say whether to buy, sell or choose a fund. "
                         "AMFI's riskometer guide explains how scheme risk levels work.",
                         url=EDU_LINK_ADVICE)
        if route.kind == "performance":
            url, updated = self._scheme_page(route.scheme)
            name = SCHEMES[route.scheme]["name"] if route.scheme else "the scheme"
            return Reply("performance",
                         f"I don't calculate or compare returns. Please see the official page for {name} for its performance data.",
                         url=url or "https://www.hdfcfund.com/explore/mutual-funds",
                         updated=updated)
        if route.kind == "out_of_scope":
            names = ", ".join(s["name"] for s in SCHEMES.values())
            return Reply("out_of_scope", f"I only cover these HDFC Mutual Fund schemes: {names}.")

        # ---------- factual: retrieve then answer ----------
        hits = self.retriever.search(question, route.scheme, k=TOP_K)
        if route.scheme:  # never let another scheme's page answer a question about this one
            hits = [h for h in hits if h.chunk["scheme"] in (route.scheme, "all", "general")] or hits
        if not hits:
            return Reply("not_found", "I couldn't find that in the official sources I use. Try asking about expense ratio, exit load, minimum SIP, lock-in, riskometer, benchmark or statements.")
        if self.client:
            try:
                return self._answer_llm(question, hits)
            except Exception as e:  # network/model errors fall back to the offline answer
                reply = self._answer_extractive(question, hits)
                reply.debug.append(f"LLM error: {type(e).__name__}: {e}"[:200])
                return reply
        return self._answer_extractive(question, hits)

    def _answer_llm(self, question: str, hits: list[Hit]) -> Reply:
        context = "\n\n".join(f"[{i}] ({h.chunk['title']})\n{h.chunk['text']}" for i, h in enumerate(hits, 1))
        resp = self.client.chat.completions.create(
            model=GROQ_MODEL,
            temperature=0,
            max_tokens=1200,  # gpt-oss thinks before answering; its reasoning counts toward this limit
            extra_body={"reasoning_effort": "low"},
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
            ],
        )
        data = json.loads(resp.choices[0].message.content)
        if not data.get("found") or not data.get("answer"):
            top = hits[0].chunk
            return Reply("not_found", "I couldn't find that fact in my official sources. The closest official page is linked below.",
                         url=top["url"], updated=top["fetched"], used_llm=True)
        try:
            idx = int(data.get("source", 1)) - 1
            chosen = hits[idx].chunk if 0 <= idx < len(hits) else hits[0].chunk
        except (TypeError, ValueError):
            chosen = hits[0].chunk
        text = limit_sentences(strip_urls(data["answer"]))
        return Reply("answer", text, url=chosen["url"], updated=chosen["fetched"], used_llm=True,
                     debug=[h.chunk["chunk_id"] for h in hits])

    def _answer_extractive(self, question: str, hits: list[Hit]) -> Reply:
        """Offline fallback: return the most relevant sentence(s) from the top passages."""
        # score sentences on the topic words only, not the scheme name every sentence shares
        q = set(expand(tokenize(question))) - SCHEME_WORDS
        best, best_score, best_chunk = "", -1.0, hits[0].chunk
        for rank, h in enumerate(hits):
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", h.chunk["text"]):
                if len(sent) < 8:
                    continue
                overlap = len(q & set(tokenize(sent)))
                score = overlap - rank * 1.0
                if score > best_score:
                    best, best_score, best_chunk = sent, score, h.chunk
        text = limit_sentences(best or hits[0].chunk["text"][:300], 2)
        return Reply("answer", text, url=best_chunk["url"], updated=best_chunk["fetched"],
                     debug=[h.chunk["chunk_id"] for h in hits])
