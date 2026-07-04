import os
import glob
from pathlib import Path

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

DATA_DIR        = Path(__file__).parent.parent.parent / "data"
STYLE_GUIDES_DIR = DATA_DIR / "style_guides"
REMOTION_DOCS_DIR = DATA_DIR / "remotion_docs"
CHROMA_DB_DIR   = Path(__file__).parent.parent.parent / ".chroma_db"


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """
    Returns the embedding model.

    We use gemini-embedding-001 for both collections.
    Cost note: embeddings are very cheap — a few cents for hundreds of
    documents. We pay this cost ONCE at setup, then retrieval is free.
    """
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        task_type="retrieval_document",
    )


def load_style_guides() -> list[Document]:
    """
    Load every style guide markdown file as ONE document (no chunking).

    The style name is stored in metadata so we can filter by style
    if we want to retrieve only the "cinematic" guide later.
    """
    docs = []
    for filepath in glob.glob(str(STYLE_GUIDES_DIR / "*.md")):
        style_name = Path(filepath).stem  # e.g. "cinematic"
        content = Path(filepath).read_text(encoding="utf-8")
        docs.append(Document(
            page_content=content,
            metadata={
                "source": filepath,
                "style_name": style_name,
                "doc_type": "style_guide",
            }
        ))
    return docs


def load_remotion_docs() -> list[Document]:
    """
    Load every Remotion API reference file as ONE document (no chunking).

    The function/component name is extracted from the filename for
    metadata — this lets the compiler agent retrieve the snippet most
    relevant to a specific TypeScript error.

    For example, a "useCurrentFrame is not defined" error should trigger
    retrieval of the "useCurrentFrame" snippet specifically.
    """
    docs = []
    for filepath in glob.glob(str(REMOTION_DOCS_DIR / "*.md")):
        api_name = Path(filepath).stem  # e.g. "useCurrentFrame"
        content = Path(filepath).read_text(encoding="utf-8")
        docs.append(Document(
            page_content=content,
            metadata={
                "source": filepath,
                "api_name": api_name,
                "doc_type": "remotion_api",
            }
        ))
    return docs


def seed_collections(force_reseed: bool = False) -> None:
    """
    Populate both ChromaDB collections from the data/ folder.

    Args:
        force_reseed: If True, deletes existing collections and rebuilds.
                      Useful when you add new documents to data/.
    """
    embeddings = get_embeddings()

    # ---- Style guides collection ----
    style_docs = load_style_guides()
    print(f"Seeding 'style_guides' collection with {len(style_docs)} documents...")

    style_db = Chroma(
        collection_name="style_guides",
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DB_DIR),
    )

    if force_reseed:
        style_db.delete_collection()
        style_db = Chroma(
            collection_name="style_guides",
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DB_DIR),
        )

    # Only add if the collection is empty (avoid duplicates on re-runs)
    existing = style_db._collection.count()
    if existing == 0:
        style_db.add_documents(style_docs)
        print(f"  Added {len(style_docs)} style guide documents.")
    else:
        print(f"  Already seeded ({existing} documents). Use force_reseed=True to reset.")

    # ---- Remotion API collection ----
    remotion_docs = load_remotion_docs()
    print(f"Seeding 'remotion_api' collection with {len(remotion_docs)} documents...")

    remotion_db = Chroma(
        collection_name="remotion_api",
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DB_DIR),
    )

    if force_reseed:
        remotion_db.delete_collection()
        remotion_db = Chroma(
            collection_name="remotion_api",
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DB_DIR),
        )

    existing = remotion_db._collection.count()
    if existing == 0:
        remotion_db.add_documents(remotion_docs)
        print(f"  Added {len(remotion_docs)} Remotion API documents.")
    else:
        print(f"  Already seeded ({existing} documents). Use force_reseed=True to reset.")

    print("\nRAG collections ready.")


if __name__ == "__main__":
    seed_collections()
