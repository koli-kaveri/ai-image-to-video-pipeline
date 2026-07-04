from typing import Any, Optional
from typing_extensions import TypedDict


class PipelineState(TypedDict, total=False):
    # ── Inputs (set by main.py before graph runs) ────────────────────────
    images_dir: str
    user_prompt: str
    max_retries: int

    # ── ImageAnalyser outputs ─────────────────────────────────────────────
    video_intent: Optional[dict]      # serialised VideoIntent
    image_analyses: list[dict]        # list of serialised ImageAnalysis
    selected_images: list[str]        # filenames chosen for the reel

    # ── StoryboardWriter output ───────────────────────────────────────────
    storyboard: Optional[dict]        # serialised Storyboard

    # ── ScriptGenerator outputs ───────────────────────────────────────────
    remotion_script: Optional[str]    # the full TSX source code
    script_path: Optional[str]        # path where it was written to disk

    # ── CompilerFixer outputs ─────────────────────────────────────────────
    compile_success: bool
    compile_error: Optional[str]      # raw tsc error — fed back to generator
    retry_count: int

    # ── Renderer outputs ──────────────────────────────────────────────────
    output_video_path: Optional[str]
    render_status: str                # pending | success | failed | max_retries
    pipeline_error: Optional[str]     # structured failure report
