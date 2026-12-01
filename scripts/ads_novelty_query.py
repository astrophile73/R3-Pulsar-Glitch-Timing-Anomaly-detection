"""Novelty check on NASA ADS: the G0 query, run reproducibly.

Needs a personal ADS API token (free): https://ui.adsabs.harvard.edu -> Account -> Settings -> API Token.
Never commit the token. Pass it through the environment:

    export ADS_API_TOKEN=...            # in your shell only
    python scripts/ads_novelty_query.py

Writes results/literature/ads_query.json (queries, counts, records) and prints a short table.
Every record still has to be screened by reading its abstract; keyword hits decide nothing.
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.adsabs.harvard.edu/v1/search/query"
ML = '("neural network" OR "machine learning" OR "deep learning" OR convolutional OR LSTM OR autoencoder OR transformer OR "random forest" OR "anomaly detection")'
QUERIES = {
    "abstract": f'abs:"glitch" abs:("pulsar" OR "neutron star") abs:{ML} year:2015-2026',
    "fulltext": f'full:"glitch" full:"timing residuals" full:{ML} year:2015-2026 collection:astronomy',
    "cites_melatos2020": f"citations(bibcode:2020ApJ...896...78M) full:{ML}",
    "cites_dunn2022": f'citations(doi:"10.1093/mnras/stac551") full:{ML}',
}
FIELDS = "bibcode,title,author,year,doi,identifier,abstract"


def search(q: str, token: str, rows: int = 200) -> dict:
    url = f"{API}?{urllib.parse.urlencode({'q': q, 'fl': FIELDS, 'rows': rows, 'sort': 'date desc'})}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["response"]


def main() -> int:
    token = os.environ.get("ADS_API_TOKEN")
    if not token:
        print("Set ADS_API_TOKEN first (see the docstring).", file=sys.stderr)
        return 1
    out = {"date": date.today().isoformat(), "queries": {}}
    for name, q in QUERIES.items():
        resp = search(q, token)
        out["queries"][name] = {"q": q, "numFound": resp["numFound"], "docs": resp["docs"]}
        print(f"{name:18s} {resp['numFound']:5d}")
    path = Path(__file__).resolve().parents[1] / "results" / "literature" / "ads_query.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
