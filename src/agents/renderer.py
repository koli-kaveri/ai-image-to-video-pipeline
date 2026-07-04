from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from src.state import PipelineState

REMOTION_DIR = Path(__file__).parent.parent.parent / "remotion"
OUTPUT_DIR   = Path(__file__).parent.parent.parent / "output"
SAMPLE_DIR   = Path(__file__).parent.parent.parent / "sample_output"

COMPOSITION_ID = "FotoOwlVideo"
OUTPUT_FILE    = OUTPUT_DIR / "fotoowl_reel.mp4"


def _write_failure_report(state: PipelineState) -> str:
    """Write a structured failure report when max retries exceeded."""
    report = {
        "status": "pipeline_failed",
        "reason": "Exceeded maximum compile retries",
        "retry_count": state.get("retry_count", 0),
        "max_retries": state.get("max_retries", 3),
        "last_compile_error": state.get("compile_error", ""),
        "storyboard": state.get("storyboard", {}),
        "last_generated_script_path": state.get("script_path", ""),
        "instructions": (
            "The storyboard and generated script are available for manual review. "
            "Fix the TypeScript errors listed in last_compile_error and run: "
            "cd remotion && npm install && npx remotion render src/index.ts "
            f"{COMPOSITION_ID} --output ../output/fotoowl_reel.mp4"
        ),
    }

    SAMPLE_DIR.mkdir(exist_ok=True)
    report_path = SAMPLE_DIR / "failure_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[Renderer] Failure report written to {report_path}")
    return json.dumps(report, indent=2)


def _run_remotion_render(script_path: str) -> tuple[bool, str]:
    """
    Run the Remotion CLI render command.

    Returns:
        (success: bool, output_path_or_error: str)
    """
    npx = shutil.which("npx")
    if not npx:
        return False, "npx not found — Node.js is required for rendering. See README.md."

    if not (REMOTION_DIR / "node_modules").exists():
        return False, (
            "Remotion dependencies not installed. Run: cd remotion && npm install"
        )

    OUTPUT_DIR.mkdir(exist_ok=True)

    cmd = [
        "npx", "remotion", "render",
        "src/index.ts",          # entry point
        COMPOSITION_ID,           # composition id
        "--output", str(OUTPUT_FILE),
    ]

    print(f"[Renderer] Running: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300,
            cwd=str(REMOTION_DIR),
        )
        if result.returncode == 0 and OUTPUT_FILE.exists():
            size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)
            return True, str(OUTPUT_FILE)
        error = (result.stdout + result.stderr)[-2000:]
        return False, error
    except subprocess.TimeoutExpired:
        return False, "Remotion render timed out after 5 minutes"
    except Exception as e:
        return False, str(e)


def renderer_node(state: PipelineState) -> dict:
    """LangGraph node for the Renderer."""
    render_status = state.get("render_status", "pending")

    # ── Failure path: compilation never succeeded ─────────────────────────
    if render_status == "max_retries":
        print("[Renderer] Max retries reached — writing failure report")
        error_report = _write_failure_report(state)
        return {
            "output_video_path": None,
            "render_status": "failed",
            "pipeline_error": error_report,
        }

    # ── Success path: run Remotion render ─────────────────────────────────
    script_path = state.get("script_path", "")
    print(f"[Renderer] Starting Remotion render from {script_path}...")

    success, result = _run_remotion_render(script_path)

    if success:
        print(f"[Renderer] ✓ Video rendered successfully → {result}")
        return {
            "output_video_path": result,
            "render_status": "success",
            "pipeline_error": None,
        }

    print(f"[Renderer] ✗ Render failed: {result[:200]}")

    # Save sample output even if render failed
    _save_sample_output(state)

    return {
        "output_video_path": None,
        "render_status": "failed",
        "pipeline_error": result,
    }


def _save_sample_output(state: PipelineState) -> None:
    """Save pipeline artifacts to sample_output/ for reviewer inspection."""
    SAMPLE_DIR.mkdir(exist_ok=True)

    if state.get("storyboard"):
        path = SAMPLE_DIR / "storyboard.json"
        path.write_text(json.dumps(state["storyboard"], indent=2), encoding="utf-8")

    if state.get("remotion_script"):
        path = SAMPLE_DIR / "script.tsx"
        path.write_text(state["remotion_script"], encoding="utf-8")

    # Full pipeline state (minus the raw script to keep it readable)
    summary = {k: v for k, v in state.items() if k != "remotion_script"}
    summary["remotion_script"] = f"[see sample_output/script.tsx — {len(state.get('remotion_script',''))} chars]"
    path = SAMPLE_DIR / "pipeline_state.json"
    path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"[Renderer] Sample output saved to {SAMPLE_DIR}/")
