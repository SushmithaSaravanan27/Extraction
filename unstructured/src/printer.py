from typing import Any


def _as_dict(el: Any) -> dict | None:
    if isinstance(el, dict):
        return el
    return getattr(el, "__dict__", None)


def _sanitize_text(s: str) -> str:
    if not s:
        return ""
    return " ".join(s.split())


def element_category(el: Any) -> str:
    d = _as_dict(el)
    if d:
        return d.get("type") or d.get("category") or "Unknown"
    return getattr(el, "type", None) or getattr(el, "category", None) or "Unknown"


def element_text(el: Any) -> str:
    d = _as_dict(el)
    if d:
        txt = d.get("text")
        if txt:
            return txt
        md = d.get("metadata") or {}
        if isinstance(md, dict):
            return md.get("text", "") or md.get("text_as_html", "")
    txt = getattr(el, "text", None)
    if txt:
        return txt
    md = getattr(el, "metadata", None)
    if isinstance(md, dict):
        return md.get("text", "") or md.get("text_as_html", "")
    try:
        return getattr(md, "text", "") or getattr(md, "text_as_html", "")
    except Exception:
        return ""


def element_page(el: Any):
    d = _as_dict(el)
    if d:
        if d.get("page_number") is not None:
            return int(d["page_number"])
        md = d.get("metadata") or {}
        if isinstance(md, dict) and md.get("page_number") is not None:
            return int(md["page_number"])
    return getattr(el, "page_number", None) or getattr(
        getattr(el, "metadata", None) or {}, "page_number", None
    )


def print_elements(elements: list[Any], print_limit: int = 0) -> None:
    print("\n=== Extracted Elements ===\n")
    count = 0
    for i, el in enumerate(elements, start=1):
        cat = element_category(el)
        page = element_page(el)
        txt = _sanitize_text(element_text(el))
        preview = (txt[:300] + "…") if len(txt) > 300 else txt
        print(f"[{i:04d}] type={cat} page={page} text='{preview}'")
        count += 1
        if print_limit and count >= print_limit:
            break