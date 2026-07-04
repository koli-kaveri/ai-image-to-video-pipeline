from __future__ import annotations

import base64
import glob
import os
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.models import ImageAnalysis, IntentParseResult, Pacing, ShotType, VisualStyle, CaptionTone, TransitionType
from src.state import PipelineState

# ── Model config ──────────────────────────────────────────────────────────
_MODEL = "gemini-2.5-flash"
_MAX_IMAGES = 10   # never use more than this even if folder has more


def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=_MODEL, temperature=0.1)


# ── Image loading ─────────────────────────────────────────────────────────

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MIME_MAP = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png",  ".webp": "image/webp",
    ".gif": "image/gif",
}


def _encode_image(path: str) -> dict:
    """Encode a local image as a base64 data URL for the Gemini vision API."""
    ext = Path(path).suffix.lower()
    mime = MIME_MAP.get(ext, "image/jpeg")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return {
        "type": "image_url",
        "image_url": {"url": f"data:{mime};base64,{b64}"},
    }


def _find_images(images_dir: str) -> list[str]:
    """Return sorted list of supported image paths in images_dir."""
    paths = []
    for ext in SUPPORTED_EXTS:
        paths.extend(glob.glob(os.path.join(images_dir, f"*{ext}")))
        paths.extend(glob.glob(os.path.join(images_dir, f"*{ext.upper()}")))
    return sorted(set(paths))


# ── Step 1: Parse user prompt → VideoIntent ───────────────────────────────

_INTENT_PROMPT = """You are a creative director at a video production company.
Parse the following user brief into a structured video intent.

User brief: {prompt}

Extract: pacing (slow/medium/fast), visual style (cinematic/upbeat/corporate/documentary),
caption tone (emotional/energetic/professional/minimal), transition preference (fade/cut/slide/dissolve),
colour mood, and any additional notes.
"""


def parse_video_intent(user_prompt: str) -> dict:
    """Parse raw user prompt into structured VideoIntent dict."""
    llm = _get_llm()
    chain = llm.with_structured_output(IntentParseResult)
    result: IntentParseResult = chain.invoke(
        _INTENT_PROMPT.format(prompt=user_prompt)
    )
    return result.intent.model_dump()


# ── Step 2: Analyse a single image ────────────────────────────────────────

def _build_analysis_prompt(video_intent: dict, filename: str) -> str:
    return f"""You are a cinematographer selecting photos for a video reel.
Analyse this image and provide structured metadata.

The reel's intended style is: {video_intent.get('visual_style', 'cinematic')}
Pacing: {video_intent.get('pacing', 'medium')}
Colour mood: {video_intent.get('colour_mood', 'natural')}

For the filename use exactly: {filename}
Score relevance_score (0.0-1.0) based on how well this image fits the stated style.
people_count must be an integer.
shot_type must be one of: close_up, medium, wide, aerial.
"""


def analyse_image(image_path: str, video_intent: dict) -> dict:
    """Analyse one image and return a serialised ImageAnalysis dict."""
    llm = _get_llm()
    chain = llm.with_structured_output(ImageAnalysis)

    filename = Path(image_path).name
    message = HumanMessage(content=[
        _encode_image(image_path),
        {"type": "text", "text": _build_analysis_prompt(video_intent, filename)},
    ])

    result: ImageAnalysis = chain.invoke([message])
    return result.model_dump()


# ── Step 3: Select best images ────────────────────────────────────────────

def select_images(analyses: list[dict], max_images: int = _MAX_IMAGES) -> list[str]:
    """Return filenames of the top-N images by relevance score."""
    sorted_analyses = sorted(
        analyses, key=lambda a: a.get("relevance_score", 0.0), reverse=True
    )
    selected = sorted_analyses[:max_images]
    return [a["filename"] for a in selected]


# ── LangGraph node ────────────────────────────────────────────────────────

def image_analyser_node(state: PipelineState) -> dict:
    """
    LangGraph node for the Image Analyser.

    Returns only the fields this node owns — LangGraph merges
    them into the full state automatically.
    """
    images_dir = state["images_dir"]
    user_prompt = state["user_prompt"]

    print(f"[ImageAnalyser] Parsing intent from prompt: '{user_prompt[:60]}...'")
    video_intent = parse_video_intent(user_prompt)
    print(f"[ImageAnalyser] Intent: style={video_intent.get('visual_style')}, "
          f"pacing={video_intent.get('pacing')}")

    image_paths = _find_images(images_dir)
    print(f"[ImageAnalyser] Found {len(image_paths)} images in {images_dir}")

    if not image_paths:
        print("[ImageAnalyser] WARNING: No images found — using placeholder analyses")
        image_analyses = [_placeholder_analysis(video_intent)]
    else:
        image_analyses = []
        for path in image_paths[:_MAX_IMAGES]:
            print(f"[ImageAnalyser] Analysing {Path(path).name}...")
            try:
                analysis = analyse_image(path, video_intent)
                image_analyses.append(analysis)
            except Exception as e:
                print(f"[ImageAnalyser] WARNING: Failed to analyse {path}: {e}")

    selected_images = select_images(image_analyses)
    print(f"[ImageAnalyser] Selected {len(selected_images)} images for reel")

    return {
        "video_intent": video_intent,
        "image_analyses": image_analyses,
        "selected_images": selected_images,
    }


def _placeholder_analysis(video_intent: dict) -> dict:
    """Fallback when no real images are available (used in tests)."""
    return {
        "filename": "sample.jpg",
        "description": "A beautiful event moment",
        "setting": "indoor venue",
        "mood": "celebratory",
        "people_count": 2,
        "dominant_colours": ["gold", "white", "blue"],
        "shot_type": "medium",
        "relevance_score": 0.85,
        "selected": True,
    }
