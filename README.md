# Image-to-Video Multi-Agent Pipeline

A multi-agent pipeline built using LangGraph that converts a set of images and a user prompt into a video storyboard and Remotion script.

## Architecture

The pipeline is a **LangGraph StateGraph** with five nodes and one conditional edge
(the compile-retry loop). All five nodes share a single typed state object
(`PipelineState`) — the shared "whiteboard" that each agent reads from and writes to.

```mermaid
graph TD
    A([START]) --> B[image_analyser]
    B --> C[storyboard_writer]
    C --> D[script_generator]
    D --> E[compiler_fixer]
    E -->|compile_success = True| F[renderer]
    E -->|fail · retry < max| D
    E -->|fail · retry ≥ max| F
    F --> G([END])

    style B fill:#7F77DD,color:#fff
    style C fill:#1D9E75,color:#fff
    style D fill:#EF9F27,color:#fff
    style E fill:#D85A30,color:#fff
    style F fill:#378ADD,color:#fff
```

### The five nodes

| # | Node | LLM | Responsibility |
|---|------|-----|----------------|
| 1 | `image_analyser` | gemini-2.5-flash (vision) | Parse user prompt → `VideoIntent`; analyse every image with vision model; rank by relevance; select subset |
| 2 | `storyboard_writer` | gemini-2.5-pro | Retrieve style guide from RAG; write structured `Storyboard` (scenes, durations, captions, animations) |
| 3 | `script_generator` | gemini-2.5-flash | Retrieve Remotion API snippets from RAG; generate complete TypeScript/JSX composition; on retry: use error + targeted RAG fix |
| 4 | `compiler_fixer` | none | Run `tsc --noEmit`; on fail: extract error, increment `retry_count`, route back to generator; on max retries: route to failure renderer |
| 5 | `renderer` | none | Run Remotion CLI render; on failure state: write structured JSON failure report instead of crashing |

### The conditional edge

The `should_retry_or_render` function decides whether the pipeline should retry script generation or continue to rendering.

```python
def should_retry_or_render(state: PipelineState) -> str:
    if state.get("compile_success"):
        return "renderer"                     # ✓ compiled — render it
    if state.get("retry_count") >= state.get("max_retries", 3):
        return "renderer"                     # ✗ exhausted retries — fail gracefully
    return "script_generator"                 # ✗ failed but retries remain — fix it
```

If compilation fails, the error is stored in the pipeline state. During the next retry, the Script Generator uses the error along with relevant RAG context to generate an updated script.

---

## Model Selection

| Agent | Model | Reason |
|--------|--------|--------|
| Image Analyzer | Gemini 2.5 Flash | Image understanding and intent extraction |
| Storyboard Writer | Gemini 2.5 Pro | Better creative reasoning |
| Script Generator | Gemini 2.5 Flash | Fast TypeScript generation |
| Compiler | None | Uses TypeScript compiler |
| Renderer | None | Uses Remotion CLI |

---

## RAG

The project uses two ChromaDB collections.

### Style Guides
Contains predefined styles such as cinematic, upbeat and corporate. The Storyboard Writer retrieves the selected style based on the user's prompt.

### Remotion API
Contains Remotion documentation. The Script Generator retrieves relevant API references while generating the video script and also during retry when compilation errors occur.

Embedding Model:
- gemini-embedding-001

---

## Setup

### Requirements

- Python 3.11+
- Node.js 18+ (for Remotion rendering — optional for pipeline logic)
- A free Google Gemini API key from [aistudio.google.com](https://aistudio.google.com)

### 1. Python setup

```bash
git clone <repo-url>
cd fotoowl-pipeline

pip install -r requirements.txt
```

### 2. Environment

```bash
cp .env.example .env
# Edit .env and set GOOGLE_API_KEY=your_key_here
```

### 3. Seed the RAG collections (once)

```bash
python main.py --seed-rag
```

This reads `data/style_guides/` and `data/remotion_docs/`, embeds every document,
and stores them in a local `.chroma_db/` folder. 

### 4. Remotion setup (for video rendering)

```bash
cd remotion
npm install
cd ..
```

Place your input images in a folder (e.g. `./images/`).

### 5. Run the pipeline

```bash
# Cinematic wedding reel
python main.py --images ./images --prompt "Cinematic wedding reel, slow and emotional, warm tones"

# Upbeat birthday reel
python main.py --images ./images --prompt "Upbeat birthday party reel, fast cuts, bold energetic captions"

# Corporate event highlights
python main.py --images ./images --prompt "Professional corporate summit highlights, clean and authoritative"
```

---

## Usage

```
usage: main.py [-h] [--images IMAGES] [--prompt PROMPT]
               [--max-retries MAX_RETRIES] [--seed-rag]

options:
  --images IMAGES       Path to input images folder (default: ./images)
  --prompt PROMPT       Creative brief for the video style
  --max-retries N       Max compile retry attempts (default: 3)
  --seed-rag            Seed ChromaDB collections and exit
```

---

## Running Tests
```bash
pytest tests -v
```

### LLM-as-judge

`TestLLMJudge` evaluates storyboard narrative coherence using an LLM judge.
In tests the judge is mocked. In production call `evaluate_storyboard_coherence()`
directly — it invokes `gemini-2.5-flash` with a structured rubric and returns
a `StoryboardJudgeResult` with `coherence_score` (0–10) and `passes` (True if ≥ 7.0).

---

## Output

The pipeline generates the following output files:

| File | Contents |
|------|----------|
| `storyboard.json` | Structured storyboard: scenes, durations, captions, animations |
| `script.tsx` | Generated Remotion TypeScript composition |
| `pipeline_state.json` | Full pipeline state at completion |
| `failure_report.json` | Structured error report (only if compile failed after max retries) |

If rendering succeeds: `output/fotoowl_reel.mp4`

---

## Project Structure

```
fotoowl-pipeline/
├── src/
│   ├── state.py               # TypedDict PipelineState for LangGraph
│   ├── models.py              # Pydantic schemas for LLM structured outputs
│   ├── graph.py               # LangGraph StateGraph + conditional edge
│   ├── agents/
│   │   ├── image_analyser.py  # Node 1 — vision model, intent parsing
│   │   ├── storyboard_writer.py # Node 2 — RAG + creative storyboard
│   │   ├── script_generator.py  # Node 3 — Remotion TSX generation
│   │   ├── compiler_fixer.py    # Node 4 — tsc subprocess + retry logic
│   │   └── renderer.py          # Node 5 — Remotion CLI render
│   └── rag/
│       ├── seed.py            # Populate ChromaDB collections
│       └── retrieve.py        # Three retrieval functions (one per use case)
├── data/
│   ├── style_guides/          # cinematic.md, upbeat.md, corporate.md
│   └── remotion_docs/         # One .md per Remotion API function
├── remotion/                  # Node.js Remotion project
│   ├── package.json
│   ├── tsconfig.json    
|   ├── public\images   
│   └── src/
│       ├── index.ts           # registerRoot entry point
│       ├── Root.tsx           # Composition registration
│       └── Video.tsx          # Generated by ScriptGenerator (overwritten per run)
├── tests/
│   └── test_pipeline.py       # Pipeline and retry logic tests
├── sample_output/             # Example output from a completed pipeline run
├── main.py                    # CLI entry point
├── requirements.txt
├── pyproject.toml
└── .env.example
```

---

## Design Decisions 

- LangGraph is used to manage the multi-agent workflow and retry logic.
- TypedDict is used to share state between agents.
- Pydantic validates structured outputs generated by the LLM.
- Two separate RAG collections are maintained for style guides and Remotion documentation.