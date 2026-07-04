from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Optional
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages


# ---------------------------------------------------------------------------
# Enums — fixed vocabulary that prevents typos across the whole pipeline
# ---------------------------------------------------------------------------

class Pacing(str, Enum):
    """How fast the video moves between scenes."""
    SLOW   = "slow"
    MEDIUM = "medium"
    FAST   = "fast"


class VisualStyle(str, Enum):
    """The overall look and feel of the video."""
    CINEMATIC  = "cinematic"
    UPBEAT     = "upbeat"
    CORPORATE  = "corporate"
    DOCUMENTARY = "documentary"


class CaptionTone(str, Enum):
    """How captions should sound."""
    EMOTIONAL    = "emotional"
    ENERGETIC    = "energetic"
    PROFESSIONAL = "professional"
    MINIMAL      = "minimal"


class TransitionType(str, Enum):
    """The type of cut between scenes."""
    FADE    = "fade"
    CUT     = "cut"
    SLIDE   = "slide"
    DISSOLVE = "dissolve"


# ---------------------------------------------------------------------------
# VideoIntent — parsed from the raw user prompt BEFORE any other agent runs
# ---------------------------------------------------------------------------

class VideoIntent(BaseModel):
    """
    The structured creative brief parsed from the user's free-text prompt.

    WHY THIS EXISTS:
    Every downstream agent reads from this — not from the raw prompt string.
    This ensures consistency: if the Storyboard Writer and the Script
    Generator both interpret "emotional" differently, the output is
    incoherent. By parsing intent ONCE into this schema, all agents work
    from the same structured spec.

    EXAMPLE:
        prompt = "Cinematic wedding reel, slow and emotional, warm tones"
        →  VideoIntent(
                pacing=Pacing.SLOW,
                visual_style=VisualStyle.CINEMATIC,
                caption_tone=CaptionTone.EMOTIONAL,
                transition_preference=TransitionType.DISSOLVE,
                colour_mood="warm",
                additional_notes="wedding themed"
           )
    """
    pacing: Pacing = Field(description="Desired pace of cuts")
    visual_style: VisualStyle = Field(description="Overall visual aesthetic")
    caption_tone: CaptionTone = Field(description="Tone of caption text")
    transition_preference: TransitionType = Field(description="Preferred transition type")
    colour_mood: str = Field(description="Colour temperature or palette (e.g. 'warm', 'cool', 'vibrant')")
    additional_notes: str = Field(default="", description="Any other stylistic details from the prompt")


# ---------------------------------------------------------------------------
# ImageAnalysis — produced by the Image Analyser agent for each photo
# ---------------------------------------------------------------------------

class ShotType(str, Enum):
    """Cinematography term for how close the camera is to the subject."""
    CLOSE_UP = "close_up"
    MEDIUM   = "medium"
    WIDE     = "wide"
    AERIAL   = "aerial"


class ImageAnalysis(BaseModel):
    """
    Structured analysis of one image produced by the vision model.

    NOTE ON RELEVANCE_SCORE:
    The Image Analyser also considers the VideoIntent when scoring each
    image. A moody dramatic photo scores high for a cinematic style but
    low for a "fun upbeat birthday" style. This is how image SELECTION
    is intent-aware — not all images need to be used.
    """
    filename: str = Field(description="Filename of the image")
    description: str = Field(description="One-sentence description of what is in the photo")
    setting: str = Field(description="Location or environment (e.g. 'outdoor garden', 'ballroom')")
    mood: str = Field(description="Emotional tone (e.g. 'joyful', 'solemn', 'energetic')")
    people_count: int = Field(description="Number of people visible (0 if none)")
    dominant_colours: list[str] = Field(description="2-3 dominant colour descriptors")
    shot_type: ShotType = Field(description="Cinematographic shot type")
    relevance_score: float = Field(
        ge=0.0, le=1.0,
        description="0-1 score for how well this image matches the VideoIntent"
    )
    selected: bool = Field(
        default=True,
        description="Whether this image should be included in the reel"
    )


# ---------------------------------------------------------------------------
# Storyboard — produced by the Storyboard Writer agent
# ---------------------------------------------------------------------------

class Scene(BaseModel):
    """
    A single scene in the video storyboard.

    DURATION NOTE:
    Duration is in frames at 30fps. So 90 frames = 3 seconds.
    Fast pacing = 45-60 frames per scene. Slow = 90-150 frames.
    The Storyboard Writer derives this from VideoIntent.pacing.
    """
    scene_number: int = Field(description="1-indexed position in the sequence")
    image_filename: str = Field(description="Which image this scene uses")
    duration_frames: int = Field(
        ge=30, le=300,
        description="Duration in frames at 30fps (30=1s, 90=3s, 150=5s)"
    )
    caption: str = Field(description="Caption text to overlay on this scene (empty string if none)")
    transition_in: TransitionType = Field(description="How this scene enters")
    animation: str = Field(
        description="CSS/Remotion animation to apply (e.g. 'zoom_in', 'pan_left', 'none')"
    )
    mood_note: str = Field(
        default="",
        description="Director's note for this scene — helps the Script Generator"
    )


class Storyboard(BaseModel):
    """
    The full storyboard for the reel — a sequence of scenes.

    WHY THIS IS THE MOST IMPORTANT STRUCTURED OUTPUT:
    The storyboard is the creative decision. Everything after this
    (script generation, compilation, rendering) is mechanical execution.
    A good storyboard with a bad renderer still shows good AI thinking.
    """
    title: str = Field(description="Short title for this reel")
    total_duration_frames: int = Field(description="Sum of all scene durations")
    scenes: list[Scene] = Field(description="Ordered list of scenes")
    narrative_arc: str = Field(
        description="One sentence describing the emotional journey of the reel"
    )


# ---------------------------------------------------------------------------
# Pipeline state — the shared whiteboard between all five agents
# ---------------------------------------------------------------------------

class PipelineState(BaseModel):
    """
    The central state object that all LangGraph nodes read from and write to.

    HOW LANGGRAPH USES THIS:
    Each node receives the current PipelineState and returns a DICT
    with only the fields it changed. LangGraph merges that dict back
    into the state. This means agents only need to write the fields
    they own — they never accidentally overwrite other agents' work.

    FIELD OWNERSHIP (which agent writes each field):
        images_dir, user_prompt, max_retries → main.py (initial input)
        video_intent, image_analyses, selected_images → Image Analyser
        storyboard → Storyboard Writer
        remotion_script, script_path → Script Generator
        compile_success, compile_error, retry_count → Compiler & Fixer
        output_video_path, render_status, pipeline_error → Renderer

    THE RETRY MECHANISM:
    When compile_success is False, the conditional edge routes back to
    the Script Generator. The Script Generator sees compile_error and
    retry_count in the state and uses them to write a targeted fix.
    When retry_count reaches max_retries, the conditional edge routes
    to the Renderer which writes a structured failure report instead.
    """
    # ---- Inputs (set by main.py before graph runs) ----
    images_dir: str = Field(description="Path to folder of input images")
    user_prompt: str = Field(description="Raw creative brief from the user")
    max_retries: int = Field(default=3, description="Hard cap on compile retry attempts")

    # ---- Image Analyser outputs ----
    video_intent: Optional[VideoIntent] = Field(
        default=None,
        description="Structured interpretation of user_prompt"
    )
    image_analyses: list[ImageAnalysis] = Field(
        default_factory=list,
        description="Analysis of every image in images_dir"
    )
    selected_images: list[str] = Field(
        default_factory=list,
        description="Filenames of images chosen for the reel"
    )

    # ---- Storyboard Writer output ----
    storyboard: Optional[Storyboard] = Field(
        default=None,
        description="Structured sequence of scenes for the reel"
    )

    # ---- Script Generator output ----
    remotion_script: Optional[str] = Field(
        default=None,
        description="The generated TypeScript/JSX Remotion composition code"
    )
    script_path: Optional[str] = Field(
        default=None,
        description="Path where the script was written to disk"
    )

    # ---- Compiler & Fixer outputs ----
    compile_success: bool = Field(
        default=False,
        description="True when the script compiled without TypeScript errors"
    )
    compile_error: Optional[str] = Field(
        default=None,
        description="Full compiler error output — passed to Script Generator on retry"
    )
    retry_count: int = Field(
        default=0,
        description="How many compile-fix cycles have been attempted"
    )

    # ---- Renderer outputs ----
    output_video_path: Optional[str] = Field(
        default=None,
        description="Path to the rendered MP4 file (None if render failed)"
    )
    render_status: str = Field(
        default="pending",
        description="One of: pending, success, failed, skipped_max_retries"
    )
    pipeline_error: Optional[str] = Field(
        default=None,
        description="Structured error report if pipeline exits in failure state"
    )


# ---------------------------------------------------------------------------
# Structured outputs for LLM responses (internal to agents, not in state)
# ---------------------------------------------------------------------------

class IntentParseResult(BaseModel):
    """
    Returned by the LLM when parsing the user prompt.
    Wraps VideoIntent so we can add a confidence score separately.
    """
    intent: VideoIntent
    prompt_summary: str = Field(
        description="One sentence confirming what the model understood the user to want"
    )


class StoryboardJudgeResult(BaseModel):
    """
    Returned by the LLM-as-judge evaluation in the test suite.
    Used to score whether a generated storyboard is narratively coherent.
    """
    coherence_score: float = Field(
        ge=0.0, le=10.0,
        description="0-10 score for narrative coherence of the storyboard"
    )
    reasoning: str = Field(
        description="One sentence explaining the score"
    )
    passes: bool = Field(
        description="True if coherence_score >= 7.0"
    )
