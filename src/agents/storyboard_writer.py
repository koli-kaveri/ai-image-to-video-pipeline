from __future__ import annotations

import json

from langchain_google_genai import ChatGoogleGenerativeAI

from src.models import Scene, Storyboard, TransitionType
from src.rag.retrieve import retrieve_style_context
from src.state import PipelineState

#_MODEL = "gemini-2.5-pro"
_MODEL = "gemini-2.5-flash"


def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=_MODEL, temperature=0.4)


_STORYBOARD_PROMPT = """You are a creative director producing a short video reel for an event.

USER INTENT:
{intent_json}

STYLE GUIDE FOR '{visual_style}' STYLE:
{style_guide}

AVAILABLE IMAGES (already analysed and ranked by relevance):
{images_json}

SELECTED IMAGES FOR THIS REEL:
{selected_images}

TASK:
Create a structured storyboard that sequences the selected images into a compelling narrative arc.

RULES:
- Use ONLY the selected images listed above
- Duration must reflect pacing: slow=90-150 frames, medium=60-90 frames, fast=30-60 frames (30fps)
- Caption tone must match the VideoIntent caption_tone
- Transitions must match the VideoIntent transition_preference
- The narrative arc must have a beginning, middle, and end
- total_duration_frames must equal the sum of all scene duration_frames
- Make the storyboard feel NOTICEABLY different from what a "{opposite_style}" style would produce

Produce a complete, structured storyboard now.
"""


def _opposite_style(style: str) -> str:
    """For the prompt — helps the LLM understand contrast."""
    opposites = {
        "cinematic": "upbeat",
        "upbeat": "cinematic",
        "corporate": "upbeat",
        "documentary": "cinematic",
    }
    return opposites.get(style, "generic")


def generate_storyboard(
    video_intent: dict,
    image_analyses: list[dict],
    selected_images: list[str],
) -> dict:
    """
    Generate a structured storyboard from the image analyses and VideoIntent.

    Returns: serialised Storyboard dict
    """
    visual_style = video_intent.get("visual_style", "cinematic")

    # RAG retrieval — get the full style guide for this visual style
    style_guide = retrieve_style_context(visual_style)

    prompt = _STORYBOARD_PROMPT.format(
        intent_json=json.dumps(video_intent, indent=2),
        visual_style=visual_style,
        style_guide=style_guide,
        images_json=json.dumps(image_analyses, indent=2),
        selected_images=json.dumps(selected_images),
        opposite_style=_opposite_style(visual_style),
    )

    llm = _get_llm()
    chain = llm.with_structured_output(Storyboard)
    result: Storyboard = chain.invoke(prompt)
    return result.model_dump()


def storyboard_writer_node(state: PipelineState) -> dict:
    """LangGraph node for the Storyboard Writer."""
    video_intent = state["video_intent"]
    image_analyses = state.get("image_analyses", [])
    selected_images = state.get("selected_images", [])

    style = video_intent.get("visual_style", "cinematic")
    print(f"[StoryboardWriter] Generating '{style}' storyboard "
          f"for {len(selected_images)} images...")

    storyboard = generate_storyboard(video_intent, image_analyses, selected_images)

    scenes_count = len(storyboard.get("scenes", []))
    total_frames = storyboard.get("total_duration_frames", 0)
    total_secs = total_frames / 30
    print(f"[StoryboardWriter] Done — {scenes_count} scenes, "
          f"{total_frames} frames ({total_secs:.1f}s)")
    print(f"[StoryboardWriter] Arc: {storyboard.get('narrative_arc', '')}")

    return {"storyboard": storyboard}
