import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, List, Iterable, Dict

from .extractor import element_to_dict
from .printer import element_page, element_text, element_category
from .parsers import parse_markdown_table_to_rows


def save_elements_json(elements: List[Any], out_dir: Path) -> Path:
    """
    Save the raw structured elements as JSON.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    data = [element_to_dict(el) for el in elements]
    out_path = out_dir / "elements.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def save_elements_csv(elements: List[Any], out_dir: Path) -> Path:
    """
    Save a flat CSV with one row per element: index, type, page, text.
    Useful for filtering/quick inspection in Excel/Sheets.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "elements.csv"

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["index", "type", "page", "text"])
        for i, el in enumerate(elements, start=1):
            cat = element_category(el)
            page = element_page(el)
            txt = element_text(el)
            writer.writerow([i, cat, page, txt])

    return out_path


def _group_by_page(elements: Iterable[Any]) -> Dict[int, List[Any]]:
    """
    Group elements by page number. Unpaged elements go to page 0.
    """
    pages: Dict[int, List[Any]] = defaultdict(list)
    for el in elements:
        pg = element_page(el) or 0
        pages[int(pg)].append(el)
    # Keep original order within each page
    for pg in pages:
        pages[pg] = list(pages[pg])
    return dict(sorted(pages.items(), key=lambda kv: kv[0]))


def save_all_text(elements: List[Any], out_dir: Path) -> Path:
    """
    Concatenate all element texts (ordered by page then by appearance) into a single .txt.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "all_text.txt"

    parts: List[str] = []
    pages = _group_by_page(elements)
    for pg, els in pages.items():
        if pg != 0:
            parts.append(f"\n\n===== Page {pg} =====\n")
        for el in els:
            txt = element_text(el)
            if txt:
                parts.append(txt)

    out_path.write_text("\n".join(parts).strip() + "\n", encoding="utf-8")
    return out_path


def save_per_page_text(elements: List[Any], out_dir: Path) -> Path:
    """
    Create a per_page directory containing a text file for each page with merged text for that page.
    """
    per_page_dir = out_dir / "per_page"
    per_page_dir.mkdir(parents=True, exist_ok=True)

    pages = _group_by_page(elements)
    for pg, els in pages.items():
        # Page 0 means unknown page—still save it
        fname = f"page_{pg:03d}.txt"
        texts = [element_text(el) for el in els if element_text(el)]
        (per_page_dir / fname).write_text("\n".join(texts).strip() + "\n", encoding="utf-8")

    return per_page_dir


def save_tables(elements: List[Any], out_dir: Path) -> int:
    """
    Save tables as Markdown and best‑effort CSV.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for idx, el in enumerate(elements, start=1):
        cat = element_category(el)  # <-- use dict-aware accessor
        if str(cat).lower() != "table":
            continue

        page = element_page(el) or "NA"
        text = element_text(el)
        if not text:
            continue

        # Save raw table text
        md_path = out_dir / f"table_{idx:03d}_page_{page}.md"
        md_path.write_text(text, encoding="utf-8")

        # Best-effort Markdown → CSV
        rows = parse_markdown_table_to_rows(text)
        if rows:
            csv_path = out_dir / f"table_{idx:03d}_page_{page}.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                for r in rows:
                    writer.writerow(r)

        count += 1
    return count