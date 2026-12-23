"""Fetch the two name cohorts from Wikidata with the queries of the paper (network; a few minutes).

Wikidata changes and the queries have no fixed order, so a new list differs a little from the lists of 13 December 2026.
The lists hold real people: keep them private and publish counts only.
Usage: python3 fetch_names.py C1|C2 <out.json> [limit]
"""
import json
import sys
import urllib.parse
import urllib.request

FILTER = 'SELECT ?p ?l WHERE {{ ?p wdt:P31 wd:Q5 ; {} ; rdfs:label ?l . FILTER(LANG(?l) = "en") }} LIMIT {}'
COHORTS = {"C1": ("wdt:P106 wd:Q82594", 30000),    # occupation: computer scientist
           "C2": ("wdt:P27 wd:Q17", 100000)}       # country of citizenship: Japan


def main(cohort, out, limit=None):
    clause, default = COHORTS[cohort]
    query = FILTER.format(clause, int(limit or default))
    req = urllib.request.Request("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": query}),
                                 headers={"Accept": "application/sparql-results+json", "User-Agent": "name-cohort-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        found = json.load(r)["results"]["bindings"]
    rows = [{"item": b["p"]["value"].rsplit("/", 1)[-1], "label": b["l"]["value"]} for b in found]
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"query": query, "rows": rows}, fh, ensure_ascii=False)
    print(f"{cohort}: {len(rows)} labels written to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
