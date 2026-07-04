from __future__ import annotations

import json
import os
from pathlib import Path

from langchain_google_genai import ChatGoogleGenerativeAI

from src.rag.retrieve import retrieve_error_fix_context, retrieve_remotion_context
from src.state import PipelineState

_MODEL = "gemini-2.5-flash"
SCRIPT_OUTPUT_PATH = Path(__file__).parent.parent.parent / "remotion" / "src" / "Video.tsx"


def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=_MODEL, temperature=0.1)


_FIRST_PASS_PROMPT = """You are an expert TypeScript developer building a Remotion video composition.

RELEVANT REMOTION API DOCUMENTATION:
{api_docs}

STORYBOARD TO IMPLEMENT:
{storyboard_json}

VIDEO INTENT:
{intent_json}

TASK:
Write a complete, valid TypeScript/React Remotion composition file that implements this storyboard.

REQUIREMENTS:
1. The file must be self-contained — include all imports at the top
2. Use <Sequence from={{N}} durationInFrames={{N}}> for each scene
3. Use useCurrentFrame() + interpolate() for ALL animations
4. Use staticFile('images/FILENAME') to reference images — do NOT hardcode paths
5. The composition id must be exactly "FotoOwlVideo"
6. Include registerRoot() at the bottom of the file
7. total durationInFrames in <Composition> must equal {total_frames}
8. fps must be 30
9. width=1920, height=1080
10. Write clean, readable TypeScript — no any types, no console.log

IMPORTANT: Return ONLY the TypeScript code. No markdown fences, no explanation.
"""

_RETRY_PROMPT = """You are fixing a TypeScript Remotion composition that failed to compile.

COMPILATION ERROR:
{error}

RELEVANT API FIX (from documentation):
{api_fix}

PREVIOUS BROKEN SCRIPT:
{previous_script}

TASK:
Fix the compilation error. Read the error message carefully — it tells you exactly
what line and what problem. Use the API documentation above for correct syntax.

REQUIREMENTS (same as before):
- Composition id must be "FotoOwlVideo"
- fps=30, width=1920, height=1080
- durationInFrames={total_frames}
- registerRoot() at the bottom
- staticFile() for image paths
- Return ONLY the corrected TypeScript code, no markdown, no explanation.
"""


def generate_script(
    storyboard: dict,
    video_intent: dict,
    retry_count: int = 0,
    compile_error: str | None = None,
    previous_script: str | None = None,
) -> str:
    """
    Generate or fix a Remotion TSX composition.

    Args:
        storyboard:      The structured storyboard dict
        video_intent:    Parsed VideoIntent dict
        retry_count:     0 = first pass; >0 = fixing a compile error
        compile_error:   The tsc error output (on retry)
        previous_script: The broken script (on retry)

    Returns:
        The TSX source code as a string (no markdown fences)
    """
    total_frames = storyboard.get("total_duration_frames", 300)
    llm = _get_llm()

    if retry_count == 0:
        # First pass — retrieve general Remotion API context
        task_desc = (
            f"photo slideshow with {storyboard.get('scenes', [{}])[0].get('transition_in', 'fade')} "
            f"transitions, {video_intent.get('pacing', 'medium')} pacing, captions"
        )
        api_docs = retrieve_remotion_context(task_desc, k=3)

        prompt = _FIRST_PASS_PROMPT.format(
            api_docs=api_docs,
            storyboard_json=json.dumps(storyboard, indent=2),
            intent_json=json.dumps(video_intent, indent=2),
            total_frames=total_frames,
        )
    else:
        # Retry — retrieve fix targeted at the specific error
        api_fix = retrieve_error_fix_context(compile_error or "")

        prompt = _RETRY_PROMPT.format(
            error=compile_error or "Unknown error",
            api_fix=api_fix,
            previous_script=previous_script or "",
            total_frames=total_frames,
        )

    raw = llm.invoke(prompt)
    code = raw.content if hasattr(raw, "content") else str(raw)

    # Strip markdown fences if the model added them despite instructions
    code = code.strip()
    if code.startswith("```"):
        lines = code.split("\n")
        code = "\n".join(lines[1:-1]) if lines[-1].startswith("```") else "\n".join(lines[1:])

    return code.strip()


def script_generator_node(state: PipelineState) -> dict:
    """LangGraph node for the Script Generator."""
    storyboard = state.get("storyboard", {})
    video_intent = state.get("video_intent", {})
    retry_count = state.get("retry_count", 0)
    compile_error = state.get("compile_error")
    previous_script = state.get("remotion_script")

    if retry_count == 0:
        print("[ScriptGenerator] Writing Remotion composition (first pass)...")
    else:
        print(f"[ScriptGenerator] Fixing script (retry {retry_count})...")
        print(f"[ScriptGenerator] Error: {(compile_error or '')[:120]}...")

    script = generate_script(
        storyboard=storyboard,
        video_intent=video_intent,
        retry_count=retry_count,
        compile_error=compile_error,
        previous_script=previous_script,
    )

    # Write to disk so the compiler can find it
    SCRIPT_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCRIPT_OUTPUT_PATH.write_text(script, encoding="utf-8")
    print(f"[ScriptGenerator] Script written to {SCRIPT_OUTPUT_PATH} "
          f"({len(script)} chars)")

    return {
        "remotion_script": script,
        "script_path": str(SCRIPT_OUTPUT_PATH),
    }
