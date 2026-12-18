#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run multiple sprite generation jobs in ONE single TeneT GPU batch (`gen-image --batch -`)."""
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_BIN = Path.home() / ".local" / "bin" / "gen-image"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: tenet_batch_gen.py <jobs.json | ->", file=sys.stderr)
        return 2
    raw = sys.stdin.read() if sys.argv[1] == "-" else Path(sys.argv[1]).read_text(encoding="utf-8")
    jobs = json.loads(raw)
    if not isinstance(jobs, list) or not jobs:
        print("Expected a non-empty JSON array of {prompt, out, size?, refs?, transparent?}", file=sys.stderr)
        return 2
    bin_path = Path(os.environ.get("TENET_GEN_IMAGE_BIN") or DEFAULT_BIN)
    if not bin_path.exists():
        print(f"gen-image not found at {bin_path}", file=sys.stderr)
        return 1
    for j in jobs:
        Path(j["out"]).resolve().parent.mkdir(parents=True, exist_ok=True)
        j["out"] = str(Path(j["out"]).resolve())
        if j.get("refs"):
            j["refs"] = [str(Path(r).resolve()) for r in j["refs"]]
    proc = subprocess.run([str(bin_path), "--batch", "-"], input=json.dumps(jobs), text=True)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
