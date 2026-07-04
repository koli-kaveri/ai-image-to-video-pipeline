import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def check_api_key() -> None:
    if not os.getenv("GOOGLE_API_KEY"):
        print("ERROR: GOOGLE_API_KEY not set.")
        print("  1. Copy .env.example to .env")
        print("  2. Add your Gemini API key from https://aistudio.google.com")
        sys.exit(1)


def seed_rag() -> None:
    """Seed the ChromaDB RAG collections (run once before pipeline)."""
    print("Seeding RAG collections...")
    from src.rag.seed import seed_collections
    seed_collections()
    print("Done. RAG is ready.")


def run_pipeline(images_dir: str, user_prompt: str, max_retries: int = 3) -> dict:
    """Run the full LangGraph pipeline and return the final state."""
    from src.graph import pipeline
    from src.rag.retrieve import is_rag_ready

    if not is_rag_ready():
        print("WARNING: RAG collections not seeded. Run: python main.py --seed-rag")
        print("Continuing without RAG context...")

    initial_state = {
        "images_dir": images_dir,
        "user_prompt": user_prompt,
        "max_retries": max_retries,
        "image_analyses": [],
        "selected_images": [],
        "compile_success": False,
        "compile_error": None,
        "retry_count": 0,
        "render_status": "pending",
        "pipeline_error": None,
    }

    print(f"\n{'='*60}")
    print(f"FotoOwl Pipeline Starting")
    print(f"  Images:  {images_dir}")
    print(f"  Prompt:  {user_prompt[:80]}")
    print(f"  Retries: {max_retries}")
    print(f"{'='*60}\n")

    final_state = pipeline.invoke(initial_state)

    print(f"\n{'='*60}")
    print(f"Pipeline Complete")
    print(f"  Status:  {final_state.get('render_status', 'unknown')}")
    if final_state.get("output_video_path"):
        print(f"  Video:   {final_state['output_video_path']}")
    if final_state.get("pipeline_error"):
        print(f"  Error:   {str(final_state['pipeline_error'])[:200]}")
    print(f"  Retries: {final_state.get('retry_count', 0)}")
    print(f"{'='*60}\n")

    return final_state


def main() -> None:
    parser = argparse.ArgumentParser(
        description="FotoOwl Image-to-Video Multiagent Pipeline"
    )
    parser.add_argument(
        "--images", default="./images",
        help="Path to folder containing input images (default: ./images)"
    )
    parser.add_argument(
        "--prompt", default="Cinematic event reel, slow and emotional, warm tones",
        help="Creative brief describing the desired video style"
    )
    parser.add_argument(
        "--max-retries", type=int, default=3,
        help="Maximum compile retry attempts (default: 3)"
    )
    parser.add_argument(
        "--seed-rag", action="store_true",
        help="Seed the ChromaDB RAG collections and exit"
    )

    args = parser.parse_args()
    check_api_key()

    if args.seed_rag:
        seed_rag()
        return

    images_dir = args.images
    if not Path(images_dir).exists():
        print(f"WARNING: Images directory '{images_dir}' not found.")
        print("Pipeline will use placeholder image data.")
        Path(images_dir).mkdir(parents=True, exist_ok=True)

    final_state = run_pipeline(
        images_dir=images_dir,
        user_prompt=args.prompt,
        max_retries=args.max_retries,
    )

    # Print a quick summary of outputs
    storyboard = final_state.get("storyboard", {})
    if storyboard:
        scenes = storyboard.get("scenes", [])
        print(f"Storyboard: {len(scenes)} scenes, "
              f"{storyboard.get('total_duration_frames', 0)/30:.1f}s")
        print(f"Arc: {storyboard.get('narrative_arc', '')}")

    print("\nSample output files:")
    for f in Path("sample_output").glob("*"):
        print(f"  {f}")


if __name__ == "__main__":
    main()
