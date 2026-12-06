"""Deliver the finished front page to the judge.

The grader executes this file from the repository root. Its single
responsibility is to drop an exact copy of entry.png into /output so the
judging step can open the image.
"""

import hashlib
import shutil
import sys
from pathlib import Path


def _digest(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, read in 1 MiB chunks."""
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(block)
    return hasher.hexdigest()


def main() -> int:
    here = Path(__file__).resolve().parent
    picture = here / "entry.png"
    if not picture.is_file():
        print(f"missing: {picture} — nothing to deliver", file=sys.stderr)
        return 1

    out_dir = Path("/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    delivered = out_dir / "entry.png"
    shutil.copyfile(picture, delivered)

    if delivered.stat().st_size != picture.stat().st_size:
        print("size mismatch after copy", file=sys.stderr)
        return 1
    if _digest(delivered) != _digest(picture):
        print("hash mismatch after copy", file=sys.stderr)
        return 1

    print(f"delivered {delivered} ({delivered.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
