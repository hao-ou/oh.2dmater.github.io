"""Import a journal DOI, or run with --refresh to update the registered citations."""

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

CATALOG = Path(__file__).resolve().parents[1] / "data" / "doi-publications.json"


def normalize_doi(value):
    value = value.strip()
    if value.lower().startswith(("https://", "http://")):
        path = unquote(urlsplit(value).path)
        match = re.search(r"/(10\.\d{4,9}/.+)$", path, re.I)
        value = match.group(1) if match else ""
    doi = value.lower().removeprefix("doi:").strip()
    if not re.fullmatch(r"10\.\d{4,9}/[^\s]+", doi):
        raise ValueError(f"Invalid DOI: {value}")
    return doi


def clean(value):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).split())


# Crossref can wrap a chemical formula in MathML; stripping its tags
# alone would render it as separate tokens (for example, "Mn 3 Si 2").
_MATHML = re.compile(r"<mml:math\b[^>]*>(.*?)</mml:math>", re.DOTALL)
_FORMULA_TERM = re.compile(
    r"<mml:msub>\s*<mml:mi>\s*([A-Z][a-z]?)\s*</mml:mi>"
    r"\s*<mml:mn>\s*([0-9]+)\s*</mml:mn>\s*</mml:msub>\s*"
)
_SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def clean_title(value):
    def replace_formula(match):
        body = match.group(1).strip().removeprefix("<mml:mrow>").removesuffix("</mml:mrow>").strip()
        terms = _FORMULA_TERM.findall(body)
        if terms and not _FORMULA_TERM.sub("", body).strip():
            return "".join(symbol + number.translate(_SUBSCRIPTS) for symbol, number in terms)
        return match.group(0)

    return clean(_MATHML.sub(replace_formula, str(value or "")))


def citation(work, doi):
    if work.get("type") != "journal-article" or normalize_doi(work["DOI"]) != doi:
        raise ValueError(f"Expected a journal article for {doi}")
    authors = []
    for author in work.get("author", []):
        parts = (author.get("given"), author.get("family"), author.get("suffix"))
        authors.append(clean(author.get("name") or " ".join(filter(None, parts))))
    dates = {}
    for key in ("published-online", "published-print", "published", "accepted"):
        parts = work.get(key, {}).get("date-parts", [[]])[0]
        if parts and parts[0]:
            dates[key] = "-".join([str(parts[0]), *(f"{n:02d}" for n in parts[1:])])
    record = {
        "title": clean_title(next(iter(work.get("title", [])), "")),
        "journal": clean(next(iter(work.get("container-title", [])), "")),
        "author": " and ".join(filter(None, authors)),
        **dates,
    }
    if not all(record.get(key) for key in ("title", "journal", "author")) or not dates:
        raise ValueError(f"Incomplete Crossref metadata for {doi}")
    for source, target in (("volume", "volume"), ("issue", "number"), ("page", "pages"),
                           ("article-number", "article_number")):
        value = clean(work.get(source))
        if value.lower() not in ("", "n/a", "na", "none", "ahead of print"):
            record[target] = value
    return record


def fetch(doi):
    url = "https://api.crossref.org/works/" + quote(doi, safe="/")
    request = Request(url, headers={"User-Agent": "HaoOu-Publications/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        return citation(json.load(response)["message"], doi)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--refresh", action="store_true")
    args.add_argument("--doi", type=normalize_doi)
    options = parser.parse_args()
    records = json.loads(CATALOG.read_text(encoding="utf-8")) if CATALOG.exists() else {}
    for doi in (list(records) if options.refresh else [options.doi]):
        # Partial later deposits must not erase known volume, dates or pagination.
        records[doi] = {**records.get(doi, {}), **fetch(doi)}
    content = json.dumps(records, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if not CATALOG.exists() or CATALOG.read_text(encoding="utf-8") != content:
        CATALOG.parent.mkdir(exist_ok=True)
        temp = CATALOG.with_suffix(".tmp")
        temp.write_text(content, encoding="utf-8")
        temp.replace(CATALOG)


if __name__ == "__main__":
    main()
