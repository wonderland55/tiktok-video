#!/usr/bin/env python3
"""Generate BGM with a local ACE-Step API server and optionally download it."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from urllib.parse import urljoin

import requests


DEFAULT_PROMPT = (
    "Instrumental only, no vocals, no lyrics. Warm cozy outdoor home garden commercial "
    "background music for a solar garden light ad. Soft acoustic guitar, gentle marimba, "
    "light hand percussion, warm ambient pads, premium lifestyle commercial feeling, "
    "calm evening patio mood, optimistic, clean, smooth continuous background music, "
    "no dramatic breaks."
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--output", required=True)
    parser.add_argument("--duration", type=float, default=56.04)
    parser.add_argument("--poll-seconds", type=float, default=10)
    parser.add_argument("--timeout-minutes", type=float, default=45)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    base_url = args.base_url.rstrip("/") + "/"
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "prompt": args.prompt,
        "lyrics": "",
        "audio_duration": args.duration,
        "audio_format": output_path.suffix.lstrip(".") or "mp3",
        "thinking": False,
        "use_format": False,
        "inference_steps": 8,
        "guidance_scale": 7.0,
        "batch_size": 1,
        "use_random_seed": True,
        "vocal_language": "en",
        "model": "acestep-v15-turbo",
    }
    response = requests.post(urljoin(base_url, "release_task"), json=payload, timeout=60)
    response.raise_for_status()
    created = response.json()
    if created.get("code") != 200:
        raise RuntimeError(f"release_task failed: {created}")
    task_id = created["data"]["task_id"]
    print(f"task_id={task_id}", flush=True)

    deadline = time.time() + args.timeout_minutes * 60
    while time.time() < deadline:
        time.sleep(args.poll_seconds)
        query = requests.post(urljoin(base_url, "query_result"), json={"task_id_list": [task_id]}, timeout=60)
        query.raise_for_status()
        data = query.json()
        if data.get("code") != 200:
            raise RuntimeError(f"query_result failed: {data}")
        item = data["data"][0]
        status = item.get("status")
        print(f"status={status}", flush=True)
        if status == 0:
            continue
        if status == 2:
            raise RuntimeError(f"ACE-Step task failed: {item}")
        if status == 1:
            results = json.loads(item["result"])
            result = results[0] if isinstance(results, list) else results
            audio_url = result["file"]
            download_url = urljoin(base_url, audio_url.lstrip("/"))
            audio = requests.get(download_url, timeout=300)
            audio.raise_for_status()
            output_path.write_bytes(audio.content)
            print(str(output_path), flush=True)
            return 0

    raise TimeoutError(f"Timed out waiting for ACE-Step task {task_id}")


if __name__ == "__main__":
    raise SystemExit(main())
