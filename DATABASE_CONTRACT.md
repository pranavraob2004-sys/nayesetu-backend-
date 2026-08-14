# NyayaSetu Database Contract

This is the canonical crawl-first schema for the backend.

## Design Goals

- Store only canonical legal text in the database.
- Keep website prose, summaries, and AI explanations separate from source text.
- Preserve hierarchy so the app can answer:
  - direct section/article lookup
  - chapter/part listing
  - compare and multi-section questions
  - scenario-based retrieval
- Make embeddings and FAISS rebuildable from the database alone.

## Core Tables

- `documents`
  - One row per statute or code.
  - Stores title, short name, slug, law category, year, source URL, and crawl state.
- `crawl_runs`
  - One row per crawl execution.
  - Tracks status, source URL, counts, and run notes.
- `source_pages`
  - One row per fetched page.
  - Keeps the raw HTML, parsed JSON, checksum, and parse status.
- `structural_units`
  - Hierarchy rows such as part, chapter, title, division, or section group.
  - Stores parent-child links plus section range boundaries.
- `provisions`
  - The main legal text rows.
  - One row per article or section.
  - Stores the bare text that should be embedded and retrieved.
- `provision_clauses`
  - Fine-grained clause breakdown for section/article subparts, provisos, exceptions, illustrations, and notes.
- `sub_provisions`
  - Additional sub-clause rows used by the crawler and compatibility views.
- `cross_references`
  - Optional internal or external references between provisions.
- `embeddings`
  - Embedding vectors tied to a provision or clause.
- `users`
  - Authentication table for the app.
- `chat_history`
  - Saved user chat sessions and answers.
- `amendments`, `amendment_changes`
  - Reserved for historical amendment tracking.

## Canonical Hierarchy

The backend should treat data like this:

- `documents`
  - `structural_units`
    - `provisions`
      - `provision_clauses`
      - `sub_provisions`

That means:

- The crawler writes structure first.
- The indexer reads from `provisions` for the main FAISS corpus.
- The answer layer uses `provisions` plus clause rows only when needed.

## What Gets Embedded

Embed the cleaned statutory text from `provisions.provision_text`.

Recommended embedding input format:

- `document title`
- `provision number`
- `provision title`
- `unit title`
- `unit summary`
- `provision text`

Do not embed:

- website explanations
- FAQ text
- navigation copy
- prompt instructions
- generated AI explanations

## Crawl Flow

1. Crawl a source document.
2. Store raw HTML and parsed JSON.
3. Upsert the `documents` row.
4. Replace that document's structural graph.
5. Insert `source_pages`.
6. Insert `structural_units`.
7. Insert `provisions`.
8. Insert `provision_clauses` and `sub_provisions`.
9. Build embeddings from the stored provisions.
10. Rebuild FAISS.

## Current Supported Sources

- BNS
- BNSS

The schema is designed so we can add the next statutes without changing table shapes again.

## Notes

- `schema_clean.sql` is the clean database bootstrap.
- `v_legal_rag` is the generic view for statute text.
- `v_constitution_rag` remains for legacy compatibility.

