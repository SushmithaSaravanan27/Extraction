from pathlib import Path
from typing import Any, List, Optional, Union

from unstructured_client import UnstructuredClient
from unstructured_client.models import operations, shared

from .config import get_api_key


# -------- dict-aware helpers --------

def _as_dict(el: Any) -> Optional[dict]:
    """Return a dict view of the element when possible."""
    if isinstance(el, dict):
        return el
    return getattr(el, "__dict__", None)


def _element_page(el: Any) -> Optional[int]:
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


def _element_category(el: Any) -> str:
    d = _as_dict(el)
    if d:
        return d.get("type") or d.get("category") or "Unknown"
    return getattr(el, "type", None) or getattr(el, "category", None) or "Unknown"


def _element_text(el: Any) -> str:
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


def element_to_dict(el: Any) -> dict:
    """
    Convert SDK element or dict element to a JSON-serializable dict with useful fallbacks.
    """
    if isinstance(el, dict):
        base = dict(el)  # shallow copy
    else:
        base = {}
        for key in ["id", "type", "category", "text", "metadata", "page_number", "coordinates"]:
            if hasattr(el, key):
                base[key] = getattr(el, key)

    # normalize crucial fields
    base.setdefault("category", _element_category(el))
    base.setdefault("page_number", _element_page(el))
    base.setdefault("text", _element_text(el))

    # ensure JSON-serializable
    import json
    def _jsonable(v):
        try:
            json.dumps(v)
            return v
        except TypeError:
            if hasattr(v, "__dict__"):
                return v.__dict__
            return str(v)

    return {k: _jsonable(v) for k, v in base.items()}


def _coerce_strategy(value: Optional[Union[str, shared.Strategy]]) -> shared.Strategy:
    """
    Accepts None, a string ('hi_res'|'fast'|'auto'), or shared.Strategy.
    Returns a shared.Strategy with a safe default of HI_RES.
    """
    if isinstance(value, shared.Strategy):
        return value
    if isinstance(value, str):
        v = value.strip().lower()
        if v in {"hi_res", "hires", "hi-res"}:
            return shared.Strategy.HI_RES
        if v == "fast":
            return shared.Strategy.FAST
        if v == "auto":
            return shared.Strategy.AUTO
    return shared.Strategy.HI_RES


class UnstructuredExtractor:
    """
    Wraps Unstructured.io API to partition PDFs into structured elements.
    API key is obtained via src.config.get_api_key() which loads from .env/environment.
    """

    def __init__(self, strategy: Optional[Union[str, shared.Strategy]] = None):
        api_key = get_api_key()
        self._client = UnstructuredClient(api_key_auth=api_key)
        self._strategy = _coerce_strategy(strategy)
        self._coordinates = True
        self._split_pdf_page = True

    def extract(self, pdf_path: Path) -> List[Any]:
        if not pdf_path.exists():
            raise FileNotFoundError(f"File not found: {pdf_path}")

        with pdf_path.open("rb") as f:
            file_bytes = f.read()

        params = shared.PartitionParameters(
            files=shared.Files(content=file_bytes, file_name=pdf_path.name),
            split_pdf_page=self._split_pdf_page,  # client-side paging
            strategy=self._strategy,              # shared.Strategy enum (fast | hi_res | auto)
            coordinates=self._coordinates,
            # Optional hints you can enable if needed:
            # languages=["en"],                    # OCR/language hint
            # extract_image_block_types=["table"], # advanced use
            # pdf_infer_table_structure=True,      # if supported in your SDK version
        )

        # IMPORTANT: pass keyword 'partition_parameters'
        request = operations.PartitionRequest(partition_parameters=params)

        result = self._client.general.partition(request=request)

        # SDK compatibility: different versions expose elements differently
        elements = getattr(result, "elements", None) or getattr(result, "parsed_data", None) or []
        if elements is None:
            elements = []
        if not elements and hasattr(result, "content"):
            elements = getattr(result, "content")
        if not elements and hasattr(result, "data"):
            elements = getattr(result, "data")

        return list(elements)