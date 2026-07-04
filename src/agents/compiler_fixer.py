from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from src.state import PipelineState

REMOTION_DIR = Path(__file__).parent.parent.parent / "remotion"


def _run_tsc(script_path: str) -> tuple[bool, str]:
    """
    Run TypeScript compiler on the generated script.

    Returns:
        (success: bool, error_output: str)

    Strategy: try npx tsc (requires Node.js). If Node.js is not installed,
    fall back to a Python-based heuristic check that catches the most common
    Remotion-specific mistakes (missing imports, wrong prop names, etc.).
    """
    # ── Try real TypeScript compiler ──────────────────────────────────────
    tsc = shutil.which("npx")
    if tsc and REMOTION_DIR.exists() and (REMOTION_DIR / "package.json").exists():
        try:
            result = subprocess.run(
                ["npx", "tsc", "--noEmit", "--project",
                 str(REMOTION_DIR / "tsconfig.json")],
                capture_output=True, text=True, timeout=60,
                cwd=str(REMOTION_DIR),
            )
            if result.returncode == 0:
                return True, ""
            error = (result.stdout + result.stderr).strip()
            return False, error
        except subprocess.TimeoutExpired:
            return False, "TypeScript compiler timed out after 60 seconds"
        except Exception as e:
            pass  # fall through to heuristic check

    # ── Python heuristic check (fallback when Node.js unavailable) ────────
    return _heuristic_check(script_path)


def _heuristic_check(script_path: str) -> tuple[bool, str]:
    """
    Basic validation when tsc is not available.
    Catches the most common LLM mistakes in Remotion code.
    """
    try:
        code = Path(script_path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return False, f"Script not found at {script_path}"

    errors = []

    # Must import from remotion
    if "from 'remotion'" not in code and 'from "remotion"' not in code:
        errors.append("Missing import from 'remotion'")

    # Must have registerRoot
    if "registerRoot" not in code:
        errors.append("Missing registerRoot() call")

    # Must have a Composition
    if "<Composition" not in code:
        errors.append("Missing <Composition> element")

    # Must reference the correct composition ID
    if 'id="FotoOwlVideo"' not in code and "id='FotoOwlVideo'" not in code:
        errors.append('Missing or wrong composition id — must be "FotoOwlVideo"')

    # Must use staticFile for images (not hardcoded paths)
    if "require(" in code and "/images/" in code:
        errors.append("Use staticFile() instead of require() for images")

    # Must have at least one Sequence
    if "<Sequence" not in code:
        errors.append("No <Sequence> elements found — scenes must use <Sequence>")

    if errors:
        return False, "Heuristic validation errors:\n" + "\n".join(f"  - {e}" for e in errors)

    return True, ""


def compiler_fixer_node(state: PipelineState) -> dict:
    """LangGraph node for the Compiler & Fixer."""
    script_path = state.get("script_path", "")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    print(f"[CompilerFixer] Compiling script at {script_path} "
          f"(attempt {retry_count + 1}/{max_retries + 1})...")

    success, error = _run_tsc(script_path)

    if success:
        print("[CompilerFixer] ✓ Compilation successful")
        return {
            "compile_success": True,
            "compile_error": None,
        }

    # Compilation failed
    retry_count_new = retry_count + 1
    print(f"[CompilerFixer] ✗ Compilation failed (retry_count now {retry_count_new})")
    print(f"[CompilerFixer]   Error: {error[:200]}...")

    if retry_count_new >= max_retries:
        print(f"[CompilerFixer] Reached max retries ({max_retries}). "
              "Will route to Renderer for failure report.")
        return {
            "compile_success": False,
            "compile_error": error,
            "retry_count": retry_count_new,
            "render_status": "max_retries",
        }

    return {
        "compile_success": False,
        "compile_error": error,
        "retry_count": retry_count_new,
    }
