"""Experiment 2: what is a token?

Run:  uv run python experiments/day01/02_tokens.py

A model does not read letters or words. Text is cut into 'tokens' (common words are one
token, rare words are split into pieces). This script counts tokens for a few texts.

What to notice:
- English: roughly 1 token for every 4 characters.
- Malayalam: many more tokens for the same meaning. Non-English text costs more and fills
  the context window faster.
- A real policy wording PDF (40-60 pages) is tens of thousands of tokens. Remember this
  number on Day 3.
"""

from claimcheck.llm import MODEL, get_client

client = get_client()

samples = {
    "English sentence": "Room rent is payable up to 1% of the sum insured per day.",
    "Same in Malayalam": "മുറി വാടക പ്രതിദിനം ഇൻഷ്വർ ചെയ്ത തുകയുടെ 1% വരെ നൽകും.",
    "Insurance jargon": "Proportionate deduction applies to associated medical expenses.",
    "Policy-sized text (1 clause x 300)": (
        "Expenses related to the treatment of a Pre-Existing Disease are excluded until "
        "the expiry of 36 months of continuous coverage. "
    )
    * 300,
}

for name, text in samples.items():
    tokens = client.models.count_tokens(model=MODEL, contents=text).total_tokens
    print(f"{name:38} chars={len(text):6}  tokens={tokens:6}  chars/token={len(text) / tokens:.1f}")
