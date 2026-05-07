#!/usr/bin/env python3
"""Shared engine for ecommerce short-video batch generation."""

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

import requests


class BatchEngine:
    def __init__(
        self,
        *,
        base_dir,
        log_file,
        base_url="https://ai.comfly.chat/v1",
        image_model="nano-banana-2",
        video_model="veo3.1-fast",
        control_image_model="gpt-image-2",
        image_size="2160x3840",
        max_retries=3,
        retry_delay=5,
        image_key_env="GRIBO_API_KEY",
        video_key_env="GRIBO_API_KEY_VIDEO",
    ):
        self.base_dir = Path(base_dir)
        self.output_dir = self.base_dir / "output"
        self.log_file = self.base_dir / log_file
        configured_base_url = (
            os.environ.get("JARVIS_BASE_URL")
            or os.environ.get("COMFLY_BASE_URL")
            or os.environ.get("ANTHROPIC_BASE_URL")
            or base_url
        ).rstrip("/")
        self.base_url = configured_base_url if configured_base_url.endswith("/v1") else f"{configured_base_url}/v1"
        self.image_edit_url = os.environ.get("JARVIS_IMAGE_EDIT_URL")
        self.image_model = image_model
        self.video_model = video_model
        self.control_image_model = control_image_model
        self.image_size = image_size
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.image_key = (
            os.environ.get(image_key_env)
            or os.environ.get("JARVIS_API_KEY")
            or os.environ.get("COMFLY_API_KEY")
            or os.environ.get("PROXY_IMAGE_KEY")
            or os.environ.get("ANTHROPIC_API_KEY")
        )
        self.video_key = os.environ.get(video_key_env) or self.image_key
        self._log_lock = Lock()

    def require_keys(self, need_video=True):
        missing = []
        if not self.image_key:
            missing.append("GRIBO_API_KEY")
        if need_video and not self.video_key:
            missing.append("GRIBO_API_KEY_VIDEO")
        if missing:
            names = ", ".join(missing)
            raise RuntimeError(f"Missing required environment variable(s): {names}")

    def log(self, msg, level="INFO"):
        line = f"[{time.strftime('%H:%M:%S')}] [{level}] {msg}"
        print(line, flush=True)
        with self._log_lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def load_b64(self, path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    def refs(self, *items):
        refs = []
        for item in items:
            if not item:
                continue
            if isinstance(item, (list, tuple)):
                refs.extend(self.refs(*item))
                continue
            if isinstance(item, Path) or isinstance(item, str):
                try:
                    candidate = Path(item)
                    if candidate.exists():
                        refs.append(self.load_b64(candidate))
                        continue
                except OSError:
                    pass
            if isinstance(item, str) and len(item) > 100:
                refs.append(item)
                continue
            output_path = self.output_dir / str(item)
            if output_path.exists():
                refs.append(self.load_b64(output_path))
                continue
            self.log(f"Reference image not found: {item}", "WARN")
        return refs

    def _image_content_parts(self, prompt, reference_images):
        parts = []
        for b64 in reference_images or []:
            parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
            })
        parts.append({"type": "text", "text": prompt + " Output as JPEG format."})
        return parts

    def _extract_image(self, content, output_path):
        jpg_path = str(output_path).replace(".png", ".jpg")
        match = re.search(r"data:image/[^;]+;base64,([A-Za-z0-9+/=]+)", content)
        if not match:
            match = re.search(r"^([A-Za-z0-9+/=]{100,})$", content.strip(), re.MULTILINE)
        if match:
            return self._write_image_bytes(base64.b64decode(match.group(1)), output_path)

        match_url = re.search(
            r"!\[.*?\]\((https?://[^\)]+\.(?:jpg|jpeg|png|webp)[^\)]*)\)",
            content,
            re.IGNORECASE,
        )
        if not match_url:
            match_url = re.search(
                r"(https?://\S+\.(?:jpg|jpeg|png|webp))(?:\s|$|\))",
                content,
                re.IGNORECASE,
            )
        if match_url:
            image_url = match_url.group(1)
            download = requests.get(image_url, timeout=60)
            download.raise_for_status()
            return self._write_image_bytes(download.content, output_path)

        return {"success": False, "error": "No image data found"}

    def _write_image_bytes(self, image_bytes, output_path):
        path = Path(str(output_path).replace(".png", ".jpg"))
        wants_jpeg = path.suffix.lower() in (".jpg", ".jpeg")
        is_png = image_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        if wants_jpeg and is_png and shutil.which("sips"):
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(image_bytes)
                tmp_path = Path(tmp.name)
            try:
                subprocess.run(
                    ["sips", "-s", "format", "jpeg", str(tmp_path), "--out", str(path)],
                    check=True,
                    capture_output=True,
                )
            finally:
                tmp_path.unlink(missing_ok=True)
        else:
            path.write_bytes(image_bytes)
        return {"success": True, "path": str(path)}

    def _extract_generated_image(self, result, output_path):
        if isinstance(result.get("data"), list):
            for item in result["data"]:
                if not isinstance(item, dict):
                    continue
                if isinstance(item.get("b64_json"), str):
                    return self._write_image_bytes(base64.b64decode(item["b64_json"]), output_path)
                if isinstance(item.get("url"), str):
                    download = requests.get(item["url"], timeout=300)
                    download.raise_for_status()
                    return self._write_image_bytes(download.content, output_path)
        return {"success": False, "error": "No generated image data found"}

    def _jarvis_edit_url(self):
        if self.image_edit_url:
            return self.image_edit_url
        if "own-jarvis.com" in self.base_url:
            return f"{self.base_url}/images/edits"
        return None

    def generate_image_edit(self, prompt, output_path, reference_images, model=None, size=None):
        self.require_keys(need_video=False)
        edit_url = self._jarvis_edit_url()
        if not edit_url:
            return {"success": False, "error": "Jarvis image edit URL is not configured"}

        temp_paths = []
        files = []
        try:
            for index, ref_b64 in enumerate(reference_images or [], 1):
                image_bytes = base64.b64decode(ref_b64)
                suffix = ".png" if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") else ".jpg"
                tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
                tmp.write(image_bytes)
                tmp.close()
                temp_path = Path(tmp.name)
                temp_paths.append(temp_path)
                mime = "image/png" if suffix == ".png" else "image/jpeg"
                files.append(("image", (f"reference_{index}{suffix}", open(temp_path, "rb"), mime)))

            payload = {
                "prompt": prompt,
                "model": model or self.image_model,
                "size": size or self.image_size,
            }
            headers = {
                "Accept": "application/json",
                "Authorization": f"Bearer {self.image_key}",
            }
            response = requests.post(edit_url, headers=headers, data=payload, files=files, timeout=600)
            result = response.json()
            if "error" in result:
                error = result["error"]
                return {"success": False, "error": error.get("message", str(error)) if isinstance(error, dict) else str(error)}
            return self._extract_generated_image(result, output_path)
        except Exception as exc:
            return {"success": False, "error": str(exc)}
        finally:
            for _, file_tuple in files:
                file_tuple[1].close()
            for temp_path in temp_paths:
                temp_path.unlink(missing_ok=True)

    def generate_control_image(self, prompt, output_path, reference_images=None, model=None, size=None):
        self.require_keys(need_video=False)
        refs = self.refs(reference_images or [])
        if refs:
            if self._jarvis_edit_url():
                return self.generate_image_edit(prompt, output_path, refs, model=model or self.control_image_model, size=size)
            original_model = self.image_model
            self.image_model = model or self.control_image_model
            try:
                return self.generate_image(prompt, output_path, refs)
            finally:
                self.image_model = original_model

        payload = {
            "model": model or self.control_image_model,
            "prompt": prompt,
            "n": 1,
            "size": size or self.image_size,
            "response_format": "b64_json",
        }
        headers = {"Authorization": f"Bearer {self.image_key}", "Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.base_url}/images/generations", headers=headers, json=payload, timeout=600)
            result = response.json()
            if "error" in result:
                return {"success": False, "error": result["error"].get("message", str(result["error"]))}
            return self._extract_generated_image(result, output_path)
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def control_image_with_retry(self, filename, prompt, references=None, model=None, size=None):
        output_path = self.output_dir / filename
        self.log(f"Generate control image: {filename}")
        result = {"success": False, "error": "Not started"}
        for attempt in range(1, self.max_retries + 1):
            result = self.generate_control_image(prompt, output_path, references, model=model, size=size)
            if result["success"]:
                self.log(f"Done: {filename}")
                return {"filename": filename, "success": True, "path": result.get("path")}
            self.log(f"Attempt {attempt} failed: {filename} - {result.get('error')}", "WARN")
            if attempt < self.max_retries:
                time.sleep(self.retry_delay * attempt)
        self.log(f"Failed: {filename}", "ERROR")
        return {"filename": filename, "success": False, "error": result.get("error")}

    def generate_image(self, prompt, output_path, reference_images=None):
        self.require_keys(need_video=False)
        if reference_images and self._jarvis_edit_url():
            return self.generate_image_edit(prompt, output_path, reference_images, model=self.image_model, size=self.image_size)
        payload = {
            "model": self.image_model,
            "messages": [{"role": "user", "content": self._image_content_parts(prompt, reference_images)}],
            "max_tokens": 8192,
        }
        headers = {"Authorization": f"Bearer {self.image_key}", "Content-Type": "application/json"}
        try:
            response = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=600)
            result = response.json()
            if "error" in result:
                return {"success": False, "error": result["error"].get("message", str(result["error"]))}
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            if not content:
                return {"success": False, "error": "Empty response"}
            return self._extract_image(content, output_path)
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def task_with_retry(self, filename, prompt, references=None):
        output_path = self.output_dir / filename
        self.log(f"Generate image: {filename}")
        refs = self.refs(references or [])
        result = {"success": False, "error": "Not started"}
        for attempt in range(1, self.max_retries + 1):
            result = self.generate_image(prompt, output_path, refs or None)
            if result["success"]:
                self.log(f"Done: {filename}")
                return {"filename": filename, "success": True, "path": result.get("path")}
            self.log(f"Attempt {attempt} failed: {filename} - {result.get('error')}", "WARN")
            if attempt < self.max_retries:
                time.sleep(self.retry_delay * attempt)
        self.log(f"Failed: {filename}", "ERROR")
        return {"filename": filename, "success": False, "error": result.get("error")}

    def run_phase(self, name, items, max_workers):
        self.log(f"\n{'=' * 55}\n{name} | {len(items)} items | {max_workers} workers\n{'=' * 55}")
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}
            for item in items:
                filename, prompt, *refs = item
                futures[executor.submit(self.task_with_retry, filename, prompt, refs[0] if refs else None)] = filename
            for future in as_completed(futures):
                results.append(future.result())
        success = sum(1 for r in results if r["success"])
        failed = [r["filename"] for r in results if not r["success"]]
        self.log(f"{name} complete: {success}/{len(items)}")
        if failed:
            self.log(f"Failed items: {failed}", "ERROR")
        return results, failed

    def _video_guardrails(self, shot_name, voiceover):
        rules = [
            "CONTINUITY AND LIP-SYNC SAFETY:",
            "- Match the uploaded first frame exactly for character, product, setting, lighting, and scale.",
            "- Keep the product stable and realistic; do not morph product shape, size, LEDs, logos, labels, or materials.",
            "- If there is spoken voiceover, lip movement must happen only while the line is being spoken.",
            "- After the voiceover ends, the presenter must close her mouth, hold a natural relaxed smile, and stop speaking.",
            "- The final 1.0-1.5 seconds must be a calm hold or gentle fade with closed mouth, no new words, no extra mouth opening, no repeated talking gesture.",
            "- Avoid exaggerated facial animation, distorted mouth shapes, duplicate faces, or unexpected extra speech.",
        ]
        if "cta" in shot_name.lower():
            rules.extend([
                "- CTA ending: finish on a closed-mouth friendly smile while holding or indicating the product.",
                "- Do not reopen the mouth after the recommendation line is complete.",
                "- After the final line, leave an unhurried natural beat, then fade smoothly to black; do not end abruptly.",
            ])
        if not voiceover:
            rules.append("- No dialogue and no lip-sync mouth movement.")
        return "\n".join(rules)

    def generate_video(self, shot_name, prompt, voiceover, image_path, voice_label="Voiceover"):
        self.require_keys(need_video=True)
        full_prompt = f'{prompt}\n\n{self._video_guardrails(shot_name, voiceover)}\n\n{voice_label}: "{voiceover}"'
        parts = [{"type": "text", "text": full_prompt}]
        if image_path and Path(image_path).exists():
            parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{self.load_b64(image_path)}"},
            })
        payload = {"model": self.video_model, "messages": [{"role": "user", "content": parts}]}
        headers = {"Authorization": f"Bearer {self.video_key}", "Content-Type": "application/json"}
        result = {"success": False, "error": "Not started"}
        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=300)
                result_json = response.json()
                if "error" in result_json:
                    err = result_json["error"].get("message", str(result_json["error"]))
                    result = {"success": False, "error": err}
                    self.log(f"Video attempt {attempt} failed: {shot_name} - {err}", "WARN")
                else:
                    content = result_json.get("choices", [{}])[0].get("message", {}).get("content", "")
                    match = re.search(r"\[download video\]\((https?://[^\)]+\.mp4[^\)]*)\)", content)
                    if match:
                        return {"success": True, "video_url": match.group(1), "shot": shot_name}
                    result = {"success": False, "error": "No video URL found"}
                    self.log(f"Video attempt {attempt} returned no URL: {shot_name}", "WARN")
            except Exception as exc:
                result = {"success": False, "error": str(exc)}
                self.log(f"Video attempt {attempt} exception: {shot_name} - {exc}", "WARN")
            if attempt < self.max_retries:
                time.sleep(self.retry_delay * attempt)
        return {"success": False, "error": result.get("error"), "shot": shot_name}

    def download_video(self, video_url, output_path):
        try:
            response = requests.get(video_url, timeout=300)
            response.raise_for_status()
            with open(output_path, "wb") as f:
                f.write(response.content)
            self.log(f"Downloaded video: {Path(output_path).name}")
            return True
        except Exception as exc:
            self.log(f"Download failed: {exc}", "ERROR")
            return False

    def run_video_phase(self, name, items, max_workers=7, voice_label="Voiceover"):
        self.log(f"\n{'=' * 55}\n{name} | {len(items)} items | {max_workers} workers\n{'=' * 55}")
        video_dir = self.output_dir / "video"
        video_dir.mkdir(exist_ok=True)

        def run_one(item):
            shot, prompt, voiceover, image_file = item
            output_path = video_dir / f"{shot}.mp4"
            self.log(f"Generate video: {shot}")
            result = self.generate_video(shot, prompt, voiceover, self.output_dir / image_file, voice_label=voice_label)
            if result["success"]:
                return {"shot": shot, "success": self.download_video(result["video_url"], output_path)}
            self.log(f"Video failed: {shot} - {result.get('error')}", "ERROR")
            return {"shot": shot, "success": False, "error": result.get("error")}

        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(run_one, item): item[0] for item in items}
            for future in as_completed(futures):
                results.append(future.result())
        success = sum(1 for r in results if r["success"])
        failed = [r["shot"] for r in results if not r["success"]]
        self.log(f"{name} complete: {success}/{len(results)}")
        if failed:
            self.log(f"Failed items: {failed}", "ERROR")
        return results, failed

    def concat_videos(self, shot_order, video_dir, output_path):
        video_dir = Path(video_dir)
        lines = []
        for shot in shot_order:
            mp4 = video_dir / f"{shot}.mp4"
            if mp4.exists():
                lines.append(f"file '{mp4.resolve()}'")
            else:
                self.log(f"Skip missing shot: {shot}", "WARN")
        if not lines:
            self.log("No video clips to concatenate", "ERROR")
            return False
        concat_list = video_dir / "_concat.txt"
        concat_list.write_text("\n".join(lines), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(output_path)]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            self.log(f"Final video: {output_path}")
            return True
        except subprocess.CalledProcessError as exc:
            self.log(f"ffmpeg failed: {exc.stderr.decode()}", "ERROR")
            return False

    def write_results(self, path, all_results, all_failed):
        Path(path).write_text(
            json.dumps({"results": all_results, "failed": all_failed}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
