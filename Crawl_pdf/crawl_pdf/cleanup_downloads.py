from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path
from typing import List, Dict


def list_files_in_subfolder(folder: Path) -> List[Path]:
    if not folder.is_dir():
        return []
    return [p for p in folder.iterdir() if p.is_file()]


def has_pdf(files: List[Path]) -> bool:
    for f in files:
        if f.suffix.lower() == ".pdf":
            return True
    return False


def cleanup_download_subfolders(
    base_dir: Path,
    dry_run: bool = False,
    copy_remaining_to: Path | None = None,
) -> Dict[str, Dict[str, List[str]]]:
    base_dir.mkdir(parents=True, exist_ok=True)
    report: Dict[str, Dict[str, List[str]]] = {}
    total_kept_files = 0
    total_deleted_files = 0
    total_kept_folders = 0
    total_deleted_folders = 0
    processed_any = False
    total_copied_files = 0

    if copy_remaining_to is not None and not dry_run:
        copy_remaining_to.mkdir(parents=True, exist_ok=True)

    for sub in sorted([p for p in base_dir.iterdir() if p.is_dir()]):
        processed_any = True
        files = list_files_in_subfolder(sub)
        file_names = [f.name for f in files]
        keep = has_pdf(files)
        if keep:
            report[str(sub)] = {"kept": file_names}
            print(f"KEEP: {sub}")
            for name in file_names:
                print(f"  - {name}")
            total_kept_folders += 1
            total_kept_files += len(file_names)
            if copy_remaining_to is not None:
                for f in files:
                    # Compute destination path and avoid overwriting by adding (n) suffix if needed
                    dest_dir = copy_remaining_to
                    dest = dest_dir / f.name
                    if dest.exists():
                        stem = f.stem
                        suffix = f.suffix
                        idx = 1
                        while True:
                            candidate = dest_dir / f"{stem} ({idx}){suffix}"
                            if not candidate.exists():
                                dest = candidate
                                break
                            idx += 1
                    if dry_run:
                        print(f"  COPY (dry-run): {f} -> {dest}")
                    else:
                        shutil.copy2(f, dest)
                        print(f"  COPIED: {f} -> {dest}")
                    total_copied_files += 1
        else:
            report[str(sub)] = {"deleted": file_names}
            print(f"DELETE: {sub}")
            for name in file_names:
                print(f"  - {name}")
            if not dry_run:
                shutil.rmtree(sub, ignore_errors=True)
            total_deleted_folders += 1
            total_deleted_files += len(file_names)
    if not processed_any:
        print("No subfolders found.")
    else:
        print("Summary:")
        print(f"  Folders kept: {total_kept_folders}")
        print(f"  Folders deleted: {total_deleted_folders}{' (dry-run)' if dry_run else ''}")
        print(f"  Files remaining: {total_kept_files}")
        print(f"  Files deleted: {total_deleted_files}{' (dry-run)' if dry_run else ''}")
        if copy_remaining_to is not None:
            print(f"  Files copied: {total_copied_files}{' (dry-run)' if dry_run else ''}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List files in subfolders of downloads; delete subfolders without any .pdf"
    )
    parser.add_argument(
        "--base-dir",
        default="D:\ProtonX\Link Crawl\Crawl_pdf\downloads",
        help="Base downloads directory (default: downloads)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only list actions; do not delete",
    )
    parser.add_argument(
        "--copy-remaining-to",
        default=None,
        help="Directory to copy all remaining files into (avoids overwrites with suffixes)",
    )
    args = parser.parse_args()

    base_path = Path(args.base_dir).resolve()
    copy_to_path = Path(args.copy_remaining_to).resolve() if args.copy_remaining_to else None
    print(f"Base: {base_path}")
    if copy_to_path is not None:
        print(f"Copy destination: {copy_to_path}")
    cleanup_download_subfolders(base_path, dry_run=args.dry_run, copy_remaining_to=copy_to_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
