import argparse
from pathlib import Path

from .extractor import UnstructuredExtractor
from .printer import print_elements
from .save import (
    save_elements_json,
    save_elements_csv,
    save_all_text,
    save_per_page_text,
    save_tables,
)


def main():
    parser = argparse.ArgumentParser(
        description="Extract all elements (incl. tables) from a PDF using Unstructured.io and save as JSON, CSV, and text."
    )
    parser.add_argument("pdf_path", help="Path to the PDF file")
    parser.add_argument("--out-dir", default=None, help="Output directory (default: output/<pdf-stem>)")
    parser.add_argument("--strategy", choices=["hi_res", "fast", "auto"], default=None,
                        help="Extraction strategy: hi_res | fast | auto")
    parser.add_argument("--print-limit", type=int, default=0,
                        help="Limit number of printed elements (0 = print all)")
    args = parser.parse_args()

    pdf_path = Path(args.pdf_path).resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(f"File not found: {pdf_path}")

    out_dir = Path(args.out_dir) if args.out_dir else Path("output") / pdf_path.stem

    extractor = UnstructuredExtractor(strategy=args.strategy)
    elements = extractor.extract(pdf_path)

    # Console preview
    print_elements(elements, print_limit=args.print_limit)

    # Save all data in multiple formats
    out_json = save_elements_json(elements, out_dir)
    out_csv = save_elements_csv(elements, out_dir)
    out_txt = save_all_text(elements, out_dir)
    per_page_dir = save_per_page_text(elements, out_dir)

    # Save tables (Markdown + best-effort CSV)
    tables_dir = out_dir / "tables"
    n_tables = save_tables(elements, tables_dir)

    print("\n=== Saved Outputs ===")
    print(f"- JSON          : {out_json}")
    print(f"- CSV           : {out_csv}")
    print(f"- All text      : {out_txt}")
    print(f"- Per-page text : {per_page_dir}")
    print(f"- Tables        : {tables_dir.resolve()} ({n_tables} table(s))")


if __name__ == "__main__":
    main()
