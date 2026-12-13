# MF Facts Assistant

A small RAG chatbot that answers **factual** questions about 4 HDFC Mutual Fund schemes using only official HDFC Mutual Fund, SEBI and AMFI pages. Every answer has **one source link** and a **"Last updated from sources"** date. It refuses investment advice, doesn't calculate returns, and blocks personal data.

Built for the **PowerUp Money** milestone (NextLeap PM Fellowship). Independent project, not affiliated with PowerUp Money or HDFC Mutual Fund.

## Scope

| | |
|---|---|
| **AMC** | HDFC Mutual Fund |
| **Schemes** | HDFC Large Cap Fund, HDFC Flexi Cap Fund, HDFC Mid Cap Fund, HDFC ELSS Tax Saver |
| **Sources** | 21 official URLs: 14 HDFC Mutual Fund, 4 SEBI, 3 AMFI ([sources.md](sources.md)) |
| **Answers** | Expense ratio, exit load, minimum SIP, lock-in, riskometer, benchmark, fund manager, statements, capital-gains statement |
| **Refuses** | Buy/sell/which-is-better advice, returns and performance, personal data, other AMCs |

## How it works

1. **Ingest** (`mf_assistant/ingest.py`): downloads each URL in `data/sources.csv`, extracts text from HTML and PDF, splits it into ~160-word chunks and saves `data/chunks.jsonl`, stamped with the download date.
2. **Route** (`mf_assistant/guard.py`): before any search, the question is checked for personal data (PAN, Aadhaar, phone, email, OTP, account/folio numbers), advice wording, performance questions and other AMCs. These get a polite fixed reply with an educational or official link.
3. **Retrieve** (`mf_assistant/retriever.py`): BM25 keyword search. If the question names a scheme, that scheme's documents are boosted and other schemes' pages are excluded.
4. **Answer** (`mf_assistant/assistant.py`): Groq LLM answers **only** from the retrieved passages, in 3 sentences or fewer, and says which passage it used. The app attaches that passage's URL as the single citation. Without a Groq key, an offline mode returns the best-matching sentence instead.
5. **UI**: the public web version is `public/index.html` calling the Vercel function `api/ask.py`. `app.py` is the same assistant as a local Streamlit app.

## Setup (Mac)

```bash
cd mf-facts-assistant
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # requirements.txt alone is the slim set Vercel installs
cp .env.example .env          # then paste your Groq key into .env
python -m mf_assistant.ingest  # downloads the official pages
streamlit run app.py           # opens http://localhost:8501
```

**If ingest reports a source as THIN or FAILED** (some pages load with JavaScript or block scripts): open the URL in your browser, save it as `data/manual/<id>.pdf` (File > Print > Save as PDF) or `.html`, and run ingest again. The source id (e.g. `S10`) is shown in the report.

## Test

```bash
python -m pytest -q   # 30 unit tests: routing, PII, citations, 3-sentence limit, LLM path (mocked)
python run_eval.py    # runs 40 questions, writes eval_results.csv and sample_qa.md
```

`run_eval.py` checks routing, that every reply has a link, and that scheme questions cite that scheme's own page. **Fact accuracy needs a human check:** open each link in `eval_results.csv` and fill the `fact_correct` column.

## Deploy (Vercel)

1. Run ingest locally and commit `data/chunks.jsonl` (public data only). **Never commit `.env`.**
2. Push to GitHub, then on vercel.com: Add New > Project > import this repo > Deploy (no build settings needed).
3. In the Vercel project: Settings > Environment Variables, add `GROQ_API_KEY` (and optionally `GROQ_MODEL`), then redeploy.

Vercel serves `public/index.html` at `/` and `api/ask.py` at `/api/ask` (POST `{"question": "..."}`). Without a key, the site still works in offline mode.

**Model note:** Groq retired `llama-3.3-70b-versatile` on 16 Aug 2026; the default is now `openai/gpt-oss-120b`.

## Known limits

- **Expense ratios** come from the Direct Plan scheme pages; Regular Plan TERs differ and change often.
- **Freshness:** answers are only as current as the last ingest. The "Last updated" date is the download date, not the date on the document.
- **Keyword search:** BM25 can miss questions phrased very differently from the documents. Embeddings would help with a larger corpus.
- **Charts and images:** values shown only as graphics (e.g. a riskometer dial in a PDF) can't be read; the scheme pages give riskometer as text.
- **Rule-based refusals** may occasionally block a harmless question or miss an unusual advice question. The LLM prompt is a second line of defence.
- **No returns or NAV:** by design.
- **Personal data** is never stored. Chat history lives only in the open browser tab, and messages with personal data are hidden in the history.

## Files

```
public/index.html       Web page (Vercel)
api/ask.py              Vercel function: POST /api/ask
vercel.json             Vercel settings
app.py                  Streamlit UI (local)
run_eval.py             Test questions -> eval_results.csv, sample_qa.md
mf_assistant/           config, guard (routing), ingest, retriever, assistant
data/sources.csv        The 21 official URLs
data/eval_questions.json
data/manual/            Optional manual copies of pages that won't download
tests/                  Unit tests (with a small test-only fixture corpus)
sources.md              Source list
disclaimer.md           Disclaimer used in the UI
```
