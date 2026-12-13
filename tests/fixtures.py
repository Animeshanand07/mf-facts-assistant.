"""Small test corpus. TEST DATA ONLY: short excerpts written for unit tests, not used by the app."""
from __future__ import annotations

FIXTURE_CHUNKS = [
    {"chunk_id": "S02-000", "source_id": "S02", "scheme": "flexi_cap", "title": "HDFC Flexi Cap Fund - Direct Plan",
     "publisher": "HDFC Mutual Fund", "fetched": "2026-11-06",
     "url": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/direct",
     "text": "HDFC Flexi Cap Fund Direct Plan. TER 0.75 Including Additional Expenses and Goods and Service Tax on Management Fees, if any. "
             "Exit Load: In respect of each purchase of Units, an Exit Load of 1.00% is payable if Units are redeemed / switched-out within 1 year from the date of allotment. "
             "Minimum SIP amount is Rs 100. Benchmark NIFTY 500 Total Returns Index. Riskometer Very High."},
    {"chunk_id": "S04-000", "source_id": "S04", "scheme": "elss", "title": "HDFC ELSS Tax Saver - Direct Plan",
     "publisher": "HDFC Mutual Fund", "fetched": "2026-11-06",
     "url": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-elss-tax-saver/direct",
     "text": "HDFC ELSS Tax Saver Direct Plan. TER 1.20. Exit Load NIL. Lock-in 3 years. The scheme has a statutory lock in of 3 years and tax benefit. "
             "Minimum SIP amount is Rs 500. Benchmark NIFTY 500 Total Returns Index. Riskometer Very High."},
    {"chunk_id": "S03-000", "source_id": "S03", "scheme": "mid_cap", "title": "HDFC Mid Cap Fund - Direct Plan",
     "publisher": "HDFC Mutual Fund", "fetched": "2026-11-06",
     "url": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-mid-cap-fund/direct",
     "text": "HDFC Mid Cap Fund Direct Plan. TER 0.74. Exit Load: an Exit Load of 1.00% is payable if Units are redeemed / switched-out within 1 year from the date of allotment. "
             "Minimum SIP amount is Rs 100. Benchmark NIFTY Midcap 150 Index (Total Returns Index). Riskometer Very High."},
    {"chunk_id": "S01-000", "source_id": "S01", "scheme": "large_cap", "title": "HDFC Large Cap Fund - Direct Plan",
     "publisher": "HDFC Mutual Fund", "fetched": "2026-11-06",
     "url": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-large-cap-fund/direct",
     "text": "HDFC Large Cap Fund Direct Plan. TER 1.02. Exit Load: an Exit Load of 1.00% is payable if Units are redeemed/switched-out within 1 year from the date of allotment. "
             "Minimum SIP amount is Rs 100. Benchmark NIFTY 100 (Total Return Index). Riskometer Very High."},
    {"chunk_id": "S13-000", "source_id": "S13", "scheme": "general", "title": "How to get a capital gain statement",
     "publisher": "HDFC Mutual Fund", "fetched": "2026-11-06",
     "url": "https://www.hdfcfund.com/learn/blog/how-get-capital-gain-statement-mutual-fund-schemes-india",
     "text": "You can get a capital gain statement from the registrars CAMS or KFintech by entering your PAN and registered email and requesting a consolidated capital gains report. "
             "The report is sent to your email. You can also request a Consolidated Account Statement in the capital gains format."},
    {"chunk_id": "S15-000", "source_id": "S15", "scheme": "general", "title": "ELSS - SEBI Investor",
     "publisher": "SEBI", "fetched": "2026-11-06", "url": "https://investor.sebi.gov.in/elss.html",
     "text": "ELSS has a lock-in period of three years, which is the shortest among all tax-saving investment options under Section 80C."},
]
