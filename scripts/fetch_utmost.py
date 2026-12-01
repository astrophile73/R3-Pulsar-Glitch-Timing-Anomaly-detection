"""Task 1.1: fetch the raw inputs for Phase 1 and write the checksum manifest.

Steps, in order:
1. UTMOST DR1: list the files in the release at the pinned commit (one GitHub
   API call). Keep .par/.tim/.clk plus README.md and LICENSE, and download each
   one from raw.githubusercontent.com at that same commit.
2. Verify every download. Git identifies each file by a SHA-1 of its bytes
   (the "blob" hash). We recompute that hash locally and compare it with the
   commit's file list, so a corrupted or changed file cannot slip in.
3. ATNF: copy psrcat.db, glitch.db and psrcat_ref from the unpacked psrcat
   package, refusing any file whose SHA-256 differs from configs/data.yaml.
4. Write data/raw/MANIFEST.sha256 for everything under data/raw/.

Safe to re-run: files already present and correct are skipped. A file that is
present but different is an error and is never silently overwritten, because
data/raw/ is immutable.

Usage, from the repository root:
    python scripts/fetch_utmost.py [--config configs/data.yaml]
Then verify independently:
    cd data/raw && sha256sum -c --quiet MANIFEST.sha256
"""

import argparse
import hashlib
import json
import shutil
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TREE_API = "https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1"
RAW_URL = "https://raw.githubusercontent.com/{repo}/{commit}/{path}"
NOT_IN_MANIFEST = {"MANIFEST.sha256", "README.md"}  # top-level files of data/raw itself


def http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "psrglitch-fetch"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def git_blob_sha1(data: bytes) -> str:
    """The hash git stores for a file: SHA-1 of 'blob <size>\\0' + content."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def list_release(cfg: dict) -> list[dict]:
    """Entries (path, git sha) of the files to fetch, taken from the pinned commit."""
    tree = json.loads(http_get(TREE_API.format(repo=cfg["repo"], commit=cfg["commit"])))
    if tree.get("truncated"):
        raise RuntimeError("GitHub returned a truncated file list; cannot guarantee completeness")
    suffixes = tuple(cfg["keep_suffixes"])
    return [
        e for e in tree["tree"]
        if e["type"] == "blob" and (e["path"].endswith(suffixes) or e["path"] in cfg["keep_files"])
    ]


def fetch_one(entry: dict, cfg: dict, out_dir: Path) -> str:
    dest = out_dir / entry["path"]
    if dest.exists():
        if git_blob_sha1(dest.read_bytes()) == entry["sha"]:
            return "kept"
        raise RuntimeError(f"{dest} exists but differs from commit {cfg['commit'][:10]}. "
                           "data/raw is immutable: find out why before deleting it.")
    url = RAW_URL.format(repo=cfg["repo"], commit=cfg["commit"], path=urllib.parse.quote(entry["path"]))
    data = http_get(url)
    if git_blob_sha1(data) != entry["sha"]:
        raise RuntimeError(f"hash mismatch for {entry['path']}: download corrupted or source changed")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")  # write then rename: no half-written files
    tmp.write_bytes(data)
    tmp.replace(dest)
    return "downloaded"


def fetch_utmost(cfg: dict) -> None:
    entries = list_release(cfg)
    counts = {s.lstrip("."): sum(e["path"].endswith(s) for e in entries) for s in cfg["keep_suffixes"]}
    if counts != cfg["expected_counts"]:
        raise RuntimeError(f"file counts {counts} differ from expected {cfg['expected_counts']}")
    out_dir = ROOT / cfg["out_dir"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        status = list(pool.map(lambda e: fetch_one(e, cfg, out_dir), entries))
    print(f"UTMOST @ {cfg['commit'][:10]}: {len(entries)} files "
          f"({status.count('downloaded')} downloaded, {status.count('kept')} already present), {counts}")


def copy_atnf(cfg: dict) -> None:
    src_dir = (ROOT / cfg["source_dir"]).resolve()
    out_dir = ROOT / cfg["out_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, expected in cfg["files"].items():
        dest = out_dir / name
        if dest.exists():
            if sha256_file(dest) != expected:
                raise RuntimeError(f"{dest} exists but its SHA-256 differs from configs/data.yaml")
            continue
        src = src_dir / name
        if not src.exists():
            raise FileNotFoundError(f"{src} not found: unpack psrcat_pkg.tar.gz there first")
        if sha256_file(src) != expected:
            raise RuntimeError(f"{src} SHA-256 differs from configs/data.yaml: different catalogue version?")
        shutil.copy2(src, dest)
    print(f"ATNF psrcat {cfg['version']}: {len(cfg['files'])} files verified in {cfg['out_dir']}")


def write_manifest(raw_dir: Path) -> int:
    """SHA-256 of every data file under raw_dir, in `sha256sum -c` format, sorted by path."""
    files = sorted(
        p for p in raw_dir.rglob("*")
        if p.is_file() and not p.name.endswith(".part")
        and p.relative_to(raw_dir).as_posix() not in NOT_IN_MANIFEST
    )
    lines = [f"{sha256_file(p)}  {p.relative_to(raw_dir).as_posix()}" for p in files]
    (raw_dir / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    return len(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=str(ROOT / "configs" / "data.yaml"))
    args = parser.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())
    try:
        fetch_utmost(cfg["utmost"])
        copy_atnf(cfg["atnf"])
    except Exception as exc:  # report one clear line, never a half-finished manifest
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    n = write_manifest(RAW)
    print(f"Manifest: {n} files in {(RAW / 'MANIFEST.sha256').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
