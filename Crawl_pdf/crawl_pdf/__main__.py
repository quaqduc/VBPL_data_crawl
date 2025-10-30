from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .browser import start_chrome, filter_path_remove_chromedriver_from_env
from .actions import wait_until_click_target_ready, measure_viewport_and_click, click_actionable_at_ratio
from .download import wait_for_download_complete
from .config import BASE_URL_TEMPLATE


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Open VBPL doc, click, and download")
    p.add_argument(
        "--doc-id",
        action="append",
        help="Document id (repeatable). Example: --doc-id 74268 --doc-id 416020",
    )
    p.add_argument("--ids-file", help="Path to file with doc IDs (one per line)")
    p.add_argument("--offset-y", type=int, default=0, help="Y offset from viewport center")
    p.add_argument("--out-dir", default="downloads", help="Base directory for downloads")
    p.add_argument("--headless", dest="headless", action="store_true", default=True, help="Run Chrome headless")
    p.add_argument("--no-headless", dest="headless", action="store_false", help="Run Chrome with UI")
    p.add_argument("--visual", action="store_true", help="Show visual cursor overlay")
    p.add_argument("--screenshot", action="store_true", help="Save a screenshot after click")
    p.add_argument("--use-wdm", action="store_true", help="Force webdriver-manager instead of Selenium Manager")
    p.add_argument("--minimal-log", action="store_true", help="Only print window size and click position")
    p.add_argument("--base-url", default=BASE_URL_TEMPLATE, help="Base URL template with {doc_id}")
    return p.parse_args(argv)


def _load_ids(args: argparse.Namespace) -> list[str]:
    ids: list[str] = []
    if args.doc_id:
        ids.extend([str(x).strip() for x in args.doc_id if str(x).strip()])
    if args.ids_file:
        try:
            with open(args.ids_file, "r", encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    ids.append(s)
        except Exception as e:
            print(f"ids_file error: {e}")
    # de-duplicate, preserve order
    seen: set[str] = set()
    uniq: list[str] = []
    for did in ids:
        if did not in seen:
            seen.add(did)
            uniq.append(did)
    return uniq


def main(argv: list[str] | None = None) -> int:
	args = parse_args(argv or sys.argv[1:])

	filter_path_remove_chromedriver_from_env()

	base_out = Path(args.out_dir)
	exit_code = 0

	all_doc_ids = _load_ids(args)
	if not all_doc_ids:
		print("No doc IDs provided. Use --doc-id or --ids-file.")
		return 1

	for doc_id in all_doc_ids:
		download_dir = base_out / doc_id
		download_dir.mkdir(parents=True, exist_ok=True)

		driver = start_chrome(headless=args.headless, force_wdm=args.use_wdm, download_dir=str(download_dir))
		try:
			url = args.base_url.format(doc_id=doc_id)
			if not args.minimal_log:
				print("Open:", url)
			driver.get(url)
			# Wait for main doc readiness
			for _ in range(40):
				try:
					if driver.execute_script("return document.readyState") == "complete":
						break
				except Exception:
					pass
				time.sleep(0.25)

			# Log kích thước cửa sổ (minimal-log: luôn log; bình thường: chỉ khi headless)
			try:
				sizes = driver.execute_script(
					"""
					return {
					  inner: { w: window.innerWidth, h: window.innerHeight },
					  outer: { w: window.outerWidth, h: window.outerHeight }
					};
					"""
				)
				if args.minimal_log:
					print(f"Window: inner={sizes['inner']['w']}x{sizes['inner']['h']}, outer={sizes['outer']['w']}x{sizes['outer']['h']}")
				elif args.headless:
					print("Headless sizes:", sizes)
			except Exception as e:
				if not args.minimal_log and args.headless:
					print("Headless size log error:", e)

			# Short settle for dynamic content, then wait for target to be stable
			time.sleep(1.0)
			# Y ratio: headless=0.46 , non-headless=0.61
			y_ratio_target = 0.46 if args.headless else 0.61
			try:
				probe = wait_until_click_target_ready(
					driver,
					x_ratio=0.5,
					y_ratio=y_ratio_target,
					y_offset=args.offset_y,
					timeout_sec=30.0,
					stable_cycles=3,
					interval_sec=0.3,
				)
				if not args.minimal_log:
					print("Target ready:", probe)
			except Exception as e:
				if not args.minimal_log:
					print("Wait target error:", e)

			# Click theo tỉ lệ viewport (ưu tiên click vào phần tử có thể hành động)
			res = click_actionable_at_ratio(
				driver,
				x_ratio=0.5,
				y_ratio=y_ratio_target,
				y_offset=args.offset_y,
				visual=args.visual,
			)
			if args.minimal_log:
				print(f"Click: x={res.get('x')}, y={res.get('y')}")
			else:
				print("Click (actionable ratio):", res)

			# Lưu ảnh sau click nếu cần
			if args.screenshot and not args.minimal_log:
				try:
					shot_path = (download_dir / f"click_{doc_id}.png").resolve()
					driver.save_screenshot(str(shot_path))
					print("Saved screenshot:", str(shot_path))
				except Exception as e:
					print("Screenshot error:", e)

			files = wait_for_download_complete(download_dir, timeout=20)
			if not args.minimal_log:
				print(f"Downloaded for {doc_id}:", files)
		finally:
			try:
				driver.quit()
			except Exception:
				pass

	return exit_code


if __name__ == "__main__":
	sys.exit(main())
