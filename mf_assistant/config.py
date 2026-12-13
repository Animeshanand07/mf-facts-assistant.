"""Project settings: product, AMC, schemes and model."""
from __future__ import annotations
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOURCES_CSV = DATA / "sources.csv"
CHUNKS_FILE = DATA / "chunks.jsonl"
MANUAL_DIR = DATA / "manual"  # drop a PDF/HTML/TXT named <id>.<ext> here to override a download

PRODUCT_NAME = "PowerUp Money"  # the milestone product; change in one place
AMC_NAME = "HDFC Mutual Fund"

# Scheme key -> display name and phrases users might type
SCHEMES = {
    "large_cap": {
        "name": "HDFC Large Cap Fund",
        "aliases": ["large cap", "largecap", "large-cap", "top 100", "top100"],
        "page": "S01",
    },
    "flexi_cap": {
        "name": "HDFC Flexi Cap Fund",
        "aliases": ["flexi cap", "flexicap", "flexi-cap", "hdfc equity fund"],
        "page": "S02",
    },
    "mid_cap": {
        "name": "HDFC Mid Cap Fund",
        "aliases": ["mid cap", "midcap", "mid-cap", "mid cap opportunities"],
        "page": "S03",
    },
    "elss": {
        "name": "HDFC ELSS Tax Saver",
        "aliases": ["elss", "tax saver", "taxsaver", "tax-saver", "tax saving fund"],
        "page": "S04",
    },
}

# Educational links used in refusals (official, verified pages)
EDU_LINK_ADVICE = "https://www.mutualfundssahihai.com/en/what-riskometer-and-what-are-different-levels"
EDU_LINK_PII = "https://www.hdfcfund.com/services/consolidated-account-statement"

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
TOP_K = 5

DISCLAIMER = "Facts-only. No investment advice."
WELCOME = (
    f"Hi! I answer factual questions about 4 {AMC_NAME} schemes, using only official "
    "HDFC Mutual Fund, SEBI and AMFI pages. Every answer links its source."
)
EXAMPLE_QUESTIONS = [
    "What is the exit load of HDFC Flexi Cap Fund?",
    "What is the lock-in period of HDFC ELSS Tax Saver?",
    "How do I download my capital gains statement?",
]
