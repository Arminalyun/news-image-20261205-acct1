"""Place entry.png into /output for grading, checking the copy byte for byte."""

from hashlib import sha256 as _sha256
from pathlib import Path as _Path
import sys as _sys


def _grade_entry():
    folder = _Path(__file__).resolve().parent
    origin = folder / "entry.png"
    if origin.exists() is False:
        print("cannot grade: entry.png is not beside main.py", file=_sys.stderr)
        _sys.exit(1)
    payload = origin.read_bytes()
    destination = _Path("/output") / "entry.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    if destination.read_bytes() != payload:
        print("verification failed: /output/entry.png differs from entry.png", file=_sys.stderr)
        _sys.exit(1)
    print("graded entry.png ready at /output/entry.png: "
          f"{len(payload)} bytes, sha256 {_sha256(payload).hexdigest()}")


_grade_entry()
