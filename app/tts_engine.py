"""Local Kokoro inference: hexgrad/Kokoro-82M-v1.1-zh + lang_code z."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

from config import settings

_pipeline: KPipeline | None = None


def get_pipeline() -> KPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = KPipeline(
            lang_code=settings.kokoro_lang_code,
            repo_id=settings.kokoro_repo_id,
        )
    return _pipeline


def synthesize_to_mp3(text: str, voice: str, speed: float, out_mp3: Path) -> None:
    pipeline = get_pipeline()
    generator = pipeline(
        text,
        voice=voice,
        speed=speed,
        split_pattern=r"\n+",
    )
    chunks: list[np.ndarray] = []
    for _gs, _ps, audio in generator:
        chunks.append(np.asarray(audio, dtype=np.float32))
    if not chunks:
        raise RuntimeError("No audio generated (empty output)")
    full = np.concatenate(chunks)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = tmp.name
    try:
        sf.write(wav_path, full, settings.sample_rate, subtype="PCM_16")
        proc = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                wav_path,
                "-codec:a",
                "libmp3lame",
                "-qscale:a",
                "4",
                str(out_mp3),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr or proc.stdout or "ffmpeg failed")
    finally:
        Path(wav_path).unlink(missing_ok=True)
