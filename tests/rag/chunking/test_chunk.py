
import pytest
from pydantic import ValidationError

from app.rag.chunking.markdown_chunker import (
    chunk_markdown,
    group_paragraphs,
    split_paragraphs,
)
from app.schemas.chunk import Chunk


# Chunk schema tests

def test_chunk_creation():
    chunk = Chunk(
        content="# Employee Handbook",
        chunk_index=0,
        word_count=3,
    )

    assert chunk.content == "# Employee Handbook"
    assert chunk.chunk_index == 0
    assert chunk.word_count == 3


def test_chunk_requires_content():
    with pytest.raises(ValidationError):
        Chunk(
            chunk_index=0,
            word_count=5,
        )


def test_chunk_requires_chunk_index():
    with pytest.raises(ValidationError):
        Chunk(
            content="# Employee Handbook",
            word_count=5,
        )


def test_chunk_requires_word_count():
    with pytest.raises(ValidationError):
        Chunk(
            content="# Employee Handbook",
            chunk_index=0,
        )


# Paragraph splitting tests

def test_split_paragraphs():
    markdown = "Paragraph 1.\n\nParagraph 2.\n\nParagraph 3."

    paragraphs = split_paragraphs(markdown)

    assert len(paragraphs) == 3
    assert paragraphs[0] == "Paragraph 1."
    assert paragraphs[1] == "Paragraph 2."
    assert paragraphs[2] == "Paragraph 3."


# Paragraph grouping tests

def test_group_paragraphs_fit_in_one_chunk():
    paragraphs = [
        "Python is great",
        "FastAPI is useful",
        "PostgreSQL is powerful",
    ]

    result = group_paragraphs(paragraphs, max_words=10)

    assert len(result) == 1
    assert result[0] == (
        "Python is great\n\n"
        "FastAPI is useful\n\n"
        "PostgreSQL is powerful"
    )


def test_group_paragraphs_limit():
    paragraphs = [
        "Python is great fastAPI is useful",
        "PostgreSQL is powerful and awesome",
    ]

    result = group_paragraphs(paragraphs, max_words=10)

    assert len(result) == 2
    assert result[0] == paragraphs[0]
    assert result[1] == paragraphs[1]


def test_group_paragraphs_oversized_paragraph():
    paragraphs = [
        "Python is great fastAPI is useful PostgreSQL is powerful and awesome"
    ]

    result = group_paragraphs(paragraphs, max_words=10)

    assert len(result) == 1
    assert result[0] == paragraphs[0]


def test_group_empty_paragraphs():
    paragraphs = []

    result = group_paragraphs(paragraphs, max_words=10)

    assert len(result) == 0


def test_group_paragraphs_preserves_chunk_before_oversized_paragraph():
    paragraphs = [
        "Python is great fastAPI is useful",
        "This paragraph is way too long and exceeds the maximum word count limit set for chunks.",
    ]

    result = group_paragraphs(paragraphs, max_words=10)

    assert len(result) == 2
    assert result[0] == paragraphs[0]
    assert result[1] == paragraphs[1]


# Markdown chunking tests

def test_chunk_markdown_returns_chunk_objects():
    markdown = "Python is great\n\nFastAPI is useful"

    result = chunk_markdown(markdown, max_words=10)

    assert len(result) == 1
    assert isinstance(result[0], Chunk)


def test_chunk_markdown_word_count():
    markdown = "Python is great\n\nFastAPI is useful"

    result = chunk_markdown(markdown, max_words=10)

    assert result[0].word_count == 6


def test_chunk_markdown_indexes():
    markdown = (
        "Python is great and useful\n\n"
        "FastAPI is a modern web framework\n\n"
        "PostgreSQL is a powerful database"
    )

    result = chunk_markdown(markdown, max_words=5)

    assert len(result) == 3
    assert result[0].chunk_index == 0
    assert result[1].chunk_index == 1
    assert result[2].chunk_index == 2


def test_chunk_markdown_empty_content():
    result = chunk_markdown("", max_words=10)

    assert result == []
