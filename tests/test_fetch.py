import hashlib
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "fetch_utmost", Path(__file__).resolve().parents[1] / "scripts" / "fetch_utmost.py"
)
fetch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch)


def test_atnf_version_from_first_line():
    assert fetch.atnf_version(b"#CATALOGUE 2.9.0\n# more\n") == "2.9.0"
    assert fetch.atnf_version(b"no header\n") == "unknown"


def test_manifest_format_and_exclusions(tmp_path):
    (tmp_path / "utmost" / "pulsars").mkdir(parents=True)
    (tmp_path / "utmost" / "pulsars" / "J0000+0000.tim").write_bytes(b"toa\n")
    for name in ("README.md", "SNAPSHOT.yaml"):
        (tmp_path / name).write_text("not data")
    n = fetch.write_manifest(tmp_path)
    lines = (tmp_path / "MANIFEST.sha256").read_text().splitlines()
    assert n == 1
    assert lines == [f"{hashlib.sha256(b'toa\n').hexdigest()}  utmost/pulsars/J0000+0000.tim"]
