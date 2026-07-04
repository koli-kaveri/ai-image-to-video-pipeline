import os
from pathlib import Path
from typing import Optional

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings


CHROMA_DB_DIR = Path(__file__).parent.parent.parent / ".chroma_db"


def _get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Query-time embeddings — same model as seeding for consistent vector space."""
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        task_type="retrieval_query",  # Different task_type for queries vs documents
    )


def _get_collection(collection_name: str) -> Chroma:
    return Chroma(
        collection_name=collection_name,
        embedding_function=_get_embeddings(),
        persist_directory=str(CHROMA_DB_DIR),
    )


def retrieve_style_context(visual_style: str) -> str:
    """
    Retrieve the style guide for a specific visual style.

    Called by: Storyboard Writer, before generating the storyboard.

    Args:
        visual_style: One of "cinematic", "upbeat", "corporate", etc.
                      Must match a style_guides/*.md filename.

    Returns:
        The full style guide content as a string, or a default message
        if the style is not found.

    WHY METADATA FILTER INSTEAD OF SEMANTIC SEARCH?
    If we used semantic search here, "upbeat birthday" might return
    the "corporate" guide because both discuss "professional" contexts.
    A metadata filter on style_name guarantees we get exactly the right
    guide — deterministic retrieval for a deterministic choice.
    """
    db = _get_collection("style_guides")

    # Metadata filter: only return documents where style_name == visual_style
    results = db.get(
        where={"style_name": visual_style},
        include=["documents"],
    )

    if results["documents"]:
        return results["documents"][0]

    # Fallback: semantic search if exact match not found
    fallback = db.similarity_search(visual_style, k=1)
    if fallback:
        return fallback[0].page_content

    return f"No style guide found for '{visual_style}'. Use general principles."


def retrieve_remotion_context(task_description: str, k: int = 2) -> str:
    """
    Retrieve relevant Remotion API documentation for a code generation task.

    Called by: Script Generator, before writing the Remotion composition.

    Args:
        task_description: What the Script Generator is about to build.
                         e.g. "photo slideshow with fade transitions and captions"
        k: Number of API snippets to retrieve (default 2 keeps context short)

    Returns:
        Concatenated relevant API documentation as a single string.

    WHY SEMANTIC SEARCH HERE?
    Unlike style guides, we don't know in advance which Remotion APIs
    the script will need. Semantic search finds the right APIs based
    on what the task description sounds like — "fade transition" →
    "interpolate()" + "Sequence" component.
    """
    db = _get_collection("remotion_api")
    results = db.similarity_search(task_description, k=k)

    if not results:
        return "No Remotion API documentation found. Use standard Remotion patterns."

    parts = []
    for doc in results:
        api_name = doc.metadata.get("api_name", "unknown")
        parts.append(f"--- {api_name} ---\n{doc.page_content}")

    return "\n\n".join(parts)


def retrieve_error_fix_context(error_message: str) -> str:
    """
    Retrieve the Remotion API snippet most relevant to a compile error.

    Called by: Compiler & Fixer, on each compile failure, before sending
               the error back to Script Generator.

    Args:
        error_message: The raw TypeScript compiler error output.

    Returns:
        The most relevant API documentation to help fix this specific error.

    WHY THIS MATTERS:
    Without RAG, the Script Generator on retry only sees the error message.
    With RAG, it also sees the CORRECT usage of the API that caused the error.
    This is the difference between "try again" and "here is how to do it right."

    Example: error = "Property 'from' does not exist on type..."
    → retrieves the <Sequence> component doc showing the correct props
    """
    db = _get_collection("remotion_api")

    # Use the error message directly as the search query —
    # error text contains the function/component name that failed
    results = db.similarity_search(error_message, k=1)

    if not results:
        return "No specific fix documentation found. Check Remotion documentation at https://www.remotion.dev/docs"

    api_name = results[0].metadata.get("api_name", "unknown")
    return f"Relevant API reference for this error ({api_name}):\n\n{results[0].page_content}"


def is_rag_ready() -> bool:
    """
    Returns True if both ChromaDB collections have been seeded.
    Used by main.py to check setup before running the pipeline.
    """
    try:
        style_db = _get_collection("style_guides")
        remotion_db = _get_collection("remotion_api")
        return (
            style_db._collection.count() > 0
            and remotion_db._collection.count() > 0
        )
    except Exception:
        return False
