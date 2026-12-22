#!/usr/bin/env python3
"""Extract translatable UI strings from MsdialWorkbench into glossary/*.zh-CN.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from l10n_common import TARGETS, scan_module


def extract_target(source_root: Path, glossary_dir: Path, target: str, merge_existing: bool = True) -> dict:
    spans = scan_module(source_root, target)
    unique_texts: Dict[str, List[str]] = {}
    for sp in spans:
        key = sp.text
        unique_texts.setdefault(key, [])
        loc = f"{sp.file_rel} [{sp.context}]"
        if loc not in unique_texts[key] and len(unique_texts[key]) < 3:
            unique_texts[key].append(loc)

    out_path = glossary_dir / TARGETS[target]["dict_file"]
    existing_translations: Dict[str, str] = {}
    if merge_existing and out_path.exists():
        data = json.loads(out_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "entries" in data:
            existing_translations = data["entries"]
        elif isinstance(data, dict):
            existing_translations = data

    entries: Dict[str, str] = {}
    for text in sorted(unique_texts.keys()):
        entries[text] = existing_translations.get(text, "")

    out_data = {
        "target": target,
        "count": len(entries),
        "translated": sum(1 for v in entries.values() if v != ""),
        "entries": entries,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "target": target,
        "total_spans": len(spans),
        "unique_strings": len(entries),
        "translated": out_data["translated"],
        "out_path": str(out_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract UI strings from MsdialWorkbench.")
    parser.add_argument("--source", required=True, help="Path to cloned MsdialWorkbench repository.")
    parser.add_argument(
        "--target",
        default="all",
        choices=["all", *TARGETS.keys()],
        help="Target module to extract.",
    )
    parser.add_argument(
        "--glossary-dir",
        default=str(Path(__file__).resolve().parent.parent / "glossary"),
        help="Directory to write glossary JSON files.",
    )
    parser.add_argument("--no-merge", action="store_true", help="Overwrite existing translations.")
    args = parser.parse_args()

    source_root = Path(args.source).resolve()
    glossary_dir = Path(args.glossary_dir).resolve()
    targets = list(TARGETS.keys()) if args.target == "all" else [args.target]

    for t in targets:
        stats = extract_target(source_root, glossary_dir, t, merge_existing=not args.no_merge)
        print(
            f"[{stats['target']}] spans={stats['total_spans']} unique={stats['unique_strings']} "
            f"translated={stats['translated']} -> {stats['out_path']}"
        )


if __name__ == "__main__":
    main()
