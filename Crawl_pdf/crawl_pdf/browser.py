from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions

try:
	from webdriver_manager.chrome import ChromeDriverManager  # type: ignore
	from selenium.webdriver.chrome.service import Service as ChromeService  # type: ignore
	_WDM_AVAILABLE = True
except Exception:
	_WDM_AVAILABLE = False


def filter_path_remove_chromedriver_from_env() -> list[str]:
	sep = os.pathsep
	parts = [p for p in os.environ.get("PATH", "").split(sep) if p]
	keep: list[str] = []
	removed: list[str] = []
	exe_name = "chromedriver.exe" if os.name == "nt" else "chromedriver"
	for p in parts:
		try:
			if os.path.isfile(os.path.join(p, exe_name)):
				removed.append(os.path.join(p, exe_name))
				continue
		except Exception:
			pass
		keep.append(p)
	os.environ["PATH"] = sep.join(keep)
	return removed


def start_chrome(
	headless: bool = False,
	force_wdm: bool = False,
	download_dir: Optional[str] = None,
	window_width: int = 1280,
	window_height: int = 900,
) -> webdriver.Chrome:
	options = ChromeOptions()
	if headless:
		options.add_argument("--headless=new")
		# Spoof non-headless UA to avoid servers treating headless differently
		options.add_argument(
			"--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
			"AppleWebKit/537.36 (KHTML, like Gecko) "
			"Chrome/141.0.0.0 Safari/537.36"
		)
	options.add_argument("--disable-gpu")
	options.add_argument("--no-sandbox")
	options.add_argument("--disable-dev-shm-usage")
	options.add_argument("--start-maximized")

	resolved_download_dir: Optional[str] = None
	if download_dir:
		resolved_download_dir = str(Path(download_dir).resolve())
		prefs = {
			"download.default_directory": resolved_download_dir,
			"download.prompt_for_download": False,
			"download.directory_upgrade": True,
			"safebrowsing.enabled": True,
			"safebrowsing.disable_download_protection": True,
			"plugins.always_open_pdf_externally": True,
		}
		options.add_experimental_option("prefs", prefs)

	if force_wdm and _WDM_AVAILABLE:
		service = ChromeService(ChromeDriverManager().install())
		driver = webdriver.Chrome(service=service, options=options)
	else:
		driver = webdriver.Chrome(options=options)

	driver.set_window_size(window_width, window_height)

	if resolved_download_dir:
		try:
			driver.execute_cdp_cmd(
				"Page.setDownloadBehavior",
				{"behavior": "allow", "downloadPath": resolved_download_dir},
			)
		except Exception:
			pass
	return driver
