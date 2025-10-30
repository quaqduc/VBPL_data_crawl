from __future__ import annotations

import time
from pathlib import Path
from typing import List, Union


def wait_for_download_complete(directory: Union[str, Path], timeout: int = 180, poll_interval: float = 0.5) -> List[str]:
	dirpath = Path(directory)
	dirpath.mkdir(parents=True, exist_ok=True)
	start_ts = time.time()
	initial_names = {p.name for p in dirpath.glob('*')}

	def has_in_progress() -> bool:
		for p in dirpath.glob('*'):
			name = p.name.lower()
			if name.endswith('.crdownload') or name.endswith('.part') or name.endswith('.tmp'):
				return True
		return False

	while time.time() - start_ts < timeout:
		current_files = list(dirpath.glob('*'))
		new_files = [p for p in current_files if p.name not in initial_names]
		if new_files and not has_in_progress():
			done_files = [p for p in new_files if p.is_file() and not p.name.lower().endswith(('.crdownload', '.part', '.tmp'))]
			if done_files:
				return [str(p.resolve()) for p in done_files]
		time.sleep(poll_interval)
	return []
