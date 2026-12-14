"""Cut a long article into small, searchable pieces."""

from app.config import CHUNK_SIZE


def chunk_article(article: dict, size: int = CHUNK_SIZE) -> list[str]:
    """Group whole lines into chunks, repeating one line as overlap."""
    lines = []
    for line in article["text"].split("\n"):
        while len(line) > size:  # split a very long line at a space
            cut = line.rfind(" ", 0, size)
            cut = cut if cut > 0 else size
            lines.append(line[:cut])
            line = line[cut:].strip()
        if line:
            lines.append(line)

    groups: list[str] = []
    current: list[str] = []
    for line in lines:
        if current and len("\n".join(current + [line])) > size:
            groups.append("\n".join(current))
            overlap = current[-1]
            current = [overlap] if len(overlap) + len(line) < size else []
        current.append(line)
    if current:
        groups.append("\n".join(current))

    # The title and category give every chunk its context.
    header = " > ".join(article["breadcrumbs"] + [article["title"]])
    return [f"{header}\n{group}" for group in groups]
