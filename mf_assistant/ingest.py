"""Download the official pages in data/sources.csv, extract text and save chunks.

Run:  python -m mf_assistant.ingest

If a page fails to download or comes back nearly empty (some pages load with
JavaScript), save it manually as data/manual/<id>.pdf / .html / .txt and run again.
"""
from __future__ import annotations
import csv
import io
import json
import re
import sys
from datetime import date

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from .config import CHUNKS_FILE, MANUAL_DIR, SOURCES_CSV

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9",
}
MIN_CHARS = 400
CHUNK_WORDS = 160
OVERLAP_WORDS = 40


def load_sources() -> list[dict]:
    with open(SOURCES_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pdf_to_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav", "form", "iframe"]):
        tag.decompose()
    text = soup.get_text("\n")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if len(ln) > 1)


def clean(text: str) -> str:
    text = text.replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def manual_text(sid: str) -> str | None:
    for ext in ("pdf", "html", "htm", "txt"):
        p = MANUAL_DIR / f"{sid}.{ext}"
        if p.exists():
            raw = p.read_bytes()
            if ext == "pdf":
                return pdf_to_text(raw)
            if ext == "txt":
                return raw.decode("utf-8", "ignore")
            return html_to_text(raw.decode("utf-8", "ignore"))
    return None


def fetch_text(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.raise_for_status()
    is_pdf = "pdf" in r.headers.get("content-type", "").lower() or url.lower().split("?")[0].endswith(".pdf")
    return pdf_to_text(r.content) if is_pdf else html_to_text(r.text)


def chunk(text: str) -> list[str]:
    words = text.split()
    if not words:
        return []
    out, step = [], CHUNK_WORDS - OVERLAP_WORDS
    for start in range(0, len(words), step):
        piece = words[start:start + CHUNK_WORDS]
        if len(piece) < 25 and out:
            break
        out.append(" ".join(piece))
    return out


def main() -> int:
    sources = load_sources()
    today = date.today().isoformat()
    records, report = [], []
    for s in sources:
        sid = s["id"]
        try:
            text = manual_text(sid)
            how = "manual file"
            if text is None:
                text = fetch_text(s["url"])
                how = "downloaded"
            text = clean(text)
        except Exception as e:  # keep going; report at the end
            report.append((sid, "FAILED", f"{type(e).__name__}: {e}"[:120]))
            continue
        status = "OK" if len(text) >= MIN_CHARS else "THIN"
        report.append((sid, status, f"{how}, {len(text):,} chars"))
        if status == "THIN":  # near-empty pages (JS-loaded tables, PDFs inside frames) only add noise
            continue
        for i, c in enumerate(chunk(text)):
            records.append({
                "chunk_id": f"{sid}-{i:03d}",
                "source_id": sid,
                "url": s["url"],
                "title": s["title"],
                "publisher": s["publisher"],
                "scheme": s["scheme"],
                "fetched": today,
                "text": c,
            })

    CHUNKS_FILE.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    print(f"\nSaved {len(records)} chunks from {len({r['source_id'] for r in records})} sources to {CHUNKS_FILE}\n")
    for sid, status, note in report:
        print(f"  {sid}  {status:6}  {note}")
    bad = [r for r in report if r[1] != "OK"]
    if bad:
        print("\nFix THIN/FAILED sources: open the URL in your browser, save it as "
              "data/manual/<id>.pdf (Print > Save as PDF) or .html, then run this again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
