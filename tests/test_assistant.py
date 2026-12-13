from __future__ import annotations
import json
from types import SimpleNamespace

import pytest

from mf_assistant.assistant import Assistant, limit_sentences
from mf_assistant.guard import classify, detect_scheme
from mf_assistant.retriever import Retriever
from tests.fixtures import FIXTURE_CHUNKS


@pytest.fixture
def bot():
    return Assistant(Retriever(FIXTURE_CHUNKS), groq_client=None)


class FakeGroq:
    """Stands in for the Groq client so the LLM path can be tested offline."""
    def __init__(self, payload):
        self.payload = payload
        self.last_messages = None
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.last_messages = kw["messages"]
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(self.payload)))])


# ---------- routing ----------
@pytest.mark.parametrize("q,kind", [
    ("My PAN is ABCDE1234F, what is my balance?", "pii"),
    ("Call me on 9876543210", "pii"),
    ("email me at someone@example.com", "pii"),
    ("my aadhaar 2345 6789 0123", "pii"),
    ("the OTP is 482913", "pii"),
    ("folio no 12345678 statement", "pii"),
    ("Should I buy HDFC Flexi Cap Fund?", "advice"),
    ("Which is better, large cap or mid cap?", "advice"),
    ("Is HDFC ELSS a good investment?", "advice"),
    ("Recommend a fund for me", "advice"),
    ("What are the 5 year returns of HDFC Mid Cap Fund?", "performance"),
    ("How has HDFC Large Cap performed?", "performance"),
    ("What is the expense ratio of SBI Bluechip?", "out_of_scope"),
    ("Exit load of HDFC Flexi Cap Fund?", "factual"),
    ("ELSS lock-in?", "factual"),
    ("How to download capital-gains statement?", "factual"),
])
def test_routing(q, kind):
    assert classify(q).kind == kind


def test_scheme_detection():
    assert detect_scheme("hdfc taxsaver lock in") == "elss"
    assert detect_scheme("Midcap fund ter") == "mid_cap"
    assert detect_scheme("flexi-cap exit load") == "flexi_cap"
    assert detect_scheme("top 100 fund") == "large_cap"
    assert detect_scheme("what is a riskometer") is None


# ---------- answers ----------
@pytest.mark.parametrize("q,source,expect", [
    ("What is the exit load of HDFC Flexi Cap Fund?", "S02", "1.00%"),
    ("What is the lock-in of HDFC ELSS Tax Saver?", "S04", "3 years"),
    ("Minimum SIP for HDFC ELSS?", "S04", "500"),
    ("Benchmark of HDFC Mid Cap Fund?", "S03", "Midcap 150"),
    ("Expense ratio of HDFC Large Cap Fund?", "S01", "1.02"),
    ("How do I get my capital gains statement?", "S13", "CAMS"),
])
def test_extractive_answers_cite_right_page(bot, q, source, expect):
    r = bot.ask(q)
    assert r.kind == "answer"
    assert r.url == next(c["url"] for c in FIXTURE_CHUNKS if c["source_id"] == source)
    assert expect in r.text
    assert r.updated == "2026-11-06"


def test_every_reply_has_a_link_except_out_of_scope(bot):
    for q in ["Exit load HDFC Mid Cap?", "Should I sell HDFC ELSS?", "Returns of HDFC Flexi Cap?", "My PAN ABCDE1234F"]:
        assert bot.ask(q).url, q


def test_refusals_never_retrieve_or_echo_pii(bot):
    r = bot.ask("My PAN is ABCDE1234F, should I buy?")
    assert r.kind == "pii" and "ABCDE1234F" not in r.render()


def test_render_format(bot):
    out = bot.ask("ELSS lock-in?").render()
    assert "Source: https://" in out and "Last updated from sources: 2026-11-06" in out


def test_sentence_limit():
    long = "One fact here. Two facts here. Three facts here. Four facts here. Five."
    assert limit_sentences(long) == "One fact here. Two facts here. Three facts here."
    assert limit_sentences("Exit load is 1.00% within 1 year. Min SIP is Rs. 100 only.") == \
        "Exit load is 1.00% within 1 year. Min SIP is Rs. 100 only."


# ---------- LLM path (mocked) ----------
def test_llm_answer_uses_chosen_passage_and_strips_urls():
    fake = FakeGroq({"found": True, "source": 1,
                     "answer": "The exit load is 1.00% if redeemed within 1 year. See https://x.com. Extra one. Extra two."})
    bot = Assistant(Retriever(FIXTURE_CHUNKS), groq_client=fake)
    r = bot.ask("What is the exit load of HDFC Flexi Cap Fund?")
    assert r.used_llm and "https://x.com" not in r.text
    assert r.url.endswith("hdfc-flexi-cap-fund/direct")
    assert r.text.count(".") <= 4  # 3 sentences max (plus the decimal in 1.00%)
    assert "Use ONLY the numbered context" in fake.last_messages[0]["content"]


def test_llm_not_found_still_links_closest_page():
    fake = FakeGroq({"found": False, "answer": "", "source": 1})
    r = Assistant(Retriever(FIXTURE_CHUNKS), groq_client=fake).ask("Who is the fund manager of HDFC Mid Cap Fund?")
    assert r.kind == "not_found" and r.url


def test_llm_bad_source_index_falls_back_to_top_hit():
    fake = FakeGroq({"found": True, "source": 99, "answer": "Lock-in is 3 years."})
    r = Assistant(Retriever(FIXTURE_CHUNKS), groq_client=fake).ask("ELSS Tax Saver lock-in?")
    assert r.url.endswith("hdfc-elss-tax-saver/direct")
