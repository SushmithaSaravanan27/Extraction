from typing import List


def parse_markdown_table_to_rows(md: str) -> List[List[str]]:
    """
    Lightweight Markdown table parser for simple pipe-separated tables.
    Returns [] if the text doesn't resemble a Markdown table.
    """
    if not md or "|" not in md:
        return []
    lines = [ln.strip() for ln in md.strip().splitlines() if ln.strip()]
    if not lines:
        return []

    rows: List[List[str]] = []
    for ln in lines:
        # Skip separator lines like: |---|---| or ---|:---:|---
        if set(ln.replace("|", "").strip()) <= set("-: "):
            continue
        parts = [c.strip() for c in ln.split("|")]
        if parts and parts[0] == "":
            parts = parts[1:]
        if parts and parts[-1] == "":
            parts = parts[:-1]
        if len(parts) >= 2:
            rows.append(parts)

    # Require at least header + one row
    return rows if len(rows) >= 2 else []