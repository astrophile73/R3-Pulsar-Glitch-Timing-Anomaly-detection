import hashlib
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "fetch_utmost", Path(__file__).resolve().parents[1] / "scripts" / "fetch_utmost.py"
)
fetch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch)


def test_git_blob_sha1_matches_git():
    # Values produced by `git hash-object` for an empty file and for "hello\n".
    assert fetch.git_blob_sha1(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    assert fetch.git_blob_sha1(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_manifest_format_and_exclusions(tmp_path):
    (tmp_path / "utmost" / "pulsars").mkdir(parents=True)
    (tmp_path / "utmost" / "pulsars" / "J0000+0000.tim").write_bytes(b"toa\n")
    (tmp_path / "README.md").write_text("not data")
    (tmp_path / "half.par.part").write_text("incomplete download")
    n = fetch.write_manifest(tmp_path)
    lines = (tmp_path / "MANIFEST.sha256").read_text().splitlines()
    assert n == 1 and len(lines) == 1
    assert lines[0] == f"{hashlib.sha256(b'toa\n').hexdigest()}  utmost/pulsars/J0000+0000.tim"
