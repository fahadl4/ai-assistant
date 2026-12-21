def load_markdown(markdown_content: str) -> str:
    if not isinstance(markdown_content, str):
        raise TypeError("Markdown content must be a string.")

    markdown_content = markdown_content.strip()

    if not markdown_content:
        raise ValueError("Markdown content cannot be empty.")

    return markdown_content

