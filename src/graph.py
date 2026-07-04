from langgraph.graph import END, StateGraph

from src.agents.compiler_fixer import compiler_fixer_node
from src.agents.image_analyser import image_analyser_node
from src.agents.renderer import renderer_node
from src.agents.script_generator import script_generator_node
from src.agents.storyboard_writer import storyboard_writer_node
from src.state import PipelineState


# ── Conditional edge function ─────────────────────────────────────────────

def should_retry_or_render(state: PipelineState) -> str:
    """
    Decide what happens after compilation attempt.

    Returns the NAME of the next node as a string key that maps to
    the actual node in add_conditional_edges() below.

    Three outcomes:
        "renderer"       → compilation succeeded, proceed to render
        "script_generator" → compilation failed but retries remain
        "renderer"       → compilation failed AND retries exhausted
                           (Renderer handles this via render_status='max_retries')
    """
    if state.get("compile_success", False):
        return "renderer"

    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)

    if retry_count >= max_retries:
        return "renderer"   # renderer will write a failure report

    return "script_generator"


# ── Build the graph ───────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    """
    Construct and compile the LangGraph StateGraph.

    Returns a compiled graph ready to invoke with an initial state dict.
    """
    graph = StateGraph(PipelineState)

    # ── Add nodes ─────────────────────────────────────────────────────────
    graph.add_node("image_analyser",    image_analyser_node)
    graph.add_node("storyboard_writer", storyboard_writer_node)
    graph.add_node("script_generator",  script_generator_node)
    graph.add_node("compiler_fixer",    compiler_fixer_node)
    graph.add_node("renderer",          renderer_node)

    # ── Set entry point ───────────────────────────────────────────────────
    graph.set_entry_point("image_analyser")

    # ── Add deterministic edges ───────────────────────────────────────────
    graph.add_edge("image_analyser",    "storyboard_writer")
    graph.add_edge("storyboard_writer", "script_generator")
    graph.add_edge("script_generator",  "compiler_fixer")

    # ── Add the conditional edge (the retry loop) ─────────────────────────
    graph.add_conditional_edges(
        source="compiler_fixer",
        path=should_retry_or_render,
        path_map={
            "renderer":         "renderer",
            "script_generator": "script_generator",
        },
    )

    # ── Renderer always terminates the graph ──────────────────────────────
    graph.add_edge("renderer", END)

    return graph.compile()


# ── Convenience: export compiled graph ───────────────────────────────────
pipeline = build_graph()
