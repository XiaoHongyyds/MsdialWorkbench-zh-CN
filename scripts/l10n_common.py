#!/usr/bin/env python3
"""Shared lossless XAML and C# UI string scanning helpers for MsdialWorkbench-zh-CN."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple
import xml.etree.ElementTree as ET

TARGETS: Dict[str, dict] = {
    "msdial-gui": {
        "dict_file": "msdial_gui.zh-CN.json",
        "xaml_globs": [
            "src/MSDIAL5/MsdialGuiApp/**/*.xaml",
        ],
        "cs_globs": [
            "src/MSDIAL5/MsdialGuiApp/View/**/*.cs",
            "src/MSDIAL5/MsdialGuiApp/ViewModel/**/*.cs",
            "src/MSDIAL5/MsdialGuiApp/Common/**/*.cs",
            "src/MSDIAL5/MsdialGuiApp/Utility/**/*.cs",
            "src/MSDIAL5/MsdialGuiApp/App.xaml.cs",
        ],
        "cs_compare_globs": [
            "src/MSDIAL5/MsdialGuiApp/**/*.cs",
        ],
    },
    "msfinder-gui": {
        "dict_file": "msfinder_gui.zh-CN.json",
        "xaml_globs": [
            "src/MSFINDER/MSFINDER/**/*.xaml",
            "src/MSFINDER/MassSpectrogramMsfinder/**/*.xaml",
        ],
        "cs_globs": [
            "src/MSFINDER/MSFINDER/**/*.cs",
            "src/MSFINDER/MassSpectrogramMsfinder/**/*.cs",
        ],
        "cs_compare_globs": [
            "src/MSFINDER/MSFINDER/**/*.cs",
            "src/MSFINDER/MassSpectrogramMsfinder/**/*.cs",
        ],
    },
    "msdial-cli": {
        "dict_file": "msdial_cli.zh-CN.json",
        "xaml_globs": [],
        "cs_globs": [
            "tests/MSDIAL5/MsdialCoreTestApp/Program.cs",
            "tests/MSDIAL5/MsdialCoreTestApp/Process/**/*.cs",
        ],
        "cs_compare_globs": [],
    },
    "msfinder-cli": {
        "dict_file": "msfinder_cli.zh-CN.json",
        "xaml_globs": [],
        "cs_globs": [
            "src/MSFINDER/MsfinderConsoleAppCore/Program.cs",
            "src/MSFINDER/MsfinderConsoleAppCore/Process/**/*.cs",
        ],
        "cs_compare_globs": [],
    },
}

XAML_ATTR_WHITELIST: Set[str] = {
    "Header",
    "Content",
    "Title",
    "Text",
    "ToolTip",
    "Label",
    "Watermark",
    "Caption",
    "Description",
    "ToolTipService.ToolTip",
    "PlaceholderText",
    "PromptText",
    "DisplayName",
    "HeaderText",
    "TabTitle",
    "GroupName",  # Wait: do NOT translate GroupName! Removed below.
}
XAML_ATTR_WHITELIST.discard("GroupName")

XAML_TEXT_TAG_WHITELIST: Set[str] = {
    "TextBlock",
    "Label",
    "Button",
    "CheckBox",
    "RadioButton",
    "Run",
    "MenuItem",
    "TabItem",
    "GroupBox",
    "RibbonButton",
    "RibbonTab",
    "RibbonGroup",
    "RibbonApplicationMenuItem",
    "RibbonMenuItem",
    "RibbonToggleButton",
    "RibbonCheckBox",
    "RibbonRadioButton",
    "RibbonMenuButton",
    "RibbonSplitButton",
    "ToolTip",
    "Hyperlink",
    "ToggleButton",
    "Expander",
    "DataGridTextColumn",
    "DataGridTemplateColumn",
    "GridViewColumn",
}

EXCLUDE_DIRS = {"bin", "obj", ".git", ".vs", "packages", "CytoscapeLocal", "CytoscapeLocalBrowser"}

NON_TRANSLATABLE_EXACT: Set[str] = {
    "m/z", "RT", "RI", "CCS", "MS", "MS1", "MS2", "MS/MS", "MS/MSALL", "MSn",
    "LC-MS", "GC-MS", "DI-MS", "IM-MS", "LC-IM-MS", "EI-MS", "CI-MS", "MS-DIAL", "MS-FINDER",
    "ESI", "EI", "CI", "APCI", "MALDI", "DDA", "DIA", "SWATH", "AIF", "PRM", "MRM", "SRM",
    "SMILES", "InChI", "InChIKey", "CAS", "ID", "No", "No.", "N/A", "NaN", "null", "true", "false",
    "FWHM", "S/N", "EIC", "TIC", "BPC", "XIC", "QC", "RSD", "CV", "SD", "PCA", "OPLS", "PLS",
    "FSEA", "MINEs", "HMDB", "PubChem", "KEGG", "KNApSAcK", "MassBank", "MoNA", "GNPS", "NIST",
    "ChEBI", "LIPID MAPS", "LipidBlast", "ClassyFire", "Cytoscape", "GitHub", "RIKEN",
    "MSP", "MAT", "MGF", "SDF", "MOL", "mzML", "mzXML", "mzTab", "mzTab-M", "CDF", "IBF", "ABF",
    "CSV", "TSV", "TXT", "JSON", "XML", "PDF", "PNG", "JPG", "SVG", "BMP", "INI", "EXE",
    "Da", "mDa", "ppm", "eV", "keV", "V", "kV", "min", "sec", "s", "ms", "Hz", "kHz", "nm", "um",
    "Da.", "m/z:", "RT:", "RI:", "CCS:", "ID:", "CV:", "S/N:", "FWHM:", "p-value", "log2", "log10",
    "Segoe UI", "Arial", "Tahoma", "Calibri", "Consolas", "Times New Roman", "Meiryo", "Meiryo UI",
    "MS Sans Serif", "MS Gothic", "MS PGothic", "Verdana", "Helvetica", "Courier New",
    "x", "X", "y", "Y", "z", "Z", "C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I", "Si",
    "H+", "H-", "Na+", "K+", "NH4+", "Cl-", "FA", "OAD", "EAD", "CID", "HCD", "ETD", "UVPD",
    "EIEIO", "HRMS", "UPLC", "HPLC", "TOF", "QTOF", "Orbitrap", "TIMS", "DTIMS", "TWIMS",
    "KO", "WT", "GUI", "CLI", "API", "URL", "URI", "UTF-8", "ASCII", "SQL", "DLL", "RAM", "CPU",
    "OK",  # actually OK -> 确定 is handled by skipping? No, let's remove OK from skip so it gets translated!
}
NON_TRANSLATABLE_EXACT.discard("OK")

_URL_RE = re.compile(r"^(?:https?://|ftp://|mailto:|pack://|file://|www\.)", re.I)
_EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
_PATH_RE = re.compile(r"^(?:[A-Za-z]:\\|\\\\|\./|\.\./|/[\w.-]+/)")
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{3,8}$")
_EXT_RE = re.compile(r"^\*?\.?[A-Za-z0-9]{1,5}(?:\s*;\s*\*?\.[A-Za-z0-9]{1,5})*$")
_NUM_UNIT_RE = re.compile(r"^[-+]?\d+(?:\.\d+)?(?:\s*(?:%|px|pt|em|mm|cm|m|s|ms|min|sec|da|mda|ppm|ev|v|hz|khz|mb|gb|kb|db|m/z|rt|ri|ccs))?$", re.I)
_PLACEHOLDER_ONLY_RE = re.compile(r"^(?:\{\d+(?::[^}]+)?\}|[\s\W_])+$")
_SHORT_SYMBOL_RE = re.compile(r"^[A-Z0-9+\-*/()\[\].,:;_%#=<>?@&^~| ]{1,3}$")
_FORMAT_STR_RE = re.compile(r"^[\d.,#0%+\-]+$")
_CLI_FLAG_RE = re.compile(r"^--?[a-zA-Z0-9][a-zA-Z0-9_-]*$")
_CLI_CMD_EXACT = {
    "lcms", "gcms", "dims", "imms", "lcimms", "msn", "template", "validate", "image",
    "mssearch", "predict", "annotate", "generate",
    "Positive", "Negative", "DDA", "SWATH", "AIF", "Centroid", "Profile",
    "Metabolomics", "Lipidomics", "True", "False",
}
_HAS_LETTER_RE = re.compile(r"[A-Za-z]")
_FORMULA_LIKE_RE = re.compile(r"^(?:[A-Z][a-z]?\d*){1,8}(?:[+\-]\d*)?$")
_ADDUCT_LIKE_RE = re.compile(r"^\[(?:\d*M|[A-Za-z0-9]+)(?:[+\-][A-Za-z0-9]+)*\][\d+\-]*$")
_KEY_VAL_LINE_RE = re.compile(r"^[A-Z][A-Za-z0-9 /()_-]+:\s*$")
_VERSION_RE = re.compile(r"^v?\d+\.\d+(?:\.\d+)*(?:[-+][\w.]+)?$", re.I)
_PLACEHOLDER_TOKEN_RE = re.compile(r"\{\d+(?:,-?\d+)?(?::[^}]+)?\}")


@dataclass
class SpanReplacement:
    start: int
    end: int
    raw_original: str
    text: str
    kind: str  # "xaml_attr", "xaml_text", "cs_string", "cs_filter_part"
    file_rel: str
    context: str = ""
    quote_style: str = ""  # for cs: "", "@", "$", "$@", "@$"
    meta: Optional[dict] = None


def should_skip_path(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.parts)


def iter_target_files(source_root: Path, target: str) -> Tuple[List[Path], List[Path]]:
    cfg = TARGETS[target]
    xaml_files: Set[Path] = set()
    cs_files: Set[Path] = set()
    for pat in cfg["xaml_globs"]:
        for p in source_root.glob(pat):
            if p.is_file() and not should_skip_path(p.relative_to(source_root)):
                xaml_files.add(p)
    for pat in cfg["cs_globs"]:
        for p in source_root.glob(pat):
            if p.is_file() and not should_skip_path(p.relative_to(source_root)):
                if p.name.endswith(".Designer.cs") or p.name.endswith(".g.cs") or p.name.endswith(".g.i.cs"):
                    continue
                cs_files.add(p)
    return sorted(xaml_files), sorted(cs_files)


def is_translatable_text(text: str, allow_short_word: bool = False) -> bool:
    s = text.strip()
    if not s:
        return False
    if s.startswith("{") and "}" in s and not re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}", s):
        return False
    if not _HAS_LETTER_RE.search(s):
        return False
    if s in NON_TRANSLATABLE_EXACT:
        return False
    if _URL_RE.match(s) or _EMAIL_RE.match(s) or _HEX_COLOR_RE.match(s):
        return False
    if _PATH_RE.match(s) and " " not in s:
        return False
    if _VERSION_RE.match(s):
        return False
    if _PLACEHOLDER_ONLY_RE.match(s):
        return False
    if _NUM_UNIT_RE.match(s):
        return False
    if _ADDUCT_LIKE_RE.match(s):
        return False
    if _CLI_FLAG_RE.match(s):
        return False
    if _FORMAT_STR_RE.match(s):
        return False
    if s.startswith("*.") and " " not in s:
        return False
    if s.startswith("{Binding") or s.startswith("{StaticResource") or s.startswith("{DynamicResource") or s.startswith("{x:") or s.startswith("{TemplateBinding"):
        return False
    if not allow_short_word and len(s) == 1:
        return False
    # Single-token filenames with extensions like foo.txt
    if re.match(r"^[\w.-]+\.(?:txt|csv|tsv|msp|mat|mgf|sdf|xml|json|ini|exe|dll|png|ico|jpg|html|js|css|mzml|mzxml|lbm2|esd|efd|icd|msd|etm|egm|eif|cho|ndb|pid|ufd|anf|apf|fbt)$", s, re.I):
        return False
    # Short element symbols / chemical abbreviations
    if re.match(r"^(?:[A-Z]{1,2}\d*|[a-z]{1})$", s):
        return False
    if s in {"...", "--", "N/A", "NA", "TBD", "TODO"}:
        return False
    # Simple camel/snake identifiers without spaces that look like code keys
    if " " not in s and "_" in s and not s.startswith("_") and re.match(r"^[A-Za-z0-9_]+$", s):
        return False
    if " " not in s and re.match(r"^[A-Za-z0-9]+\.[A-Za-z0-9.]+$", s) and len(s) > 4:
        # e.g., System.String or Foo.Bar
        if not s.endswith("...") and not s.endswith("."):
            return False
    return True


def extract_placeholders(s: str) -> List[str]:
    return sorted(_PLACEHOLDER_TOKEN_RE.findall(s))


def read_text_preserve(path: Path) -> Tuple[str, str]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


# ---------------------------------------------------------------------------
# C# lexer (fast, handles comments, verbatim strings, interpolated strings)
# ---------------------------------------------------------------------------

@dataclass
class CsStringToken:
    start: int       # offset of first char of token (including @/$ prefixes)
    end: int         # offset past closing quote
    prefix: str      # "", "@", "$", "$@", "@$"
    content_start: int
    content_end: int
    decoded: str     # unescaped string content


def scan_cs_strings(src: str) -> List[CsStringToken]:
    tokens: List[CsStringToken] = []
    n = len(src)
    i = 0
    while i < n:
        c = src[i]
        # Line comment
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            nl = src.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        # Block comment
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        # Char literal
        if c == "'":
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == "'":
                    i += 1
                    break
                i += 1
            continue
        # Raw string literal """...""" (C# 11+) - skip safely
        if c == '"' and src.startswith('"""', i):
            j = i
            while j < n and src[j] == '"':
                j += 1
            qlen = j - i
            end = src.find('"' * qlen, j)
            i = n if end == -1 else end + qlen
            continue
        # String literal prefixes
        prefix = ""
        start = i
        if c == "@" and i + 1 < n and src[i + 1] == '"':
            prefix = "@"
            i += 1
        elif c == "$" and i + 1 < n and src[i + 1] == '"':
            prefix = "$"
            i += 1
        elif c == "$" and i + 2 < n and src[i + 1] == "@" and src[i + 2] == '"':
            prefix = "$@"
            i += 2
        elif c == "@" and i + 2 < n and src[i + 1] == "$" and src[i + 2] == '"':
            prefix = "@$"
            i += 2

        if src[i] == '"':
            is_verbatim = "@" in prefix
            is_interp = "$" in prefix
            cs = i + 1
            i += 1
            brace_depth = 0
            while i < n:
                ch = src[i]
                if is_interp and brace_depth == 0 and ch == "{":
                    if i + 1 < n and src[i + 1] == "{":
                        i += 2
                        continue
                    brace_depth = 1
                    i += 1
                    continue
                if is_interp and brace_depth > 0:
                    if ch == "{":
                        brace_depth += 1
                    elif ch == "}":
                        brace_depth -= 1
                    elif ch == '"':
                        # nested string inside interpolation - skip conservatively
                        i += 1
                        while i < n:
                            if src[i] == "\\":
                                i += 2
                                continue
                            if src[i] == '"':
                                i += 1
                                break
                            i += 1
                        continue
                    i += 1
                    continue

                if is_verbatim:
                    if ch == '"':
                        if i + 1 < n and src[i + 1] == '"':
                            i += 2
                            continue
                        ce = i
                        i += 1
                        raw_body = src[cs:ce]
                        decoded = raw_body.replace('""', '"')
                        tokens.append(CsStringToken(start, i, prefix, cs, ce, decoded))
                        break
                    i += 1
                else:
                    if ch == "\\":
                        i += 2
                        continue
                    if ch == '"':
                        ce = i
                        i += 1
                        raw_body = src[cs:ce]
                        decoded = decode_cs_regular_string(raw_body)
                        tokens.append(CsStringToken(start, i, prefix, cs, ce, decoded))
                        break
                    i += 1
            continue
        i += 1
    return tokens


_CS_ESC_MAP = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "\\": "\\",
    '"': '"',
    "'": "'",
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "f": "\f",
    "v": "\v",
}


def decode_cs_regular_string(raw: str) -> str:
    out: List[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == "\\" and i + 1 < n:
            nxt = raw[i + 1]
            if nxt in _CS_ESC_MAP:
                out.append(_CS_ESC_MAP[nxt])
                i += 2
            elif nxt == "u" and i + 5 < n:
                try:
                    out.append(chr(int(raw[i + 2 : i + 6], 16)))
                    i += 6
                except ValueError:
                    out.append(raw[i : i + 2])
                    i += 2
            elif nxt == "x" and i + 3 < n:
                m = re.match(r"^[0-9A-Fa-f]{1,4}", raw[i + 2 :])
                if m:
                    out.append(chr(int(m.group(0), 16)))
                    i += 2 + len(m.group(0))
                else:
                    out.append(raw[i : i + 2])
                    i += 2
            else:
                out.append(ch)
                out.append(nxt)
                i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def encode_cs_string_body(text: str, prefix: str) -> str:
    if "@" in prefix:
        return text.replace('"', '""')
    # Regular string (keep literal newlines escaped)
    out: List[str] = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\0":
            out.append("\\0")
        else:
            out.append(ch)
    return "".join(out)


def collect_compared_cs_literals(source_root: Path, target: str) -> Set[str]:
    """Collect string literals compared in C# code so ComboBoxItem texts matched in logic are protected."""
    cfg = TARGETS[target]
    compared: Set[str] = set()
    for pat in cfg.get("cs_compare_globs", []):
        for p in source_root.glob(pat):
            if not p.is_file() or should_skip_path(p.relative_to(source_root)):
                continue
            src, _ = read_text_preserve(p)
            for tok in scan_cs_strings(src):
                before = src[max(0, tok.start - 20) : tok.start]
                after = src[tok.end : min(len(src), tok.end + 12)]
                if (
                    re.search(r"(?:==|!=|\.Equals\s*\(|\bcase)\s*$", before)
                    or re.match(r"^\s*(?:==|!=|:)", after)
                ):
                    if tok.decoded.strip():
                        compared.add(tok.decoded.strip())
    return compared


# ---------------------------------------------------------------------------
# Lossless XAML scanner (linear-time, no backtracking)
# ---------------------------------------------------------------------------

_TAG_TOKEN_RE = re.compile(
    r"<!--.*?-->|"
    r"<\?.*?\?>|"
    r"<!\[CDATA\[.*?\]\]>|"
    r"<!DOCTYPE[^>]*>|"
    r"</([A-Za-z_][\w:.-]*)\s*>|"
    r"<([A-Za-z_][\w:.-]*)((?:\"[^\"]*\"|'[^']*'|[^\"'>/])*?)\s*(/?)>",
    re.S,
)
_ATTR_RE = re.compile(
    r'([A-Za-z_][\w:.-]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')',
    re.S,
)


def local_tag_name(tag: str) -> str:
    return tag.split(":", 1)[-1]


def extract_xaml_spans(
    src: str,
    file_rel: str,
    protected_combo_literals: Set[str],
) -> List[SpanReplacement]:
    spans: List[SpanReplacement] = []
    # Stack of (full_tag, local_name, has_literal_selected_value_path)
    stack: List[Tuple[str, str, bool]] = []
    pos = 0
    for m in _TAG_TOKEN_RE.finditer(src):
        # Text node between previous tag end and this tag start
        if m.start() > pos and stack:
            parent_local = stack[-1][1]
            if parent_local in XAML_TEXT_TAG_WHITELIST:
                raw_node = src[pos : m.start()]
                stripped = raw_node.strip()
                if stripped and not stripped.startswith("{"):
                    decoded = html.unescape(stripped)
                    # Skip ComboBoxItem children matched in C# or inside SelectedValuePath="Content"/"Text" ComboBox
                    in_combo = any(t[1] == "ComboBoxItem" for t in stack)
                    in_literal_combo = any(t[2] for t in stack)
                    if in_literal_combo or (in_combo and decoded.strip() in protected_combo_literals):
                        pass
                    elif is_translatable_text(decoded):
                        # Preserve leading/trailing whitespace outside trimmed span
                        lead = len(raw_node) - len(raw_node.lstrip())
                        trail = len(raw_node) - len(raw_node.rstrip())
                        s_off = pos + lead
                        e_off = m.start() - trail
                        spans.append(
                            SpanReplacement(
                                start=s_off,
                                end=e_off,
                                raw_original=src[s_off:e_off],
                                text=decoded,
                                kind="xaml_text",
                                file_rel=file_rel,
                                context=f"<{parent_local}>",
                            )
                        )

        closing_tag = m.group(1)
        open_tag = m.group(2)
        attr_blob = m.group(3) or ""
        self_close = bool(m.group(4))

        if closing_tag:
            if stack and stack[-1][0] == closing_tag:
                stack.pop()
            elif any(t[0] == closing_tag for t in stack):
                while stack and stack[-1][0] != closing_tag:
                    stack.pop()
                if stack:
                    stack.pop()
        elif open_tag:
            local = local_tag_name(open_tag)
            attr_base = m.start(3)
            is_literal_combo = (
                local == "ComboBox"
                and bool(re.search(r'\bSelectedValuePath\s*=\s*["\'](?:Content|Text)["\']', attr_blob))
            )
            parent_literal_combo = any(t[2] for t in stack) or is_literal_combo
            # Check attributes
            if local != "Setter":
                for am in _ATTR_RE.finditer(attr_blob):
                    attr_name = am.group(1)
                    if attr_name not in XAML_ATTR_WHITELIST:
                        continue
                    g_idx = 2 if am.group(2) is not None else 3
                    raw_val = am.group(g_idx)
                    if not raw_val:
                        continue
                    decoded = html.unescape(raw_val)
                    if local == "ComboBoxItem" and attr_name == "Content":
                        if parent_literal_combo or decoded.strip() in protected_combo_literals:
                            continue
                    if local == "TextBlock" and attr_name == "Text" and parent_literal_combo:
                        continue
                    if decoded.strip().startswith("{"):
                        continue
                    if local == "DataGridTextColumn" and attr_name != "Header":
                        continue
                    if not is_translatable_text(decoded):
                        continue
                    s_off = attr_base + am.start(g_idx)
                    e_off = attr_base + am.end(g_idx)
                    spans.append(
                        SpanReplacement(
                            start=s_off,
                            end=e_off,
                            raw_original=raw_val,
                            text=decoded,
                            kind="xaml_attr",
                            file_rel=file_rel,
                            context=f"{local}.{attr_name}",
                            quote_style='"' if g_idx == 2 else "'",
                        )
                    )
            else:
                prop_m = re.search(r'\bProperty\s*=\s*"(Header|Content|Title|ToolTip|Label|Watermark|Caption|Description)"', attr_blob)
                if prop_m:
                    for am in _ATTR_RE.finditer(attr_blob):
                        if am.group(1) != "Value":
                            continue
                        g_idx = 2 if am.group(2) is not None else 3
                        raw_val = am.group(g_idx)
                        decoded = html.unescape(raw_val)
                        if not decoded.strip().startswith("{") and is_translatable_text(decoded):
                            s_off = attr_base + am.start(g_idx)
                            e_off = attr_base + am.end(g_idx)
                            spans.append(
                                SpanReplacement(
                                    start=s_off,
                                    end=e_off,
                                    raw_original=raw_val,
                                    text=decoded,
                                    kind="xaml_attr",
                                    file_rel=file_rel,
                                    context=f"Setter.{prop_m.group(1)}",
                                    quote_style='"' if g_idx == 2 else "'",
                                )
                            )
            if not self_close:
                stack.append((open_tag, local, is_literal_combo))

        pos = m.end()
    return spans


# ---------------------------------------------------------------------------
# Lossless C# UI string slot scanner
# ---------------------------------------------------------------------------

_DIALOG_ASSIGN_RE = re.compile(
    r"(?:\b|\.)(Title|Description|Label|Caption|Message|Header|Text|SubLabel|InitialMessage|ProgressLabel|ToolTip|Content)\s*=\s*$",
)
_FILTER_ASSIGN_RE = re.compile(r"(?:\b|\.)Filter\s*=\s*$")
_MSG_CALL_RE = re.compile(
    r"(?:"
    r"MessageBox\.Show|"
    r"new\s+MessageBoxRequest|"
    r"new\s+ErrorMessageBoxRequest|"
    r"new\s+ShortMessageWindow|"
    r"new\s+ProgressBarMultiContainerRequest|"
    r"new\s+ProgressBarRequest|"
    r"new\s+SaveFileNameRequest|"
    r"new\s+OpenFileRequest|"
    r"new\s+SelectFolderRequest|"
    r"ShowMessageBox|"
    r"MessageHelper\.\w+|"
    r"ShowErrorMessage|"
    r"ShowWarningMessage|"
    r"ShowInfoMessage"
    r")\s*\(",
)
_CLI_CONSOLE_CALL_RE = re.compile(
    r"(?:"
    r"Console\.(?:Error\.)?Write(?:Line)?|"
    r"new\s+Command|"
    r"new\s+RootCommand|"
    r"new\s+Option<[^>]+>|"
    r"new\s+Option|"
    r"new\s+Argument<[^>]+>|"
    r"new\s+Argument|"
    r"description\s*:|"
    r"Description\s*=|"
    r"HelpName\s*="
    r")"
)
_FIND_CALL_PAREN_RE = re.compile(r"\b(?:MessageBox\.Show|new\s+MessageBoxRequest|new\s+ErrorMessageBoxRequest|new\s+ShortMessageWindow|new\s+ProgressBarRequest|new\s+ProgressBarMultiContainerRequest|new\s+SaveFileNameRequest|new\s+OpenFileRequest|new\s+SelectFolderRequest|MessageHelper\.\w+|Console\.WriteLine|Console\.Write|Console\.Error\.WriteLine|Console\.Error\.Write|new\s+Command|new\s+RootCommand|new\s+Option(?:<[^>]+>)?|new\s+Argument(?:<[^>]+>)?)\s*\(")


def _find_matching_paren(src: str, open_idx: int) -> int:
    depth = 0
    i = open_idx
    n = len(src)
    while i < n:
        c = src[i]
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            nl = src.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if c == "'":
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == "'":
                    i += 1
                    break
                i += 1
            continue
        if c == '"':
            is_verb = i > 0 and src[i - 1] == "@"
            i += 1
            while i < n:
                if is_verb:
                    if src[i] == '"':
                        if i + 1 < n and src[i + 1] == '"':
                            i += 2
                            continue
                        i += 1
                        break
                    i += 1
                else:
                    if src[i] == "\\":
                        i += 2
                        continue
                    if src[i] == '"':
                        i += 1
                        break
                    i += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _split_top_level_args(src: str, start: int, end: int) -> List[Tuple[int, int]]:
    args: List[Tuple[int, int]] = []
    cur = start
    depth_p = depth_b = depth_c = 0
    i = start
    while i < end:
        c = src[i]
        if c == "/" and i + 1 < end and src[i + 1] == "/":
            nl = src.find("\n", i + 2, end)
            i = end if nl == -1 else nl + 1
            continue
        if c == "/" and i + 1 < end and src[i + 1] == "*":
            cl = src.find("*/", i + 2, end)
            i = end if cl == -1 else cl + 2
            continue
        if c == "'":
            i += 1
            while i < end:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == "'":
                    i += 1
                    break
                i += 1
            continue
        if c == '"':
            is_verb = i > start and src[i - 1] == "@"
            i += 1
            while i < end:
                if is_verb:
                    if src[i] == '"':
                        if i + 1 < end and src[i + 1] == '"':
                            i += 2
                            continue
                        i += 1
                        break
                    i += 1
                else:
                    if src[i] == "\\":
                        i += 2
                        continue
                    if src[i] == '"':
                        i += 1
                        break
                    i += 1
            continue
        if c == "(":
            depth_p += 1
        elif c == ")":
            depth_p -= 1
        elif c == "[":
            depth_b += 1
        elif c == "]":
            depth_b -= 1
        elif c == "{":
            depth_c += 1
        elif c == "}":
            depth_c -= 1
        elif c == "," and depth_p == 0 and depth_b == 0 and depth_c == 0:
            args.append((cur, i))
            cur = i + 1
        i += 1
    if cur < end:
        args.append((cur, end))
    return args


def _get_method_ranges_to_skip(src: str, target: str) -> List[Tuple[int, int]]:
    ranges: List[Tuple[int, int]] = []
    if target == "msdial-cli":
        # Never touch VersionAction or version output
        for m in re.finditer(r"class\s+VersionAction\b", src):
            b = src.find("{", m.end())
            if b != -1:
                depth = 0
                for j in range(b, len(src)):
                    if src[j] == "{":
                        depth += 1
                    elif src[j] == "}":
                        depth -= 1
                        if depth == 0:
                            ranges.append((m.start(), j + 1))
                            break
    return ranges


def _in_ranges(idx: int, ranges: List[Tuple[int, int]]) -> bool:
    return any(s <= idx < e for s, e in ranges)


def _is_cli_protected_token(text: str, target: str) -> bool:
    s = text.strip()
    if s in _CLI_CMD_EXACT:
        return True
    if _CLI_FLAG_RE.match(s):
        return True
    # Protect tab-delimited data/export header strings (e.g. "Name\t", "X_Index\tY_Index\t...")
    if "\t" in text and not text.startswith(" "):
        return True
    if target == "msdial-cli":
        # Skip short bare identifiers that are likely CLI command names or method.txt keys
        if re.match(r"^[a-z][a-z0-9_-]*$", s) and len(s) <= 20:
            return True
    return False


def extract_cs_spans(src: str, file_rel: str, target: str) -> List[SpanReplacement]:
    spans: List[SpanReplacement] = []
    tokens = scan_cs_strings(src)
    token_by_start = {t.start: t for t in tokens}
    skip_ranges = _get_method_ranges_to_skip(src, target)
    is_cli = target in ("msdial-cli", "msfinder-cli")

    used_token_starts: Set[int] = set()

    # 1. File dialog Filter assignments (only translate description parts before |)
    for tok in tokens:
        if _in_ranges(tok.start, skip_ranges):
            continue
        if "$" in tok.prefix:
            continue  # skip interpolated filter strings
        before = src[max(0, tok.start - 40) : tok.start]
        if _FILTER_ASSIGN_RE.search(before):
            parts = tok.decoded.split("|")
            if len(parts) >= 2:
                # Track decoded indices per part
                for idx in range(0, len(parts), 2):
                    desc = parts[idx]
                    if is_translatable_text(desc):
                        spans.append(
                            SpanReplacement(
                                start=tok.content_start,
                                end=tok.content_end,
                                raw_original=tok.decoded,
                                text=desc,
                                kind="cs_filter_part",
                                file_rel=file_rel,
                                context="Filter",
                                quote_style=tok.prefix,
                                meta={"token_start": tok.start, "token_end": tok.content_end, "part_index": idx, "num_parts": len(parts)},
                            )
                        )
                used_token_starts.add(tok.start)

    # 2. Safe property assignments: Title, Description, Label, Caption, Message, etc.
    for tok in tokens:
        if tok.start in used_token_starts or _in_ranges(tok.start, skip_ranges):
            continue
        if "$" in tok.prefix:
            continue  # skip interpolated strings to preserve {expr} safely
        before = src[max(0, tok.start - 60) : tok.start]
        m = _DIALOG_ASSIGN_RE.search(before)
        if m:
            prop = m.group(1)
            # For CLI, only allow Description/Title/Message/Label/Header
            if is_cli and prop not in {"Description", "Title", "Message", "Label", "Caption"}:
                continue
            # Avoid touching model/ViewModel Name/Header assignments used as dictionary keys or CSV headers
            if prop in {"Header", "Content", "Text"} and not is_cli:
                # Check if inside DataGrid / Export / Csv / Table context
                line_start = src.rfind("\n", 0, tok.start) + 1
                ctx_line = src[line_start : tok.start]
                if any(k in ctx_line for k in ["csv", "Csv", "tsv", "Tsv", "export", "Export", "sb.Append", "sw.Write"]):
                    continue
            if prop == "Label" and any(k in before for k in ["Data", "Series", "Axis"]):
                pass
            if is_translatable_text(tok.decoded):
                if is_cli and _is_cli_protected_token(tok.decoded, target):
                    continue
                spans.append(
                    SpanReplacement(
                        start=tok.content_start,
                        end=tok.content_end,
                        raw_original=tok.decoded,
                        text=tok.decoded,
                        kind="cs_string",
                        file_rel=file_rel,
                        context=f"assign:{prop}",
                        quote_style=tok.prefix,
                    )
                )
                used_token_starts.add(tok.start)

    # 3. Function call sites (MessageBox, Requests, Console, System.CommandLine)
    for m in _FIND_CALL_PAREN_RE.finditer(src):
        if _in_ranges(m.start(), skip_ranges):
            continue
        call_head = m.group(0).strip()
        is_console = call_head.startswith("Console.")
        is_cmdline = call_head.startswith("new Command") or call_head.startswith("new RootCommand") or call_head.startswith("new Option") or call_head.startswith("new Argument")
        if (is_console or is_cmdline) and not is_cli:
            continue
        open_idx = m.end() - 1
        close_idx = _find_matching_paren(src, open_idx)
        if close_idx == -1:
            continue
        args = _split_top_level_args(src, open_idx + 1, close_idx)
        for arg_i, (a_start, a_end) in enumerate(args):
            # For Command/Option/Argument, skip arg 0 (name / aliases)!
            if is_cmdline and arg_i == 0:
                continue
            # Also skip named arguments like name: or aliases:
            arg_txt = src[a_start:a_end].strip()
            if is_cmdline and re.match(r"^(?:name|aliases|alias)\s*:", arg_txt):
                continue
            # For SaveFileNameRequest/OpenFileRequest/SelectFolderRequest, only translate Title/Description or known string args
            for tok in tokens:
                if tok.start < a_start or tok.end > a_end:
                    continue
                if tok.start in used_token_starts:
                    continue
                if "$" in tok.prefix:
                    continue
                if _in_ranges(tok.start, skip_ranges):
                    continue
                # For Console calls in msfinder-cli, avoid translating format-like key:value output lines? Wait, check cleanly:
                if is_cli and _is_cli_protected_token(tok.decoded, target):
                    continue
                # Skip CLI command lines/examples that contain raw flags only
                if is_translatable_text(tok.decoded):
                    # Skip single-word error-free filter/extension args inside FileRequests
                    if any(k in call_head for k in ("SaveFileNameRequest", "OpenFileRequest")) and "|" in tok.decoded:
                        parts = tok.decoded.split("|")
                        if len(parts) >= 2:
                            for pidx in range(0, len(parts), 2):
                                desc = parts[pidx]
                                if is_translatable_text(desc):
                                    spans.append(
                                        SpanReplacement(
                                            start=tok.content_start,
                                            end=tok.content_end,
                                            raw_original=tok.decoded,
                                            text=desc,
                                            kind="cs_filter_part",
                                            file_rel=file_rel,
                                            context=call_head.split("(")[0].strip(),
                                            quote_style=tok.prefix,
                                            meta={"token_start": tok.start, "token_end": tok.content_end, "part_index": pidx, "num_parts": len(parts)},
                                        )
                                    )
                            used_token_starts.add(tok.start)
                            continue
                    spans.append(
                        SpanReplacement(
                            start=tok.content_start,
                            end=tok.content_end,
                            raw_original=tok.decoded,
                            text=tok.decoded,
                            kind="cs_string",
                            file_rel=file_rel,
                            context=call_head.split("(")[0].strip(),
                            quote_style=tok.prefix,
                        )
                    )
                    used_token_starts.add(tok.start)

    # 4. Special: msfinder-cli argsError / argsAnnotatorError multi-line verbatim string concat
    if target == "msfinder-cli" and file_rel.endswith("MainProcess.cs"):
        for fn in ("argsError", "argsAnnotatorError"):
            fm = re.search(rf"private\s+static\s+int\s+{fn}\s*\(\s*\)\s*\{{", src)
            if not fm:
                continue
            depth = 0
            fend = -1
            for j in range(fm.end() - 1, len(src)):
                if src[j] == "{":
                    depth += 1
                elif src[j] == "}":
                    depth -= 1
                    if depth == 0:
                        fend = j + 1
                        break
            if fend == -1:
                continue
            for tok in tokens:
                if tok.start < fm.end() or tok.end > fend or tok.start in used_token_starts:
                    continue
                if "$" in tok.prefix:
                    continue
                if is_translatable_text(tok.decoded):
                    spans.append(
                        SpanReplacement(
                            start=tok.content_start,
                            end=tok.content_end,
                            raw_original=tok.decoded,
                            text=tok.decoded,
                            kind="cs_string",
                            file_rel=file_rel,
                            context=f"fn:{fn}",
                            quote_style=tok.prefix,
                        )
                    )
                    used_token_starts.add(tok.start)

    # 5. Special: msdial-cli HelpWithNotesAction / custom notes in Program.cs
    if target == "msdial-cli" and file_rel.endswith("Program.cs"):
        for fm in re.finditer(r"class\s+HelpWithNotesAction\b", src):
            b = src.find("{", fm.end())
            if b == -1:
                continue
            depth = 0
            fend = -1
            for j in range(b, len(src)):
                if src[j] == "{":
                    depth += 1
                elif src[j] == "}":
                    depth -= 1
                    if depth == 0:
                        fend = j + 1
                        break
            if fend == -1:
                continue
            for tok in tokens:
                if tok.start < b or tok.end > fend or tok.start in used_token_starts:
                    continue
                if "$" in tok.prefix:
                    continue
                if is_translatable_text(tok.decoded):
                    spans.append(
                        SpanReplacement(
                            start=tok.content_start,
                            end=tok.content_end,
                            raw_original=tok.decoded,
                            text=tok.decoded,
                            kind="cs_string",
                            file_rel=file_rel,
                            context="HelpWithNotesAction",
                            quote_style=tok.prefix,
                        )
                    )
                    used_token_starts.add(tok.start)

    return spans


def scan_module(source_root: Path, target: str) -> List[SpanReplacement]:
    xaml_files, cs_files = iter_target_files(source_root, target)
    protected_combo = collect_compared_cs_literals(source_root, target) if xaml_files else set()
    all_spans: List[SpanReplacement] = []

    for p in xaml_files:
        rel = p.relative_to(source_root).as_posix()
        src, _ = read_text_preserve(p)
        try:
            ET.fromstring(src)
        except ET.ParseError:
            # Skip malformed XAML safely
            continue
        all_spans.extend(extract_xaml_spans(src, rel, protected_combo))

    for p in cs_files:
        rel = p.relative_to(source_root).as_posix()
        src, _ = read_text_preserve(p)
        all_spans.extend(extract_cs_spans(src, rel, target))

    return all_spans
