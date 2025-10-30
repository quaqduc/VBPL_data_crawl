from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Optional


def html_to_text(html: str) -> str:
    """Convert HTML string to readable plain text.

    Tries BeautifulSoup if available for robust parsing; otherwise falls back to
    a lightweight regex-based approach using only the standard library.
    """
    if not html:
        return ""

    # Try BeautifulSoup first (if installed)
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")

        # Make line breaks explicit for common block/line-break elements
        for br in soup.find_all("br"):
            br.replace_with("\n")
        for tag_name in ["p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"]:
            for tag in soup.find_all(tag_name):
                # Insert newline before blocks to avoid accidental word-joins
                tag.insert_before("\n")

        text = soup.get_text(separator=" ", strip=True)
        # Normalize whitespace and compact multiple blank lines
        text = re.sub(r"\r\n|\r", "\n", text)
        text = re.sub(r"\u00A0", " ", text)  # non-breaking space
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\s*\n\s*", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
    except Exception:
        # Fallback: simple tag stripping with some structure awareness

        s = html
        s = re.sub(r"\r\n|\r", "\n", s)
        # Convert <br> to newline
        s = re.sub(r"<br\s*/?>", "\n", s, flags=re.IGNORECASE)
        # Newline after common block closers
        s = re.sub(r"</\s*(p|div|li|tr|h[1-6])\s*>", "\n", s, flags=re.IGNORECASE)
        # Remove all remaining tags
        s = re.sub(r"<[^>]+>", " ", s)
        # Normalize whitespace
        s = re.sub(r"\u00A0", " ", s)
        s = re.sub(r"[\t ]+", " ", s)
        s = re.sub(r"\s*\n\s*", "\n", s)
        s = re.sub(r"\n{3,}", "\n\n", s)
        return s.strip()


def convert_json_file(input_path: Path, output_dir: Optional[Path] = None, field: str = "html") -> Path:
    """Read a JSON file, extract HTML from `field`, convert to text, and write .txt.

    Returns the output file path.
    """
    with input_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    html = data.get(field, "") if isinstance(data, dict) else ""
    text = html_to_text(html)

    if output_dir is None:
        output_dir = input_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    out_path = output_dir / f"{input_path.stem}.txt"
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return out_path


def convert_path(input_path: Path, output_dir: Optional[Path], field: str = "html") -> int:
    """Convert a single JSON file or all JSON files in a directory."""
    count = 0
    if input_path.is_file():
        if input_path.suffix.lower() == ".json":
            out = convert_json_file(input_path, output_dir, field)
            print(f"Wrote: {out}")
            count += 1
    elif input_path.is_dir():
        for json_file in sorted(input_path.glob("*.json")):
            out = convert_json_file(json_file, output_dir, field)
            print(f"Wrote: {out}")
            count += 1
    else:
        # Allow simple globbing via Path.glob on parent
        parent = input_path.parent
        pattern = input_path.name
        if pattern and parent.exists():
            for json_file in sorted(parent.glob(pattern)):
                if json_file.suffix.lower() == ".json":
                    out = convert_json_file(json_file, output_dir, field)
                    print(f"Wrote: {out}")
                    count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert crawled HTML stored in JSON files to plain text (.txt).",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to input JSON file, directory, or simple glob pattern (e.g. ./vbpl_raw_*.json)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory to write .txt files to (default: alongside input)",
    )
    parser.add_argument(
        "--field",
        default="html",
        help="JSON field name that contains the HTML (default: html)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else None

    num = convert_path(input_path, output_dir, field=args.field)
    if num == 0:
        print("No files converted. Ensure the input path/pattern is correct and points to JSON files.")
    else:
        print(f"Converted: {num} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


