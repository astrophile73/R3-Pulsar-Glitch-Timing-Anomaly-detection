"""Task 1.1: download the latest UTMOST and ATNF data and record exactly what was downloaded.

    python scripts/fetch_utmost.py            # first download; later runs only report
    python scripts/fetch_utmost.py --update   # replace local data with the latest versions

What it does:
1. UTMOST DR1: finds the latest commit of the release on GitHub and downloads the
   .par/.tim/.clk files, README and LICENSE from that commit.
2. ATNF: downloads psrcat_pkg.tar.gz and extracts psrcat.db, glitch.db, psrcat_ref.
3. Writes data/raw/SNAPSHOT.yaml (UTMOST commit, ATNF version, date) and
   data/raw/MANIFEST.sha256 (a checksum per file). Both are committed to git, so
   every result can name the data it came from, and any change of data shows up
   in `git diff`.

Without --update, existing data are never replaced: the script only tells you
whether a newer version exists upstream. One study or release = one snapshot.
"""

import argparse
import hashlib
import io
import json
import shutil
import sys
import tarfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SNAPSHOT = RAW / "SNAPSHOT.yaml"
NOT_IN_MANIFEST = {"MANIFEST.sha256", "README.md", "SNAPSHOT.yaml"}


def http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "psrglitch-fetch"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------- UTMOST ----------

def utmost_latest(cfg: dict) -> dict:
    """Latest commit (sha, date) of the release branch."""
    api = f"https://api.github.com/repos/{cfg['repo']}/commits/{cfg['branch']}"
    c = json.loads(http_get(api))
    return {"commit": c["sha"], "commit_date": c["commit"]["author"]["date"]}


def fetch_utmost(cfg: dict, commit: str) -> int:
    tree_api = f"https://api.github.com/repos/{cfg['repo']}/git/trees/{commit}?recursive=1"
    tree = json.loads(http_get(tree_api))
    paths = [e["path"] for e in tree["tree"] if e["type"] == "blob"
             and (e["path"].endswith(tuple(cfg["keep_suffixes"])) or e["path"] in cfg["keep_files"])]
    out = ROOT / cfg["out_dir"]

    def get_one(path: str) -> None:
        url = f"https://raw.githubusercontent.com/{cfg['repo']}/{commit}/{urllib.parse.quote(path)}"
        dest = out / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(http_get(url))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(get_one, paths))
    return len(paths)


# ---------- ATNF ----------

def atnf_version(psrcat_db: bytes) -> str:
    """Catalogue version from the first line of psrcat.db, e.g. '#CATALOGUE 2.9.0' -> '2.9.0'."""
    first = psrcat_db.split(b"\n", 1)[0].decode().strip()
    return first.split()[-1] if first.startswith("#CATALOGUE") else "unknown"


def fetch_atnf(cfg: dict) -> dict:
    blob = http_get(cfg["url"])
    out = ROOT / cfg["out_dir"]
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for name in cfg["files"]:
            data = tar.extractfile(f"psrcat_tar/{name}").read()  # read only the files we need
            (out / name).write_bytes(data)
    return {"url": cfg["url"], "version": atnf_version((out / "psrcat.db").read_bytes()),
            "package_sha256": hashlib.sha256(blob).hexdigest()}


# ---------- record ----------

def write_manifest(raw_dir: Path) -> int:
    """SHA-256 of every data file under raw_dir, in `sha256sum -c` format, sorted by path."""
    files = sorted(p for p in raw_dir.rglob("*") if p.is_file()
                   and p.relative_to(raw_dir).as_posix() not in NOT_IN_MANIFEST)
    lines = [f"{sha256_file(p)}  {p.relative_to(raw_dir).as_posix()}" for p in files]
    (raw_dir / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    return len(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Download the latest UTMOST and ATNF data.")
    ap.add_argument("--update", action="store_true", help="replace local data with the latest versions")
    ap.add_argument("--config", default=str(ROOT / "configs" / "data.yaml"))
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())

    latest = utmost_latest(cfg["utmost"])
    have = yaml.safe_load(SNAPSHOT.read_text()) if SNAPSHOT.exists() else None

    if have and not args.update:
        same = have["utmost"]["commit"] == latest["commit"]
        print(f"Local snapshot from {have['fetched']}: UTMOST {have['utmost']['commit'][:10]}, "
              f"ATNF {have['atnf']['version']}.")
        print("UTMOST is up to date." if same else
              f"UTMOST has a newer commit {latest['commit'][:10]} ({latest['commit_date']}).")
        print("Nothing changed. Use --update to download the latest versions.")
        return 0

    for sub in (cfg["utmost"]["out_dir"], cfg["atnf"]["out_dir"]):
        shutil.rmtree(ROOT / sub, ignore_errors=True)  # a new snapshot starts clean
    n_utmost = fetch_utmost(cfg["utmost"], latest["commit"])
    atnf = fetch_atnf(cfg["atnf"])
    snapshot = {
        "fetched": date.today().isoformat(),
        "utmost": {"repo": cfg["utmost"]["repo"], **latest, "files": n_utmost},
        "atnf": {**atnf, "files": list(cfg["atnf"]["files"])},
    }
    SNAPSHOT.write_text(yaml.safe_dump(snapshot, sort_keys=False))
    n = write_manifest(RAW)
    print(f"UTMOST {latest['commit'][:10]} ({latest['commit_date'][:10]}): {n_utmost} files")
    print(f"ATNF psrcat {atnf['version']}: {len(cfg['atnf']['files'])} files")
    print(f"Recorded in data/raw/SNAPSHOT.yaml and MANIFEST.sha256 ({n} files). Commit both.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
