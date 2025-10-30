from __future__ import annotations

import argparse
import sys
from typing import List, Dict, Any

import requests

SEARCH_URL = "https://phapluat.gov.vn/api/vbpl/search"


def search_page(page_index: int, row_amount: int = 20, timeout: int = 20) -> Dict[str, Any]:
    payload = {
        "dateFrom": "",
        "dateTo": "",
        "isSearchExact": 0,
        "keywords": "",
        "pageIndex": page_index,
        "rowAmount": row_amount,
        "searchOptions": 0,
    }
    resp = requests.post(SEARCH_URL, json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def extract_ids(search_response: Dict[str, Any]) -> List[str]:
    docs = search_response.get("docs") or search_response.get("data") or []
    ids: List[str] = []
    if isinstance(docs, list):
        for item in docs:
            doc_id = item.get("docId") if isinstance(item, dict) else None
            if doc_id is not None:
                ids.append(str(doc_id))
    return ids


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Fetch VBPL doc IDs from first N pages")
    p.add_argument("--pages", type=int, default=1000, help="Number of pages to fetch (default 10)")
    p.add_argument("--row-amount", type=int, default=20, help="Rows per page (default 20)")
    p.add_argument("--out", help="Optional path to write IDs (one per line)")
    args = p.parse_args(argv or sys.argv[1:])

    all_ids: List[str] = []
    for i in range(1, args.pages + 1):
        try:
            data = search_page(i, row_amount=args.row_amount)
            ids = extract_ids(data)
            print(f"page={i} ids={len(ids)}")
            all_ids.extend(ids)
        except Exception as e:
            print(f"page={i} error: {e}")

    # De-duplicate, preserve order
    seen = set()
    unique_ids: List[str] = []
    for did in all_ids:
        if did not in seen:
            seen.add(did)
            unique_ids.append(did)

    print(f"total_unique_ids={len(unique_ids)}")
    for did in unique_ids:
        print(did)

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as f:
                for did in unique_ids:
                    f.write(did + "\n")
            print(f"written: {args.out}")
        except Exception as e:
            print(f"write_error: {e}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
