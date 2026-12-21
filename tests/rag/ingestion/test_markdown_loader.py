
import pytest

from app.rag.ingestion.markdown_loader import load_markdown


def test_load_markdown():
    markdown_content = "   # Employee Handbook   "

    result = load_markdown(markdown_content)

    assert result == "# Employee Handbook"


def test_load_markdown_empty_content():
    with pytest.raises(
        ValueError,
        match="Markdown content cannot be empty"
    ):
        load_markdown("")


def test_load_markdown_whitespace_only():
    with pytest.raises(
        ValueError,
        match="Markdown content cannot be empty"
    ):
        load_markdown("     \n   ")


def test_load_markdown_invalid_type():
    with pytest.raises(
        TypeError,
        match="Markdown content must be a string"
    ):
        load_markdown(123)
