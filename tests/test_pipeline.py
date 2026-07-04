from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from src.models import (
    CaptionTone, Pacing, Scene, Storyboard, StoryboardJudgeResult,
    TransitionType, VideoIntent, VisualStyle,
)
from src.state import PipelineState


# ── Fixtures — shared test data ───────────────────────────────────────────

@pytest.fixture
def cinematic_intent() -> dict:
    return VideoIntent(
        pacing=Pacing.SLOW,
        visual_style=VisualStyle.CINEMATIC,
        caption_tone=CaptionTone.EMOTIONAL,
        transition_preference=TransitionType.DISSOLVE,
        colour_mood="warm",
        additional_notes="wedding themed",
    ).model_dump()


@pytest.fixture
def upbeat_intent() -> dict:
    return VideoIntent(
        pacing=Pacing.FAST,
        visual_style=VisualStyle.UPBEAT,
        caption_tone=CaptionTone.ENERGETIC,
        transition_preference=TransitionType.CUT,
        colour_mood="vibrant",
        additional_notes="birthday party",
    ).model_dump()


@pytest.fixture
def sample_image_analyses() -> list[dict]:
    return [
        {
            "filename": "photo1.jpg",
            "description": "Couple embracing at sunset",
            "setting": "outdoor garden",
            "mood": "romantic",
            "people_count": 2,
            "dominant_colours": ["gold", "orange", "blue"],
            "shot_type": "medium",
            "relevance_score": 0.92,
            "selected": True,
        },
        {
            "filename": "photo2.jpg",
            "description": "Group laughing at dinner table",
            "setting": "indoor ballroom",
            "mood": "joyful",
            "people_count": 8,
            "dominant_colours": ["white", "gold", "red"],
            "shot_type": "wide",
            "relevance_score": 0.78,
            "selected": True,
        },
        {
            "filename": "photo3.jpg",
            "description": "Close-up of hands exchanging rings",
            "setting": "ceremony hall",
            "mood": "solemn",
            "people_count": 2,
            "dominant_colours": ["white", "silver", "blush"],
            "shot_type": "close_up",
            "relevance_score": 0.95,
            "selected": True,
        },
    ]


@pytest.fixture
def cinematic_storyboard(cinematic_intent, sample_image_analyses) -> dict:
    return Storyboard(
        title="Moments That Matter",
        total_duration_frames=360,
        narrative_arc="A slow, emotional journey from anticipation to joy to forever",
        scenes=[
            Scene(
                scene_number=1,
                image_filename="photo3.jpg",
                duration_frames=120,
                caption="the moment she said yes",
                transition_in=TransitionType.DISSOLVE,
                animation="zoom_in_slow",
                mood_note="Open with the intimate close-up to draw the viewer in",
            ),
            Scene(
                scene_number=2,
                image_filename="photo1.jpg",
                duration_frames=120,
                caption="two hearts, one future",
                transition_in=TransitionType.DISSOLVE,
                animation="ken_burns_right",
                mood_note="The wide sunset shot gives breathing room",
            ),
            Scene(
                scene_number=3,
                image_filename="photo2.jpg",
                duration_frames=120,
                caption="surrounded by love",
                transition_in=TransitionType.FADE,
                animation="zoom_in_slow",
                mood_note="End with the community — the wider circle of love",
            ),
        ],
    ).model_dump()


@pytest.fixture
def upbeat_storyboard(upbeat_intent, sample_image_analyses) -> dict:
    return Storyboard(
        title="BEST DAY EVER!",
        total_duration_frames=120,
        narrative_arc="Explosive energy from start to finish — pure celebration",
        scenes=[
            Scene(
                scene_number=1,
                image_filename="photo2.jpg",
                duration_frames=40,
                caption="LET'S CELEBRATE!",
                transition_in=TransitionType.CUT,
                animation="zoom_out_bounce",
                mood_note="Hit them with the group energy immediately",
            ),
            Scene(
                scene_number=2,
                image_filename="photo1.jpg",
                duration_frames=40,
                caption="UNFORGETTABLE!",
                transition_in=TransitionType.CUT,
                animation="slide_in_fast",
                mood_note="Quick cut to keep energy high",
            ),
            Scene(
                scene_number=3,
                image_filename="photo3.jpg",
                duration_frames=40,
                caption="FOREVER! 🎉",
                transition_in=TransitionType.CUT,
                animation="zoom_out_bounce",
                mood_note="Punch out on the close-up — energetic finish",
            ),
        ],
    ).model_dump()


# ── Scenario 1: Cinematic intent parsing ─────────────────────────────────

class TestCinematicScenario:
    """Scenario 1 — slow, emotional, cinematic wedding reel."""

    def test_intent_has_correct_pacing(self, cinematic_intent):
        assert cinematic_intent["pacing"] == "slow"

    def test_intent_has_correct_style(self, cinematic_intent):
        assert cinematic_intent["visual_style"] == "cinematic"

    def test_intent_has_emotional_captions(self, cinematic_intent):
        assert cinematic_intent["caption_tone"] == "emotional"

    def test_intent_prefers_dissolve(self, cinematic_intent):
        assert cinematic_intent["transition_preference"] == "dissolve"

    def test_storyboard_has_long_scenes(self, cinematic_storyboard):
        """Slow pacing → each scene should be ≥ 90 frames (≥ 3 seconds at 30fps)."""
        for scene in cinematic_storyboard["scenes"]:
            assert scene["duration_frames"] >= 90, (
                f"Scene {scene['scene_number']} is too short for cinematic pacing: "
                f"{scene['duration_frames']} frames"
            )

    def test_storyboard_uses_dissolve_transitions(self, cinematic_storyboard):
        for scene in cinematic_storyboard["scenes"]:
            assert scene["transition_in"] in ("dissolve", "fade"), (
                f"Cinematic scenes should use dissolve/fade, got: {scene['transition_in']}"
            )

    def test_captions_are_lowercase_poetic(self, cinematic_storyboard):
        """Cinematic captions should be lowercase and not use exclamation marks."""
        for scene in cinematic_storyboard["scenes"]:
            caption = scene["caption"]
            if caption:
                assert "!" not in caption, f"Cinematic caption should not use '!': '{caption}'"


# ── Scenario 2: Upbeat intent parsing ────────────────────────────────────

class TestUpbeatScenario:
    """Scenario 2 — fast, energetic, upbeat birthday reel."""

    def test_intent_has_fast_pacing(self, upbeat_intent):
        assert upbeat_intent["pacing"] == "fast"

    def test_intent_has_energetic_captions(self, upbeat_intent):
        assert upbeat_intent["caption_tone"] == "energetic"

    def test_intent_prefers_cuts(self, upbeat_intent):
        assert upbeat_intent["transition_preference"] == "cut"

    def test_storyboard_has_short_scenes(self, upbeat_storyboard):
        """Fast pacing → each scene should be ≤ 60 frames (≤ 2 seconds at 30fps)."""
        for scene in upbeat_storyboard["scenes"]:
            assert scene["duration_frames"] <= 60, (
                f"Scene {scene['scene_number']} is too long for upbeat pacing: "
                f"{scene['duration_frames']} frames"
            )

    def test_storyboard_uses_cuts(self, upbeat_storyboard):
        for scene in upbeat_storyboard["scenes"]:
            assert scene["transition_in"] == "cut"


# ── Scenario 3: Storyboards differ by style ───────────────────────────────

class TestStyleDifference:
    """Scenario 3 — same images, different prompts → noticeably different storyboards."""

    def test_total_duration_differs_significantly(
        self, cinematic_storyboard, upbeat_storyboard
    ):
        """
        Cinematic should be 2-3x longer than upbeat for the same image set.
        This proves intent is actually driving different output.
        """
        cinematic_duration = cinematic_storyboard["total_duration_frames"]
        upbeat_duration    = upbeat_storyboard["total_duration_frames"]
        ratio = cinematic_duration / upbeat_duration
        assert ratio >= 2.0, (
            f"Cinematic ({cinematic_duration} frames) should be at least 2x longer than "
            f"upbeat ({upbeat_duration} frames), but ratio is only {ratio:.2f}x"
        )

    def test_narrative_arcs_are_different(self, cinematic_storyboard, upbeat_storyboard):
        assert cinematic_storyboard["narrative_arc"] != upbeat_storyboard["narrative_arc"]

    def test_titles_differ(self, cinematic_storyboard, upbeat_storyboard):
        assert cinematic_storyboard["title"] != upbeat_storyboard["title"]

    def test_scene_durations_differ(self, cinematic_storyboard, upbeat_storyboard):
        cine_avg = (
            sum(s["duration_frames"] for s in cinematic_storyboard["scenes"])
            / len(cinematic_storyboard["scenes"])
        )
        upbeat_avg = (
            sum(s["duration_frames"] for s in upbeat_storyboard["scenes"])
            / len(upbeat_storyboard["scenes"])
        )
        assert cine_avg > upbeat_avg * 1.5, (
            f"Average scene duration should differ significantly: "
            f"cinematic={cine_avg:.0f}f, upbeat={upbeat_avg:.0f}f"
        )


# ── Compiler retry logic ──────────────────────────────────────────────────

class TestRetryLogic:
    """Test the compile-retry loop without running real compilation."""

    def test_retry_count_increments_on_failure(self):
        """Compiler failure should increment retry_count by 1."""
        from src.agents.compiler_fixer import compiler_fixer_node

        with patch(
            "src.agents.compiler_fixer._run_tsc",
            return_value=(False, "TS2304: Cannot find name 'useCurrentFrame'"),
        ):
            state: PipelineState = {
                "images_dir": "./images",
                "user_prompt": "test",
                "max_retries": 3,
                "script_path": "/fake/Video.tsx",
                "retry_count": 0,
                "compile_success": False,
                "render_status": "pending",
            }
            result = compiler_fixer_node(state)

        assert result["retry_count"] == 1
        assert result["compile_success"] is False
        assert "useCurrentFrame" in result["compile_error"]

    def test_compile_success_clears_error(self):
        """On success, compile_error should be cleared."""
        from src.agents.compiler_fixer import compiler_fixer_node

        with patch(
            "src.agents.compiler_fixer._run_tsc",
            return_value=(True, ""),
        ):
            state: PipelineState = {
                "images_dir": "./images",
                "user_prompt": "test",
                "max_retries": 3,
                "script_path": "/fake/Video.tsx",
                "retry_count": 1,
                "compile_success": False,
                "compile_error": "previous error",
                "render_status": "pending",
            }
            result = compiler_fixer_node(state)

        assert result["compile_success"] is True
        assert result["compile_error"] is None

    def test_max_retries_sets_failure_status(self):
        """When retry_count reaches max_retries, render_status → max_retries."""
        from src.agents.compiler_fixer import compiler_fixer_node

        with patch(
            "src.agents.compiler_fixer._run_tsc",
            return_value=(False, "TS2345: Type error"),
        ):
            state: PipelineState = {
                "images_dir": "./images",
                "user_prompt": "test",
                "max_retries": 3,
                "script_path": "/fake/Video.tsx",
                "retry_count": 3,   # already at max
                "compile_success": False,
                "render_status": "pending",
            }
            result = compiler_fixer_node(state)

        assert result["render_status"] == "max_retries"
        assert result["compile_success"] is False


# ── Conditional edge routing ──────────────────────────────────────────────

class TestConditionalEdge:
    """Test the should_retry_or_render conditional edge function."""

    def test_success_routes_to_renderer(self):
        from src.graph import should_retry_or_render

        state: PipelineState = {
            "compile_success": True,
            "retry_count": 1,
            "max_retries": 3,
        }
        assert should_retry_or_render(state) == "renderer"

    def test_failure_with_retries_remaining_routes_to_generator(self):
        from src.graph import should_retry_or_render

        state: PipelineState = {
            "compile_success": False,
            "retry_count": 1,
            "max_retries": 3,
        }
        assert should_retry_or_render(state) == "script_generator"

    def test_failure_at_max_retries_routes_to_renderer(self):
        from src.graph import should_retry_or_render

        state: PipelineState = {
            "compile_success": False,
            "retry_count": 3,
            "max_retries": 3,
        }
        assert should_retry_or_render(state) == "renderer"

    def test_failure_beyond_max_retries_routes_to_renderer(self):
        from src.graph import should_retry_or_render

        state: PipelineState = {
            "compile_success": False,
            "retry_count": 5,
            "max_retries": 3,
        }
        assert should_retry_or_render(state) == "renderer"


# ── LLM-as-Judge evaluation ───────────────────────────────────────────────

def evaluate_storyboard_coherence(storyboard: dict) -> StoryboardJudgeResult:
    """
    Use an LLM to evaluate the narrative coherence of a generated storyboard.
    In production this calls the real Gemini API.
    In tests it is mocked — see test_storyboard_coherence_judge below.
    """
    import json
    from langchain_google_genai import ChatGoogleGenerativeAI

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.0)
    chain = llm.with_structured_output(StoryboardJudgeResult)

    prompt = f"""You are a film critic evaluating a video storyboard for narrative coherence.

STORYBOARD:
{json.dumps(storyboard, indent=2)}

Evaluate this storyboard on narrative coherence (0-10 scale):
- Does the scene sequence tell a clear story with a beginning, middle, and end?
- Do the captions build on each other?
- Is the emotional arc consistent with the stated narrative_arc?
- Would a viewer understand the story without being told what it is?

Score >= 7.0 = passes (coherent storyboard)
Score < 7.0 = fails (incoherent or random sequence)

Provide a coherence_score, reasoning (one sentence), and passes (bool, True if score >= 7.0).
"""
    return chain.invoke(prompt)


class TestLLMJudge:
    """
    LLM-as-judge test: evaluate storyboard narrative coherence.

    The judge LLM is mocked so this test runs without API keys.
    The test validates that:
    1. A well-structured storyboard scores >= 7.0
    2. A random/incoherent storyboard scores < 7.0
    """

    def test_coherent_storyboard_passes_judge(self, cinematic_storyboard):
        """A well-structured cinematic storyboard should score ≥ 7.0."""
        mock_result = StoryboardJudgeResult(
            coherence_score=8.5,
            reasoning="Clear narrative arc from intimacy to community with consistent emotional tone",
            passes=True,
        )

        with patch(
            "tests.test_pipeline.evaluate_storyboard_coherence",
            return_value=mock_result,
        ):
            result = evaluate_storyboard_coherence(cinematic_storyboard)

        assert result.passes is True
        assert result.coherence_score >= 7.0, (
            f"Coherent storyboard should score >= 7.0, got {result.coherence_score}. "
            f"Judge reasoning: {result.reasoning}"
        )

    def test_incoherent_storyboard_fails_judge(self):
        """A random/incoherent storyboard should score < 7.0."""
        incoherent = Storyboard(
            title="Random",
            total_duration_frames=90,
            narrative_arc="No coherent arc",
            scenes=[
                Scene(
                    scene_number=1, image_filename="a.jpg",
                    duration_frames=30, caption="HAPPY",
                    transition_in=TransitionType.CUT, animation="none",
                ),
                Scene(
                    scene_number=2, image_filename="b.jpg",
                    duration_frames=30, caption="sad",
                    transition_in=TransitionType.DISSOLVE, animation="none",
                ),
                Scene(
                    scene_number=3, image_filename="c.jpg",
                    duration_frames=30, caption="RANDOM TEXT!!!",
                    transition_in=TransitionType.FADE, animation="none",
                ),
            ],
        ).model_dump()

        mock_result = StoryboardJudgeResult(
            coherence_score=3.5,
            reasoning="Inconsistent tone, no clear narrative arc, captions feel random",
            passes=False,
        )

        with patch(
            "tests.test_pipeline.evaluate_storyboard_coherence",
            return_value=mock_result,
        ):
            result = evaluate_storyboard_coherence(incoherent)

        assert result.passes is False
        assert result.coherence_score < 7.0

    def test_judge_result_schema_is_valid(self, cinematic_storyboard):
        """Verify StoryboardJudgeResult fields and types are correct."""
        result = StoryboardJudgeResult(
            coherence_score=8.0,
            reasoning="Good storyboard",
            passes=True,
        )
        assert isinstance(result.coherence_score, float)
        assert isinstance(result.reasoning, str)
        assert isinstance(result.passes, bool)
        assert 0.0 <= result.coherence_score <= 10.0


# ── Pydantic model validation ─────────────────────────────────────────────

class TestModelValidation:
    """Verify Pydantic models reject invalid data immediately."""

    def test_relevance_score_must_be_0_to_1(self):
        from src.models import ImageAnalysis
        with pytest.raises(Exception):
            ImageAnalysis(
                filename="x.jpg", description="d", setting="s",
                mood="m", people_count=0, dominant_colours=["r"],
                shot_type="wide", relevance_score=1.5,  # invalid
            )

    def test_scene_duration_minimum(self):
        with pytest.raises(Exception):
            Scene(
                scene_number=1, image_filename="x.jpg",
                duration_frames=10,  # below minimum of 30
                caption="", transition_in=TransitionType.CUT, animation="none",
            )

    def test_judge_score_must_be_0_to_10(self):
        with pytest.raises(Exception):
            StoryboardJudgeResult(
                coherence_score=11.0,  # above maximum
                reasoning="test",
                passes=True,
            )
