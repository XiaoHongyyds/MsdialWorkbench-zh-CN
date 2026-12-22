#!/usr/bin/env python3
"""Validate glossaries and patched MsdialWorkbench source files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from l10n_common import TARGETS, extract_placeholders, iter_target_files


def contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def validate_glossaries(glossary_dir: Path, targets: List[str]) -> List[str]:
    errors: List[str] = []
    for t in targets:
        path = glossary_dir / TARGETS[t]["dict_file"]
        if not path.exists():
            errors.append(f"[{t}] Missing dictionary file: {path}")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data.get("entries", data)
        if not isinstance(entries, dict):
            errors.append(f"[{t}] Invalid JSON format in {path}")
            continue
        for src, dst in entries.items():
            if not isinstance(dst, str):
                errors.append(f"[{t}] Non-string value for {src!r}")
                continue
            if not dst:
                continue
            # Placeholder consistency
            sp = extract_placeholders(src)
            dp = extract_placeholders(dst)
            if sp != dp:
                errors.append(f"[{t}] Placeholder mismatch: {src!r} ({sp}) -> {dst!r} ({dp})")
            # Ensure filter patterns were never accidentally modified
            if "|" in src and ("*." in src):
                s_parts = src.split("|")
                d_parts = dst.split("|")
                if len(s_parts) == len(d_parts):
                    for i in range(1, len(s_parts), 2):
                        if s_parts[i] != d_parts[i]:
                            errors.append(f"[{t}] Filter pattern changed: {src!r} -> {dst!r}")
    return errors


def validate_patched_source(source_root: Path, targets: List[str]) -> List[str]:
    errors: List[str] = []
    for t in targets:
        xaml_files, cs_files = iter_target_files(source_root, t)
        for p in xaml_files:
            raw = p.read_bytes()
            if contains_cjk(raw.decode("utf-8", errors="ignore")):
                if not raw.startswith(b"\xef\xbb\xbf"):
                    errors.append(f"[{t}] Modified XAML missing UTF-8 BOM: {p.relative_to(source_root)}")
            try:
                ET.fromstring(raw.decode("utf-8-sig"))
            except Exception as exc:
                errors.append(f"[{t}] Invalid XAML {p.relative_to(source_root)}: {exc}")

        for p in cs_files:
            raw = p.read_bytes()
            txt = raw.decode("utf-8-sig", errors="ignore")
            if contains_cjk(txt):
                if not raw.startswith(b"\xef\xbb\xbf"):
                    errors.append(f"[{t}] Modified C# missing UTF-8 BOM: {p.relative_to(source_root)}")
            # Guardrail: VersionAction in MsdialCoreTestApp must remain intact
            if t == "msdial-cli" and p.name == "Program.cs":
                if "class VersionAction" not in txt:
                    errors.append("[msdial-cli] VersionAction missing in Program.cs")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate zh-CN glossaries and patched source files.")
    parser.add_argument("--source", required=True, help="Path to patched MsdialWorkbench repository.")
    parser.add_argument(
        "--target",
        default="all",
        choices=["all", *TARGETS.keys()],
        help="Target module(s) to validate.",
    )
    parser.add_argument(
        "--glossary-dir",
        default=str(Path(__file__).resolve().parent.parent / "glossary"),
        help="Directory containing glossary JSON files.",
    )
    args = parser.parse_args()

    source_root = Path(args.source).resolve()
    glossary_dir = Path(args.glossary_dir).resolve()
    targets = list(TARGETS.keys()) if args.target == "all" else [args.target]

    errors = validate_glossaries(glossary_dir, targets) + validate_patched_source(source_root, targets)
    if errors:
        print(f"[FAIL] {len(errors)} validation error(s):")
        for e in errors[:50]:
            print("  -", e)
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more.")
        sys.exit(1)

    print(f"[PASS] All glossaries and patched files validated cleanly for: {', '.join(targets)}")


if __name__ == "__main__":
    main()
