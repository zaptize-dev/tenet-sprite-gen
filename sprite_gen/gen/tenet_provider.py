# SPDX-License-Identifier: Apache-2.0
"""TeneT local image provider (`gen --provider tenet`) backed by `~/.local/bin/gen-image --batch -` (Qwen-Image-2.1-Turbo)."""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from .base import (
    GEN_TIMEOUT_SECONDS,
    PROVIDER_TENET,
    TRANSPARENCY_CHROMA,
    GenRequest,
    ProviderRun,
    publish_png,
)

WHO = "tenet-gen"
DEFAULT_BIN = Path.home() / ".local" / "bin" / "gen-image"

ASPECT_SIZES = {
    "1:1": "1024x1024",
    "16:9": "1024x576",
    "9:16": "576x1024",
    "4:3": "1024x768",
    "3:4": "768x1024",
    "3:2": "1024x672",
    "2:3": "672x1024",
    "21:9": "1152x512",
}


def _snap32(val: int) -> int:
    return max(256, int(round(val / 32.0)) * 32)


def _resolve_size(request: GenRequest) -> str:
    if request.size:
        parts = request.size.lower().split("x")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            return f"{_snap32(int(parts[0]))}x{_snap32(int(parts[1]))}"
        return request.size
    if request.aspect_ratio and request.aspect_ratio in ASPECT_SIZES:
        return ASPECT_SIZES[request.aspect_ratio]
    return "1024x1024"


class TenetProvider:
    name = PROVIDER_TENET
    transparency = TRANSPARENCY_CHROMA
    vision = False

    def inspect_facing(self, path: Path, workdir: Path) -> tuple[str, dict]:
        raise SystemExit(f"{WHO}: local vision check is handled by TeneT's view_image tool")

    def inspect_image(self, path: Path, workdir: Path, prompt: str, *, label: str = "vision check") -> tuple[str, dict]:
        raise SystemExit(f"{WHO}: local vision check is handled by TeneT's view_image tool")

    def generate(self, request: GenRequest, workdir: Path) -> ProviderRun:
        if request.native_alpha:
            raise SystemExit(f"{WHO}: use chroma-key mode (--alpha-mode chroma) for crisp sprite extraction")
        bin_path = Path(os.environ.get("TENET_GEN_IMAGE_BIN") or DEFAULT_BIN)
        if not bin_path.exists():
            raise SystemExit(f"{WHO}: local image engine not found at {bin_path}")

        size = _resolve_size(request)
        out_path = request.raw.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        job: dict = {
            "prompt": request.prompt,
            "out": str(out_path),
            "size": size,
        }
        if request.refs:
            job["refs"] = [str(Path(r).resolve()) for r in request.refs]
        payload = json.dumps([job])

        t0 = time.monotonic()
        proc = subprocess.run(
            [str(bin_path), "--batch", "-"],
            input=payload,
            text=True,
            capture_output=True,
            cwd=str(workdir),
            timeout=GEN_TIMEOUT_SECONDS,
        )
        elapsed = round(time.monotonic() - t0, 2)
        if proc.returncode != 0 or not out_path.exists():
            err = (proc.stderr or proc.stdout or "").strip()[-800:]
            raise SystemExit(f"{WHO}: gen-image failed (exit {proc.returncode}): {err}")

        # Re-verify PNG via publish_png contract
        data = out_path.read_bytes()
        publish_png(data, out_path, label=WHO)
        return ProviderRun(
            provider=self.name,
            elapsed_seconds=elapsed,
            model=request.model or "qwen-image-2.1-turbo",
            extra={"transport": "tenet-gen-image-batch", "size": size},
        )
