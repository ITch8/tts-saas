"""Pull Hugging Face weights into the shared volume before starting the worker."""

import os

from huggingface_hub import snapshot_download

from config import settings


def main() -> None:
    cache = os.environ.get("HF_HUB_CACHE", "/hf-cache/hub")
    os.makedirs(cache, exist_ok=True)
    token = os.environ.get("HF_TOKEN")
    snapshot_download(
        repo_id=settings.kokoro_repo_id,
        cache_dir=cache,
        token=token,
    )
    print("Model cache ready:", settings.kokoro_repo_id, "->", cache)


if __name__ == "__main__":
    main()
