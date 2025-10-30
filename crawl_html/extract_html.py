# file: crawl_html_raw.py
from playwright.sync_api import sync_playwright
import json, time, argparse, re
from pathlib import Path
from typing import List, Optional

try:
    # Reuse converter to produce text directly
    from .html_to_text import html_to_text  # type: ignore
except Exception:
    # Fallback import when running as a script from this folder
    from html_to_text import html_to_text  # type: ignore

URL = "https://phapluat.gov.vn/vbpl/414309?tab=2"

def crawl_html_raw(url: str):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, timeout=60000)
        # Đợi trang tải xong ở mức DOM và (thử) network idle
        page.wait_for_load_state("domcontentloaded")
        try:
            page.wait_for_load_state("networkidle", timeout=30000)
        except Exception:
            pass

        # Chờ phần nội dung chính: thử lần lượt một số selector rộng hơn để tránh timeout
        selectors = [
            "div.ant-card-body table.Table",
            "table.Table",
            "div.ant-card-body",
        ]
        element = None
        for sel in selectors:
            try:
                page.wait_for_selector(sel, state="attached", timeout=60000)
                element = page.query_selector(sel)
                if element:
                    break
            except Exception:
                continue

        html_content = element.inner_html() if element else ""
        browser.close()
    return {"url": url, "html": html_content, "timestamp": time.time()}


def load_ids_from_json(path: Path) -> List[str]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    # Accept formats: ["1","2"], [1,2], {"ids": [...]}, or {"items": [{"id": ...}]}
    if isinstance(data, list):
        return [str(x) for x in data]
    if isinstance(data, dict):
        if "ids" in data and isinstance(data["ids"], list):
            return [str(x) for x in data["ids"]]
        if "items" in data and isinstance(data["items"], list):
            results: List[str] = []
            for item in data["items"]:
                if isinstance(item, dict):
                    for key in ("id", "docId", "doc_id"):
                        if key in item:
                            results.append(str(item[key]))
                            break
            return results
    raise ValueError("Unsupported JSON format for IDs. Expect list or object with 'ids'.")


def load_ids_from_txt(path: Path) -> List[str]:
    ids: List[str] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s.startswith("#") or s.startswith("//"):
                continue
            ids.append(s)
    return ids


def build_url(template: str, id_value: str) -> str:
    return template.format(id=id_value)


def benchmark_url_load(
    url: str,
    selector_candidates: Optional[List[str]] = None,
    per_page_timeout_ms: int = 60000,
    runs: int = 3,
):
    """Benchmark how long it takes to load URL and find content selector.

    Returns a dict with per-run timings and a recommended timeout in ms.
    """
    if selector_candidates is None:
        selector_candidates = [
            "div.ant-card-body table.Table",
            "table.Table",
            "div.ant-card-body",
        ]

    results: List[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        for i_run in range(1, max(1, runs) + 1):
            print(f"Benchmark run {i_run}/{runs}: navigating...", flush=True)
            t0 = time.perf_counter()
            # Navigation
            nav_start = time.perf_counter()
            page.goto(url, timeout=per_page_timeout_ms)
            nav_s = time.perf_counter() - nav_start
            # DOM content loaded
            dom_start = time.perf_counter()
            page.wait_for_load_state("domcontentloaded")
            dom_s = time.perf_counter() - dom_start
            # Network idle (best-effort)
            netidle_s = None
            try:
                netidle_start = time.perf_counter()
                page.wait_for_load_state("networkidle", timeout=min(per_page_timeout_ms, 30000))
                netidle_s = time.perf_counter() - netidle_start
            except Exception:
                netidle_s = None
            # Selector attach
            sel_found = False
            sel_s = None
            print(f"Benchmark run {i_run}/{runs}: checking selectors...", flush=True)
            per_selector_timeout = max(2000, min(5000, per_page_timeout_ms))
            for sel in selector_candidates:
                try:
                    sel_start = time.perf_counter()
                    page.wait_for_selector(sel, state="attached", timeout=per_selector_timeout)
                    sel_s = time.perf_counter() - sel_start
                    sel_found = True
                    break
                except Exception:
                    continue
            total_s = time.perf_counter() - t0
            results.append({
                "nav_s": nav_s,
                "dom_s": dom_s,
                "netidle_s": netidle_s,
                "sel_found": sel_found,
                "selector_s": sel_s,
                "total_s": total_s,
            })
            # Per-run summary line for immediate feedback
            netidle_str = (f"{netidle_s:.2f}s" if isinstance(netidle_s, (int, float)) and netidle_s is not None else "n/a")
            selector_str = (f"{sel_s:.2f}s" if isinstance(sel_s, (int, float)) and sel_s is not None else "n/a")
            print(
                f"  Run {i_run}: nav={nav_s:.2f}s, dom={dom_s:.2f}s, netidle={netidle_str}, "
                f"selector={selector_str}, total={total_s:.2f}s, found={sel_found}",
                flush=True,
            )
        browser.close()

    # Recommend timeout: 1.5x the max total time, minimum 20s
    max_total_s = max(r.get("total_s", 0.0) for r in results) if results else 0.0
    recommended_ms = int(max(20000, max_total_s * 1000 * 1.5))
    return {"runs": results, "recommended_timeout_ms": recommended_ms}


def crawl_bulk(
    ids: List[str],
    url_template: str,
    output_dir: Path,
    selector_candidates: Optional[List[str]] = None,
    per_page_timeout_ms: int = 60000,
    sleep_ms: int = 300,
    retries: int = 1,
    filename_prefix: str = "vbpl_raw_",
) -> None:
    if selector_candidates is None:
        selector_candidates = [
            "div.ant-card-body table.Table",
            "table.Table",
            "div.ant-card-body",
        ]
    output_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for id_value in ids:
            url = build_url(url_template, id_value)
            attempt = 0
            html_content = ""
            while attempt <= retries:
                attempt += 1
                try:
                    page.goto(url, timeout=per_page_timeout_ms)
                    page.wait_for_load_state("domcontentloaded")
                    try:
                        page.wait_for_load_state("networkidle", timeout=30000)
                    except Exception:
                        pass
                    element = None
                    for sel in selector_candidates:
                        try:
                            page.wait_for_selector(sel, state="attached", timeout=per_page_timeout_ms)
                            element = page.query_selector(sel)
                            if element:
                                break
                        except Exception:
                            continue
                    html_content = element.inner_html() if element else ""
                    break
                except Exception as exc:
                    if attempt > retries:
                        print(f"ERROR: {id_value}: {exc}")
                    continue
            # Convert to text and write
            text = html_to_text(html_content)
            safe_id = re.sub(r"[^0-9A-Za-z_-]+", "_", id_value)
            out_path = output_dir / f"{filename_prefix}{safe_id}.txt"
            with out_path.open("w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print(f"Wrote: {out_path}")
            if sleep_ms > 0:
                # lightweight sleep without importing time.sleep repeatedly
                time.sleep(sleep_ms / 1000.0)

        browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Crawl VBPL HTML by IDs and convert directly to text files.",
    )
    parser.add_argument(
        "--ids-json",
        help="Path to JSON containing IDs (list or object with 'ids').",
    )
    parser.add_argument(
        "--ids-txt",
        help="Path to TXT containing IDs (one ID per line; blanks/comments ignored)",
    )
    parser.add_argument(
        "--url-template",
        default="https://phapluat.gov.vn/vbpl/{id}?tab=2",
        help="URL template; use {id} placeholder (default: VBPL tab=2)",
    )
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Directory to write .txt files (default: current dir)",
    )
    parser.add_argument(
        "--selector",
        action="append",
        default=None,
        help="Selector candidate for content (can repeat). Default tries common VBPL selectors.",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=25000,
        help="Per-page timeout in ms (default:25000 from experiments)",
    )
    parser.add_argument(
        "--sleep-ms",
        type=int,
        default=300,
        help="Sleep between pages in ms (default: 300)",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=1,
        help="Retries per ID on navigation/selector errors (default: 1)",
    )
    parser.add_argument(
        "--prefix",
        default="vbpl_raw_",
        help="Output filename prefix (default: vbpl_raw_)",
    )
    parser.add_argument(
        "--single-id",
        default=None,
        help="Optional single ID to crawl for quick test (bypasses --ids-json)",
    )
    parser.add_argument(
        "--benchmark-url",
        default=None,
        help="Benchmark mode: measure load time for a single URL and suggest timeout",
    )
    parser.add_argument(
        "--benchmark-runs",
        type=int,
        default=3,
        help="Number of runs for benchmark (default: 3)",
    )
    args = parser.parse_args()

    # Benchmark mode
    if args.benchmark_url:
        selector_candidates = args.selector if args.selector else None
        bench = benchmark_url_load(
            url=args.benchmark_url,
            selector_candidates=selector_candidates,
            per_page_timeout_ms=args.timeout_ms,
            runs=args.benchmark_runs,
        )
        print("Benchmark results:")
        for i, r in enumerate(bench["runs"], 1):
            nav_s = r.get("nav_s")
            dom_s = r.get("dom_s")
            netidle_s = r.get("netidle_s")
            selector_s = r.get("selector_s")
            total_s = r.get("total_s")
            sel_found = r.get("sel_found")
            netidle_str = (f"{netidle_s:.2f}s" if isinstance(netidle_s, (int, float)) and netidle_s is not None else "n/a")
            selector_str = (f"{selector_s:.2f}s" if isinstance(selector_s, (int, float)) and selector_s is not None else "n/a")
            print(
                f"  Run {i}: nav={nav_s:.2f}s, dom={dom_s:.2f}s, "
                f"netidle={netidle_str}, selector={selector_str}, "
                f"total={total_s:.2f}s, found={sel_found}"
            )
        print(f"Recommended timeout: {bench['recommended_timeout_ms']} ms")
        return 0

    if args.single_id is None and not args.ids_json and not args.ids_txt:
        # Backward-compatible single run for the demo URL constant
        data = crawl_html_raw(URL)
        with open("vbpl_raw_single.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ Saved raw HTML from {data['url']}")
        # Also emit a txt alongside for convenience
        txt_path = Path("vbpl_raw_single.txt")
        txt_path.write_text(html_to_text(data.get("html", "")), encoding="utf-8")
        print(f"Wrote: {txt_path}")
        return 0

    # Determine IDs
    ids: List[str]
    if args.single_id is not None:
        ids = [str(args.single_id)]
    else:
        if args.ids_txt:
            ids = load_ids_from_txt(Path(args.ids_txt))
        else:
            ids = load_ids_from_json(Path(args.ids_json))

    output_dir = Path(args.output_dir).resolve()
    selector_candidates = args.selector if args.selector else None
    crawl_bulk(
        ids=ids,
        url_template=args.url_template,
        output_dir=output_dir,
        selector_candidates=selector_candidates,
        per_page_timeout_ms=args.timeout_ms,
        sleep_ms=args.sleep_ms,
        retries=args.retries,
        filename_prefix=args.prefix,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
