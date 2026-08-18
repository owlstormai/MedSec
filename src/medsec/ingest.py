"""Corpus ingestion: markdown policies with YAML frontmatter -> chunked Documents.

Chunk ids are stable ("doc-id::n") so citations, the golden set, and the audit
trail all reference the same identifiers across runs.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def parse_policy_file(path: Path) -> tuple[dict, str]:
    raw = path.read_text()
    m = FRONTMATTER_RE.match(raw)
    if not m:
        raise ValueError(f"{path.name}: missing YAML frontmatter")
    meta = yaml.safe_load(m.group(1))
    for key in ("doc_id", "title"):
        if key not in meta:
            raise ValueError(f"{path.name}: frontmatter missing '{key}'")
    return meta, raw[m.end() :]


def load_corpus(corpus_dir: Path) -> list[Document]:
    """Load and chunk every policy document under corpus_dir."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=120,
        separators=["\n## ", "\n\n", "\n", ". "],
    )
    chunks: list[Document] = []
    for path in sorted(corpus_dir.glob("*.md")):
        meta, body = parse_policy_file(path)
        for i, piece in enumerate(splitter.split_text(body)):
            chunks.append(
                Document(
                    page_content=piece.strip(),
                    metadata={
                        "chunk_id": f"{meta['doc_id']}::{i}",
                        "doc_id": meta["doc_id"],
                        "doc_title": meta["title"],
                        "doc_type": meta.get("doc_type", "policy"),
                        "control_family": meta.get("control_family", ""),
                        "effective_date": str(meta.get("effective_date", "")),
                    },
                )
            )
    if not chunks:
        raise ValueError(f"no corpus documents found in {corpus_dir}")
    return chunks
