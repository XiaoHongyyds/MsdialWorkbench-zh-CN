#!/usr/bin/env python3
"""Apply Simplified Chinese localization dictionaries losslessly to MsdialWorkbench."""

from __future__ import annotations

import argparse
import html
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from l10n_common import (
    TARGETS,
    SpanReplacement,
    encode_cs_string_body,
    read_text_preserve,
    scan_module,
)


def load_dictionary(glossary_dir: Path, target: str) -> Dict[str, str]:
    path = glossary_dir / TARGETS[target]["dict_file"]
    if not path.exists():
        raise FileNotFoundError(f"Dictionary not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries", data) if isinstance(data, dict) else {}
    return {k: v for k, v in entries.items() if isinstance(v, str) and v != ""}


def xml_escape_attr(text: str, quote: str) -> str:
    escaped = html.escape(text, quote=False)
    if quote == '"':
        escaped = escaped.replace('"', "&quot;")
    elif quote == "'":
        escaped = escaped.replace("'", "&apos;")
    escaped = escaped.replace("\r", "&#13;").replace("\n", "&#10;")
    return escaped


def xml_escape_text(text: str) -> str:
    return html.escape(text, quote=False)


def patch_msfinder_net8(source_root: Path, dry_run: bool = False) -> bool:
    csproj = source_root / "src/MSFINDER/MsfinderConsoleAppCore/MsfinderConsoleAppCore.csproj"
    if not csproj.exists():
        print(f"[warn] MsfinderConsoleAppCore.csproj not found: {csproj}")
        return False
    src, _ = read_text_preserve(csproj)
    old = "<TargetFrameworks>netcoreapp3.1;net472</TargetFrameworks>"
    new = "<TargetFrameworks>net8.0;netcoreapp3.1;net472</TargetFrameworks>"
    if new in src:
        print("[msfinder-cli] MsfinderConsoleAppCore.csproj already targets net8.0")
        return False
    if old not in src:
        print(f"[warn] Expected TargetFrameworks tag not found in {csproj}")
        return False
    if not dry_run:
        updated = src.replace(old, new, 1)
        csproj.write_bytes(updated.encode("utf-8-sig"))
    print("[msfinder-cli] Patched MsfinderConsoleAppCore.csproj to add net8.0 target framework")
    return True


def apply_target(
    source_root: Path,
    glossary_dir: Path,
    target: str,
    dry_run: bool = False,
) -> dict:
    dictionary = load_dictionary(glossary_dir, target)
    spans = scan_module(source_root, target)

    by_file: Dict[str, List[SpanReplacement]] = defaultdict(list)
    for sp in spans:
        by_file[sp.file_rel].append(sp)

    files_modified = 0
    replacements_applied = 0
    missing_keys = set()

    for rel, file_spans in sorted(by_file.items()):
        path = source_root / rel
        src, _ = read_text_preserve(path)
        edits: List[Tuple[int, int, str]] = []

        # Group filter parts that share the same token content range
        filter_groups: Dict[Tuple[int, int], List[SpanReplacement]] = defaultdict(list)
        normal_spans: List[SpanReplacement] = []
        for sp in file_spans:
            if sp.kind == "cs_filter_part":
                filter_groups[(sp.start, sp.end)].append(sp)
            else:
                normal_spans.append(sp)

        for sp in normal_spans:
            zh = dictionary.get(sp.text)
            if zh is None:
                missing_keys.add(sp.text)
                continue
            if zh == sp.text:
                continue
            if sp.kind == "xaml_attr":
                new_raw = xml_escape_attr(zh, sp.quote_style or '"')
            elif sp.kind == "xaml_text":
                new_raw = xml_escape_text(zh)
            elif sp.kind == "cs_string":
                new_raw = encode_cs_string_body(zh, sp.quote_style)
            else:
                continue
            if new_raw != src[sp.start : sp.end]:
                edits.append((sp.start, sp.end, new_raw))

        for (s_off, e_off), grp in filter_groups.items():
            orig_decoded = grp[0].raw_original
            prefix = grp[0].quote_style
            parts = orig_decoded.split("|")
            changed = False
            for sp in grp:
                idx = sp.meta["part_index"]
                zh = dictionary.get(sp.text)
                if zh is None:
                    missing_keys.add(sp.text)
                    continue
                if zh != sp.text:
                    parts[idx] = zh
                    changed = True
            if changed:
                rejoined = "|".join(parts)
                new_raw = encode_cs_string_body(rejoined, prefix)
                if new_raw != src[s_off:e_off]:
                    edits.append((s_off, e_off, new_raw))

        if not edits:
            continue

        # Sort descending and ensure non-overlapping
        edits.sort(key=lambda x: (x[0], x[1]), reverse=True)
        filtered_edits: List[Tuple[int, int, str]] = []
        last_start = len(src) + 1
        for s_off, e_off, new_raw in edits:
            if e_off <= last_start:
                filtered_edits.append((s_off, e_off, new_raw))
                last_start = s_off

        updated = src
        for s_off, e_off, new_raw in filtered_edits:
            updated = updated[:s_off] + new_raw + updated[e_off:]

        # Validate XAML immediately before writing
        if rel.endswith(".xaml"):
            try:
                ET.fromstring(updated)
            except ET.ParseError as exc:
                raise RuntimeError(f"XAML became invalid after patching {rel}: {exc}") from exc

        if updated != src:
            files_modified += 1
            replacements_applied += len(filtered_edits)
            if not dry_run:
                # Always write UTF-8 with BOM so Windows .NET Framework MSBuild reads Chinese correctly
                path.write_bytes(updated.encode("utf-8-sig"))

    return {
        "target": target,
        "files_scanned": len(by_file),
        "files_modified": files_modified,
        "replacements": replacements_applied,
        "missing_unique": len(missing_keys),
        "dict_size": len(dictionary),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply zh-CN localization to MsdialWorkbench.")
    parser.add_argument("--source", required=True, help="Path to cloned MsdialWorkbench repository.")
    parser.add_argument(
        "--target",
        default="all",
        choices=["all", *TARGETS.keys()],
        help="Target module to patch.",
    )
    parser.add_argument(
        "--glossary-dir",
        default=str(Path(__file__).resolve().parent.parent / "glossary"),
        help="Directory containing glossary JSON files.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Do not write modified files.")
    parser.add_argument("--stats", action="store_true", help="Print detailed summary stats.")
    parser.add_argument(
        "--no-patch-msfinder-net8",
        action="store_true",
        help="Do not add net8.0 target framework to MsfinderConsoleAppCore.csproj.",
    )
    args = parser.parse_args()

    source_root = Path(args.source).resolve()
    glossary_dir = Path(args.glossary_dir).resolve()
    targets = list(TARGETS.keys()) if args.target == "all" else [args.target]

    total_files = 0
    total_repl = 0
    for t in targets:
        st = apply_target(source_root, glossary_dir, t, dry_run=args.dry_run)
        total_files += st["files_modified"]
        total_repl += st["replacements"]
        print(
            f"[{st['target']}] dict={st['dict_size']} files_modified={st['files_modified']}/{st['files_scanned']} "
            f"replacements={st['replacements']} missing_unique={st['missing_unique']}"
            + (" (dry-run)" if args.dry_run else "")
        )

    if ("msfinder-cli" in targets) and not args.no_patch_msfinder_net8:
        patch_msfinder_net8(source_root, dry_run=args.dry_run)

    if args.stats:
        print(f"[summary] total_files_modified={total_files} total_replacements={total_repl}")


if __name__ == "__main__":
    main()
