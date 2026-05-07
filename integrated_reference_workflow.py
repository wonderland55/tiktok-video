#!/usr/bin/env python3
"""Integrated-reference ecommerce video workflow.

Workflow:
1. Write and lock the voiceover/script plan before any visual generation.
2. Use gpt-image-2 to create a white-background product reference sheet with
   multiple angles, proportions, material, logos/text, labels, and detail callouts.
3. Use gpt-image-2 to create one integrated visual reference that locks character,
   scene, product, lighting, palette, and product detail.
4. Use the product sheet plus integrated reference to generate each shot's first frame.
5. Use each first frame with veo3.1 to generate video clips.
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from ecommerce_video_engine import BatchEngine


ROOT_DIR = Path(__file__).resolve().parent


DEFAULT_CONFIG = {
    "product_id": "yoga_pants_integrated",
    "title": "High-waist yoga pants UGC ad",
    "voice_label": "Voiceover (natural energetic female voice)",
    "final_video": "yoga_pants_integrated_FINAL.mp4",
    "product_identity_rules": """STRICT PRODUCT CONSISTENCY RULES:
- Treat the uploaded white-background product reference sheet as the only source of truth for the yoga pants.
- Any pants held in the model's hands, worn on her body, stretched in close-up, or shown as a product detail must be the exact same product.
- The hand-held product must clearly be yoga leggings, not loose trousers, not sweatpants, not wide-leg pants, not a fabric panel.
- Preserve the same high-rise waistband height, waistband width, center front seam placement, crotch seam shape, inner seam, ankle taper, full leg length, matte compression fabric, and plain/no-logo state from the product sheet.
- If the model is wearing the product while also holding a second pair, both pairs must match exactly in cut, fabric, seams, waistband, leg taper, and proportions.
- Do not invent logos, text, labels, pockets, drawstrings, buttons, zippers, pleats, wide hems, or trouser-style construction.
""",
    "product_references": [
        "瑜伽裤_batch/output/0c_product_pants.jpg",
    ],
    "product_reference_sheet": {
        "filename": "00_product_reference_sheet.jpg",
        "prompt": """Create ONE white-background ecommerce product reference sheet for black high-waist yoga pants.

Purpose:
- This image is the strict product identity lock for all later UGC ad shots.
- It must define exact product proportions, silhouette, waistband height, leg length, seams, fabric texture, and detail placement.
- If the product has any logo, printed text, woven label, hangtag, care label, size mark, zipper, button, pocket shape, or brand mark, show it clearly in close-up detail panels so later images can preserve it consistently.
- If no logo or text is visible in the uploaded product reference, keep the product plain with no invented logo and no invented text.

Layout:
- Clean white or very light gray studio background, no room scene, no model face, no lifestyle background.
- Main large front full-length view of the yoga pants laid flat or held straight, perfectly centered.
- Secondary full-length back view.
- Side/profile view showing waistband thickness and leg taper.
- Close-up panels: high waistband, center seam/crotch construction, ankle hem, inner seam, fabric stretch texture, any logo/text/label/hangtag if present.
- Include a small scale/proportion guide: waistband width, full leg length, ankle opening proportion.

Product visual:
- Black matte seamless compression fabric, high-rise waistband, smooth front, clean stitching, athletic tapered legs, full-length leggings.
- Keep the pants proportional and wearable for the same adult woman across all later shots.

Output:
- Photorealistic product photography, sharp details, white-background catalog/reference sheet, vertical 9:16.
- No decorative captions, no social media UI, no watermark, no fake brand text.
""",
    },
    "integrated_reference": {
        "filename": "00_integrated_reference.jpg",
        "prompt": """Create ONE highly integrated production reference image for a vertical 9:16 ecommerce UGC ad.

Purpose:
- This single image is the master visual reference for all later first frames and video clips.
- It must lock the same character identity, product design, home-gym scene, bedroom scene accent, lighting, color palette, wardrobe, and product proportions.
- Use the uploaded white-background product reference sheet as the strict product identity source and visibly embed it as a product-lock panel inside this integrated reference. Do not alter the product proportions, waistband height, seam placement, logos/text/labels, or material details defined there.

Main visual:
- A relatable athletic woman in her mid 20s with long brown hair in a high ponytail, natural makeup, warm confident face, wearing a black seamless sports bra and black high-waist yoga pants.
- She stands in a bright modern home gym with mirror wall, yoga mat, white walls, natural wood accents, soft daylight from large windows.
- The black high-waist yoga pants must be clearly visible: smooth matte fabric, seamless waistband, compression fit, no visible panty lines, squat-proof athletic look.

Integrated product lock panel:
- The integrated reference MUST visibly include the uploaded white-background product reference sheet as an embedded product-lock panel inside the composition, not merely use it as hidden inspiration.
- Place this product-lock panel on the left side or right side of the vertical image, separated from the lifestyle scene with clean white margins.
- The product-lock panel must show: full front view, full back view, side/profile view, waistband close-up, seam/crotch close-up, ankle hem close-up, fabric texture close-up, and the scale/proportion guide if present.
- If any logo, printed text, woven label, hangtag, size mark, or brand mark exists in the product sheet, preserve it in the panel as a close-up detail. If the product sheet is plain, do not invent any logo or text.
- The lifestyle model on the other side must wear the exact same yoga leggings shown in the product-lock panel: same high-rise waistband, same seam placement, same leg taper, same ankle length, same matte compression fabric.
- Do not replace the product-lock panel with lifestyle insets. It must read as a clean white-background product reference area embedded into the integrated reference.
- No decorative captions, no social media UI, no watermark, no fake brand text.

Style:
- Ultra-realistic lifestyle photography, clean commercial lighting, sharp product texture, coherent color grade, 9:16 vertical, premium but authentic UGC ad feel.
""",
    },
    "shots": [
        {
            "id": "shot_01_hook",
            "filename": "shot_01_hook.jpg",
            "voiceover": "You guys keep asking where I got these yoga pants — today I'm sharing the link!",
            "first_frame_prompt": "Using the uploaded product reference sheet and integrated reference as strict guides, create the corrected first frame for shot 01. The same woman stands in a cozy bedroom corner wearing the exact black high-waist yoga leggings from the product sheet and holding a second identical pair toward the camera with both hands. The hand-held pair must clearly be yoga leggings: high-rise waistband, narrow tapered legs, ankle openings, center seam and inner seams matching the product sheet, matte compression fabric, not loose trousers and not wide-leg pants. The worn pair on her body must match the hand-held pair exactly. Excited expression, direct eye contact, warm natural window light, vertical 9:16, ultra-realistic UGC frame. No text overlays.",
            "video_prompt": "The woman holds up the same yoga leggings from the first frame with both hands, spreading the waistband slightly to show length and fit. The hand-held pair and the worn pair must remain identical in cut, seams, waistband, taper, and fabric. She gestures at her own waistband, then looks back to camera with excited hook energy. Camera static with slight handheld UGC movement. 4 seconds. Keep identity, product design, lighting, and room continuity exactly from the first frame.",
        },
        {
            "id": "shot_02_elastic",
            "filename": "shot_02_elastic.jpg",
            "voiceover": "Look at this stretch — I can pull it any way, it snaps right back, wash after wash, still holds up!",
            "first_frame_prompt": "Using the uploaded product reference sheet and integrated reference as strict guides, create the first frame for shot 02. Close-up of hands stretching the exact black yoga leggings fabric and high-rise waistband from the product sheet. Show the same matte compression material, same seam construction, same waistband thickness, no trouser details, no drawstring, no pocket, no logo unless present in the product sheet. Home gym background softly blurred, satisfying product-demo composition, vertical 9:16, ultra-realistic. No text overlays.",
            "video_prompt": "Hands grip the yoga pant fabric and pull firmly, showing strong stretch and snap-back recovery. Fingers flex the waistband once to prove elasticity. Close-up camera remains steady, product texture stays crisp. 5 seconds. No text overlays.",
        },
        {
            "id": "shot_03_fit",
            "filename": "shot_03_fit.jpg",
            "voiceover": "Check out this fit — high-waist, tummy control, but zero muffin top.",
            "first_frame_prompt": "Using the uploaded product reference sheet and integrated reference as strict guides, create the corrected first frame for shot 03. Do NOT use a mirror and do NOT show any reflection, duplicate person, second body, or partial foreground body. Single full-body view only: the same woman stands directly in the modern home gym, centered on the yoga mat, wearing the exact black high-waist yoga leggings from the product sheet and black sports bra, hands on hips, confident fit check. Show her full body from head to ankles, natural proportions, clean face, no distorted reflection. The worn product must preserve the same high-rise waistband, center seam, leg taper, ankle length, matte compression fabric, and plain/no-logo state from the product sheet. Pants contour smooth and flattering, vertical 9:16, ultra-realistic.",
            "video_prompt": "Single-person fit check, no mirror reflection. The woman turns slightly left and right in the gym to show the pants from front and side. Camera gently follows her motion. The waistband remains smooth and high, fabric contours cleanly. 5 seconds. Keep UGC realism and product consistency.",
        },
        {
            "id": "shot_04_squat",
            "filename": "shot_04_squat.jpg",
            "voiceover": "Let me show you a squat — no sliding, no rolling, stays perfectly in place.",
            "first_frame_prompt": "Using the uploaded product reference sheet and integrated reference as strict guides, create the first frame for shot 04. The same woman in the home gym begins a deep squat test wearing the exact black high-waist yoga leggings from the product sheet. The worn product must retain the same waistband height, seams, matte compression fabric, leg taper, and ankle length during the squat. Focused confident expression, gym mirror and daylight visible, vertical 9:16, ultra-realistic action frame.",
            "video_prompt": "She lowers into a controlled deep squat and holds briefly. The waistband stays in place with no rolling or slipping. Camera medium shot, stable and clear. 6 seconds. Keep natural athletic motion and consistent product shape.",
        },
        {
            "id": "shot_05_cta",
            "filename": "shot_05_cta.jpg",
            "voiceover": "Link is right below, holiday sale price, don't miss out!",
            "reference_images": ["integrated_runs/yoga_pants_integrated/output/shot_01_hook.jpg"],
            "first_frame_prompt": "Using the uploaded product reference sheet, integrated reference, and shot_01 image as strict visual guides, create the corrected first frame for shot 05. The model wears the exact black high-waist yoga leggings from the product sheet and holds a second identical full-length pair. The hand-held product must clearly be the same yoga leggings as the worn product: same high-rise waistband, same waistband width, same full leg length, same narrow tapered legs and ankle openings, same matte compression fabric, same seam placement, not folded, not cropped, not loose trousers, not sweatpants, not wide-leg pants, not a narrow single pant leg, not a small cloth strip. Medium shot of the same woman smiling warmly in the cozy bedroom, holding the full-length pants clearly while pointing downward with the other hand, friendly direct-to-camera CTA energy, vertical 9:16, ultra-realistic. No text overlays.",
            "video_prompt": "She smiles, holds the same full-size yoga leggings up clearly, nods encouragingly, then points downward toward where the link would be. The hand-held pair and worn pair must remain the exact same product from the product sheet: same waistband, seams, leg taper, fabric, and proportions. Slight handheld UGC motion. 4 seconds. No on-screen text, no watermark.",
        },
    ],
}


def load_config(path: Path | None) -> dict:
    if not path:
        return DEFAULT_CONFIG
    data = json.loads(path.read_text(encoding="utf-8"))
    required = ["product_id", "integrated_reference", "shots"]
    missing = [key for key in required if key not in data]
    if missing:
        raise RuntimeError(f"Config missing required key(s): {', '.join(missing)}")
    return data


def resolve_refs(refs):
    resolved = []
    for ref in refs or []:
        path = Path(ref)
        resolved.append(path if path.is_absolute() else ROOT_DIR / path)
    return resolved


def load_results(path: Path) -> tuple[dict, list]:
    if not path.exists():
        return {}, []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("results", {}), data.get("failed", [])


def output_name(filename: str) -> str:
    return filename.replace(".png", ".jpg")


def selected_shots(config: dict, shot_id: str | None) -> list[dict]:
    if not shot_id:
        return config["shots"]
    shots = [shot for shot in config["shots"] if shot["id"] == shot_id]
    if not shots:
        raise RuntimeError(f"Unknown shot id: {shot_id}")
    return shots


def write_script_plan(config: dict, run_dir: Path) -> dict:
    script_dir = run_dir / "script"
    script_dir.mkdir(parents=True, exist_ok=True)
    shots = config["shots"]
    script_plan = {
        "product_id": config["product_id"],
        "title": config.get("title", config["product_id"]),
        "language": config.get("script_language", "English"),
        "target_audience": config.get("target_audience", ""),
        "hook_type": config.get("hook_type", ""),
        "core_promise": config.get("core_promise", ""),
        "shots": [
            {
                "id": shot["id"],
                "voiceover": shot.get("voiceover", ""),
                "first_frame_prompt": shot.get("first_frame_prompt", ""),
                "video_prompt": shot.get("video_prompt", ""),
            }
            for shot in shots
        ],
    }
    json_path = script_dir / "00_script_plan.json"
    md_path = script_dir / "00_script_plan.md"
    json_path.write_text(json.dumps(script_plan, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# {script_plan['title']} Script Plan",
        "",
        f"- Product ID: `{script_plan['product_id']}`",
        f"- Language: {script_plan['language']}",
        f"- Target Audience: {script_plan['target_audience'] or 'TBD'}",
        f"- Hook Type: {script_plan['hook_type'] or 'TBD'}",
        f"- Core Promise: {script_plan['core_promise'] or 'TBD'}",
        "",
        "## Shot Script",
        "",
    ]
    for index, shot in enumerate(script_plan["shots"], 1):
        lines.extend([
            f"### {index}. {shot['id']}",
            "",
            "**Voiceover**",
            "",
            shot["voiceover"] or "(no voiceover)",
            "",
            "**First Frame Task**",
            "",
            shot["first_frame_prompt"],
            "",
            "**Video Motion Task**",
            "",
            shot["video_prompt"],
            "",
        ])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return {"success": True, "json": str(json_path), "markdown": str(md_path), "shot_count": len(shots)}


def require_script_plan(run_dir: Path) -> None:
    script_path = run_dir / "script" / "00_script_plan.md"
    if not script_path.exists():
        raise RuntimeError(
            "Missing script plan. Script is the first workflow step. "
            "Run --stage script and confirm the script before generating visual references: "
            f"{script_path}"
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, help="JSON config for a product workflow")
    parser.add_argument("--no-video", action="store_true", help="Generate integrated reference and first frames only")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument(
        "--stage",
        choices=["all", "script", "product-sheet", "scale-reference", "integrated", "character", "first-frames", "videos", "concat"],
        default="all",
        help="Testing gate: run only one workflow stage",
    )
    parser.add_argument("--shot", help="Run only one shot id for first-frames or videos")
    args = parser.parse_args()

    config = load_config(args.config)
    run_dir = ROOT_DIR / "integrated_runs" / config["product_id"]
    output_dir = run_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    engine = BatchEngine(
        base_dir=run_dir,
        log_file="integrated_workflow.log",
        image_model=config.get("first_frame_model", "gpt-image-2"),
        control_image_model=config.get("control_image_model", "gpt-image-2"),
        video_model=config.get("video_model", "veo3.1"),
        image_size=config.get("image_size", "2160x3840"),
    )
    engine.output_dir.mkdir(parents=True, exist_ok=True)
    if args.stage not in ("all", "script"):
        require_script_plan(run_dir)
    if args.stage != "script":
        need_image_key = args.stage not in ("concat",)
        need_video_key = args.stage in ("all", "videos") and not args.no_video
        if need_image_key or need_video_key:
            engine.require_keys(need_video=need_video_key)

    engine.log("=" * 60)
    engine.log(f"Integrated-reference workflow: {config.get('title', config['product_id'])}")
    engine.log(f"Run dir: {run_dir}")
    engine.log("=" * 60)

    results_path = run_dir / "generation_results.json"
    all_results, all_failed = load_results(results_path)

    if args.stage in ("all", "script"):
        script_result = write_script_plan(config, run_dir)
        all_results["script"] = script_result
        engine.write_results(results_path, all_results, all_failed)
        engine.log(f"Script plan written: {script_result['markdown']}")
        if args.stage == "script":
            return 0

    product_sheet = config.get("product_reference_sheet")
    product_sheet_path = None
    if product_sheet:
        product_sheet_filename = product_sheet.get("filename", "00_product_reference_sheet.jpg")
        product_sheet_path = output_dir / output_name(product_sheet_filename)
        if args.stage in ("all", "product-sheet"):
            product_sheet_result = engine.control_image_with_retry(
                product_sheet_filename,
                product_sheet["prompt"],
                references=resolve_refs(config.get("product_references")),
                model=config.get("control_image_model", "gpt-image-2"),
                size=config.get("image_size", "2160x3840"),
            )
            all_results["product_reference_sheet"] = product_sheet_result
            if product_sheet_result["success"]:
                all_failed = [item for item in all_failed if item != product_sheet_result["filename"]]
            else:
                all_failed.append(product_sheet_result["filename"])
            engine.write_results(results_path, all_results, all_failed)
            if args.stage == "product-sheet" or not product_sheet_result["success"]:
                return 0 if product_sheet_result["success"] else 1
        if not product_sheet_path.exists():
            raise RuntimeError(f"Missing product reference sheet. Run --stage product-sheet first: {product_sheet_path}")

    scale_reference = config.get("cup_scale_reference")
    scale_reference_path = None
    if scale_reference:
        scale_reference_filename = scale_reference.get("filename", "00_cup_scale_reference.jpg")
        scale_reference_path = output_dir / output_name(scale_reference_filename)
        if args.stage in ("all", "scale-reference"):
            scale_refs = []
            if product_sheet_path:
                scale_refs.append(product_sheet_path)
            scale_refs.extend(resolve_refs(config.get("product_references")))
            scale_result = engine.control_image_with_retry(
                scale_reference_filename,
                scale_reference["prompt"],
                references=scale_refs,
                model=config.get("control_image_model", "gpt-image-2"),
                size=config.get("image_size", "2160x3840"),
            )
            all_results["cup_scale_reference"] = scale_result
            if scale_result["success"]:
                all_failed = [item for item in all_failed if item != scale_result["filename"]]
            else:
                all_failed.append(scale_result["filename"])
            engine.write_results(results_path, all_results, all_failed)
            if args.stage == "scale-reference" or not scale_result["success"]:
                return 0 if scale_result["success"] else 1
        if not scale_reference_path.exists():
            raise RuntimeError(f"Missing cup scale reference. Run --stage scale-reference first: {scale_reference_path}")

    integrated = config["integrated_reference"]
    integrated_filename = integrated.get("filename", "00_integrated_reference.jpg")
    integrated_path = output_dir / output_name(integrated_filename)

    if args.stage in ("all", "integrated"):
        integrated_refs = []
        if product_sheet_path:
            integrated_refs.append(product_sheet_path)
        if scale_reference_path:
            integrated_refs.append(scale_reference_path)
        integrated_refs.extend(resolve_refs(config.get("product_references")))
        integrated_refs.extend(resolve_refs(config.get("usage_scene_references")))
        integrated_result = engine.control_image_with_retry(
            integrated_filename,
            integrated["prompt"],
            references=integrated_refs,
            model=config.get("control_image_model", "gpt-image-2"),
            size=config.get("integrated_image_size", config.get("image_size", "2160x3840")),
        )
        all_results["integrated_reference"] = integrated_result
        if integrated_result["success"]:
            all_failed = [item for item in all_failed if item != integrated_result["filename"]]
        else:
            all_failed.append(integrated_result["filename"])
        engine.write_results(results_path, all_results, all_failed)
        if args.stage == "integrated" or not integrated_result["success"]:
            return 0 if integrated_result["success"] else 1

    if not integrated_path.exists():
        raise RuntimeError(f"Missing integrated reference. Run --stage integrated first: {integrated_path}")

    integrated_ref = integrated_path
    engine.log(f"Integrated reference locked: {integrated_ref}")
    time.sleep(2)

    master_reference_path = None
    master_reference = config.get("master_reference")
    if master_reference:
        master_filename = master_reference.get("filename", "00_master_reference.jpg")
        candidate = output_dir / output_name(master_filename)
        if candidate.exists():
            master_reference_path = candidate
            engine.log(f"Master reference locked: {master_reference_path}")
        elif master_reference.get("required", False):
            raise RuntimeError(f"Missing master reference: {candidate}")

    character_reference = config.get("character_reference")
    character_reference_path = None
    if character_reference:
        character_reference_filename = character_reference.get("filename", "00_character_reference.jpg")
        character_reference_path = output_dir / output_name(character_reference_filename)
        if args.stage in ("all", "character"):
            character_result = engine.control_image_with_retry(
                character_reference_filename,
                character_reference["prompt"],
                references=[integrated_ref],
                model=config.get("control_image_model", "gpt-image-2"),
                size=config.get("image_size", "2160x3840"),
            )
            all_results["character_reference"] = character_result
            if character_result["success"]:
                all_failed = [item for item in all_failed if item != character_result["filename"]]
            else:
                all_failed.append(character_result["filename"])
            engine.write_results(results_path, all_results, all_failed)
            if args.stage == "character" or not character_result["success"]:
                return 0 if character_result["success"] else 1
        if not character_reference_path.exists():
            raise RuntimeError(f"Missing character reference. Run --stage character first: {character_reference_path}")

    def generate_first_frame(shot):
        product_rules = config.get("product_identity_rules", "")
        first_frame_prompt = shot["first_frame_prompt"]
        if product_rules:
            first_frame_prompt = f"{product_rules}\n\nSHOT REQUEST:\n{first_frame_prompt}"
        shot_references = []
        if product_sheet_path:
            shot_references.append(product_sheet_path)
        if scale_reference_path:
            shot_references.append(scale_reference_path)
        if character_reference_path:
            shot_references.append(character_reference_path)
        if master_reference_path:
            shot_references.append(master_reference_path)
        shot_references.append(integrated_ref)
        shot_references.extend(resolve_refs(shot.get("reference_images")))
        return engine.control_image_with_retry(
            shot["filename"],
            first_frame_prompt,
            references=shot_references,
            model=config.get("first_frame_model", "gpt-image-2"),
            size=config.get("image_size", "2160x3840"),
        )

    if args.stage in ("all", "first-frames"):
        shots_to_run = selected_shots(config, args.shot)
        engine.log(f"\n{'=' * 55}\nPhase 2: shot first frames | {len(shots_to_run)} items\n{'=' * 55}")
        frame_results = []
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {executor.submit(generate_first_frame, shot): shot["id"] for shot in shots_to_run}
            for future in as_completed(futures):
                frame_results.append(future.result())
        prior_frames = [
            item for item in all_results.get("first_frames", [])
            if item.get("filename") not in {result.get("filename") for result in frame_results}
        ]
        frame_failed = [r["filename"] for r in frame_results if not r["success"]]
        all_results["first_frames"] = prior_frames + frame_results
        all_failed = [
            item for item in all_failed
            if item not in {result.get("filename") for result in frame_results}
        ] + frame_failed
        if frame_failed:
            engine.log(f"First-frame failures: {frame_failed}", "ERROR")
        engine.write_results(results_path, all_results, all_failed)
        if args.stage == "first-frames":
            return 0 if not frame_failed else 1

    if args.stage in ("all", "videos") and not args.no_video:
        shots_to_run = selected_shots(config, args.shot)
        video_items = [
            (
                shot["id"],
                f"{config.get('product_identity_rules', '')}\n\nVIDEO REQUEST:\n{shot['video_prompt']}",
                shot.get("voiceover", ""),
                shot["filename"],
            )
            for shot in shots_to_run
            if (output_dir / shot["filename"]).exists() or (output_dir / shot["filename"].replace(".png", ".jpg")).exists()
        ]
        video_results, video_failed = engine.run_video_phase(
            "Phase 3: veo3.1 video clips",
            video_items,
            max_workers=args.workers,
            voice_label=config.get("voice_label", "Voiceover"),
        )
        prior_videos = [
            item for item in all_results.get("videos", [])
            if item.get("shot") not in {result.get("shot") for result in video_results}
        ]
        all_results["videos"] = prior_videos + video_results
        all_failed = [
            item for item in all_failed
            if item not in {result.get("shot") for result in video_results}
        ] + video_failed
        engine.write_results(results_path, all_results, all_failed)
        if args.stage == "videos":
            return 0 if not video_failed else 1

    if args.stage in ("all", "concat") and not args.no_video:
        final = output_dir / "video" / config.get("final_video", f"{config['product_id']}_FINAL.mp4")
        concat_ok = engine.concat_videos([shot["id"] for shot in config["shots"]], output_dir / "video", final)
        all_results["concat"] = {"success": concat_ok, "path": str(final)}

    engine.write_results(results_path, all_results, all_failed)
    engine.log(f"Results written: {results_path}")
    if all_failed:
        engine.log(f"Completed with failures: {all_failed}", "WARN")
        return 1
    engine.log("Integrated workflow complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
