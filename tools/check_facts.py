"""Online provenance check for facts (opt-in; validate.py stays offline and never calls this).

  python tools/check_facts.py <run>       fetch every fact's source_url and look for its quoted wording on the page

For each fact in plan.json: fetch source_url (30 s timeout, follows redirects), drop scripts/styles/tags, decode
entities, collapse whitespace, casefold, and look for source_quote (or text when there is no quote). Prints OK,
NOT FOUND or UNREACHABLE per fact. Exit 1 when any fact is not found on its page or its page cannot be fetched:
fix the fact, its wording or its URL; never keep a number that cannot be read on its source page.
"""
import html, json, re, sys
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (compatible; ContentForge/1.2 fact check)"}
QUOTES = (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
          ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " "))


def norm(text):
    text = html.unescape(str(text or ""))
    for a, b in QUOTES:
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip().lower()


def page_text(url):
    """Visible text of a page, normalised; raises on a network or HTTP error."""
    import httpx
    r = httpx.get(url, timeout=30, follow_redirects=True, headers=UA)
    if r.status_code >= 400:
        raise RuntimeError(f"answered {r.status_code}")
    body = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", r.text)
    return norm(re.sub(r"(?s)<[^>]+>", " ", body))


def check(run):
    run = Path(run)
    plan = json.loads((run / "plan.json").read_text(encoding="utf-8"))
    facts, bad = plan.get("facts", []), 0
    for f in facts:
        quote = f.get("source_quote") or f.get("text") or ""
        try:
            page = page_text(f["source_url"])
        except Exception as e:
            print(f"UNREACHABLE {f['id']}: {f['source_url']} ({str(e)[:100]})"); bad += 1; continue
        if quote.strip() and norm(quote) in page:
            print(f"OK          {f['id']}: '{quote[:60]}' found on {f['source_url']}")
        else:
            print(f"NOT FOUND   {f['id']}: '{quote[:60]}' is not on {f['source_url']}"); bad += 1
    print(f"{'OK' if not bad else 'ERROR':7} facts: {len(facts) - bad}/{len(facts)} found on their source pages")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__); sys.exit(1)
    sys.exit(check(sys.argv[1]))
