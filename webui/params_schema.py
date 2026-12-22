#!/usr/bin/env python3
"""Parameter schemas and lossless parsers for MS-DIAL method.txt and MSFINDER.INI."""

from __future__ import annotations

from typing import Dict, List, Tuple

# Chinese labels & control hints for MS-DIAL method.txt keys (case-insensitive match)
MSDIAL_SECTION_LABELS: Dict[str, str] = {
    "Data type": "数据类型与离子模式",
    "Data collection": "数据采集范围",
    "Peak detection": "峰检测参数",
    "Deconvolution": "解卷积参数",
    "MSP-based annotation": "MSP 质谱库注释",
    "LBM-based annotation": "LBM 脂质库注释",
    "TextDB-based annotation": "文本库注释",
    "Alignment": "峰对齐参数",
    "Mass recalibration": "质量重校准",
    "Retention time correction": "保留时间校正",
    "RT correction": "保留时间校正",
    "Export": "导出设置",
    "Isotope recognition": "同位素识别",
    "Molecular networking": "分子网络参数",
    "Lipidomics": "脂质组学设置",
    "Mobility": "离子淌度设置",
    "Other": "其他参数",
}

# key (lowercase) -> {label, type, options?, hint?}
MSDIAL_KEY_META: Dict[str, dict] = {
    "ms1 data type": {"label": "MS1 数据类型", "type": "select", "options": ["Centroid", "Profile"]},
    "ms2 data type": {"label": "MS2 数据类型", "type": "select", "options": ["Centroid", "Profile"]},
    "ion mode": {"label": "离子模式", "type": "select", "options": ["Positive", "Negative"]},
    "target omics": {"label": "目标组学", "type": "select", "options": ["Metabolomics", "Lipidomics"]},
    "collision type": {"label": "碰撞类型", "type": "select", "options": ["", "CID", "EAD", "OAD", "EID"]},
    "retention time begin": {"label": "保留时间起点 (min)", "type": "number"},
    "retention time end": {"label": "保留时间终点 (min)", "type": "number"},
    "ms1 mass range begin": {"label": "MS1 质量下限 (Da)", "type": "number"},
    "ms1 mass range end": {"label": "MS1 质量上限 (Da)", "type": "number"},
    "ms2 mass range begin": {"label": "MS2 质量下限 (Da)", "type": "number"},
    "ms2 mass range end": {"label": "MS2 质量上限 (Da)", "type": "number"},
    "ms1 tolerance for centroid": {"label": "MS1 质心容差 (Da)", "type": "number"},
    "ms2 tolerance for centroid": {"label": "MS2 质心容差 (Da)", "type": "number"},
    "number of threads": {"label": "总线程数", "type": "number"},
    "threads per file": {"label": "每文件线程数 (0=自动)", "type": "number"},
    "smoothing method": {
        "label": "平滑方法",
        "type": "select",
        "options": [
            "SimpleMovingAverage",
            "LinearWeightedMovingAverage",
            "SavitzkyGolayFilter",
            "BinomialFilter",
            "LowessFilter",
            "LoessFilter",
            "TimeBasedLinearWeightedMovingAverage",
        ],
    },
    "smoothing level": {"label": "平滑级别", "type": "number"},
    "minimum peak width": {"label": "最小峰宽", "type": "number"},
    "minimum peak height": {"label": "最小峰高", "type": "number"},
    "average peak width": {"label": "平均峰宽", "type": "number"},
    "mass slice width": {"label": "质量切片宽度 (Da)", "type": "number"},
    "remove tailing peak artifacts": {"label": "移除拖尾毛刺峰", "type": "bool"},
    "tailing peak cleanup strength": {"label": "拖尾清理强度", "type": "select", "options": ["Conservative", "Balanced", "Strong"]},
    "exclude mass list": {"label": "排除质量列表 (如 149:0.5; 207:0.5)", "type": "text"},
    "max charge number": {"label": "最大电荷数", "type": "number"},
    "searched adduct ions": {"label": "检索加合离子", "type": "text", "hint": "逗号分隔，如 [M+H]+,[M+Na]+,[M+NH4]+"},
    "sigma window value": {"label": "Sigma 窗口值", "type": "number"},
    "amplitude cut off": {"label": "振幅阈值", "type": "number"},
    "keep isotope range": {"label": "保留同位素范围", "type": "number"},
    "exclude after precursor": {"label": "排除母离子之后碎片", "type": "bool"},
    "keep original precursor isotopes": {"label": "保留原母离子同位素", "type": "bool"},
    "target ce": {"label": "目标碰撞能量 (CE)", "type": "number"},
    "ms/ms entropy cleanup": {"label": "启用 MS/MS 熵清理", "type": "bool"},
    "ms/ms maximum spectral entropy": {"label": "MS/MS 最大谱图熵", "type": "number"},
    "msp file path": {"label": "MSP 谱库文件路径", "type": "file"},
    "msp annotator settings file path": {"label": "MSP 注释设置表路径", "type": "file"},
    "lbm file path": {"label": "LBM 脂质库文件路径", "type": "file"},
    "text file path": {"label": "文本谱库文件路径", "type": "file"},
    "rt tolerance for msp-based annotation": {"label": "MSP 注释 RT 容差 (min)", "type": "number"},
    "ms1 tolerance for msp-based annotation": {"label": "MSP 注释 MS1 容差 (Da)", "type": "number"},
    "ms2 tolerance for msp-based annotation": {"label": "MSP 注释 MS2 容差 (Da)", "type": "number"},
    "together with alignment": {"label": "同时执行峰对齐", "type": "bool"},
    "retention time tolerance": {"label": "峰对齐 RT 容差 (min)", "type": "number"},
    "ms1 tolerance": {"label": "峰对齐 MS1 容差 (Da)", "type": "number"},
    "export as mztabm format": {"label": "导出 mzTab-M 格式", "type": "bool"},
    "export alignment matrix": {"label": "导出对齐矩阵", "type": "bool"},
    "only report top hit": {"label": "仅报告最佳命中", "type": "bool"},
    "gap filling by compulsion": {"label": "强制缺值填充", "type": "bool"},
    "peak count filter": {"label": "峰检出率过滤 (%)", "type": "number"},
    "qc at least filter": {"label": "QC 检出过滤", "type": "bool"},
    "remove features based on blank information": {"label": "基于空白过滤特征", "type": "bool"},
    "sample max / blank average": {"label": "样品最大值/空白均值阈值", "type": "number"},
    "sample average / blank average": {"label": "样品均值/空白均值阈值", "type": "number"},
    "is use identified only": {"label": "仅使用已鉴定特征", "type": "bool"},
    "auto rt correction": {"label": "启用自动 RT 校正", "type": "bool"},
    "automatic rt correction preview only": {"label": "仅预览自动 RT 校正", "type": "bool"},
    "retention time correction library": {"label": "RT 校正锚点库路径", "type": "file"},
}


def parse_msdial_method(text: str) -> Dict[str, object]:
    """Parse MS-DIAL Key: value method text into ordered sections preserving comments/unknown keys."""
    header_comments: List[str] = []
    sections: List[Dict[str, object]] = []
    current_section: Dict[str, object] | None = None
    pending_comments: List[str] = []
    seen_any_key = False

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            comment_body = line[1:].strip()
            if not seen_any_key:
                # Detect first real section header (matches known short section title)
                if comment_body in MSDIAL_SECTION_LABELS or (
                    len(comment_body) < 40 and not comment_body.endswith(".") and ":" not in comment_body and "|" not in comment_body
                ):
                    current_section = {
                        "name": comment_body,
                        "label": MSDIAL_SECTION_LABELS.get(comment_body, comment_body),
                        "fields": [],
                    }
                    sections.append(current_section)
                    pending_comments = []
                else:
                    header_comments.append(raw_line)
            else:
                if comment_body in MSDIAL_SECTION_LABELS or (
                    len(comment_body) < 40
                    and not comment_body.endswith(".")
                    and "|" not in comment_body
                    and not comment_body.startswith("0 ")
                    and not comment_body.startswith("A ")
                    and not comment_body.startswith("Comma-")
                    and not comment_body.startswith("Every ")
                    and not comment_body.startswith("m/z ")
                ):
                    current_section = {
                        "name": comment_body,
                        "label": MSDIAL_SECTION_LABELS.get(comment_body, comment_body),
                        "fields": [],
                    }
                    sections.append(current_section)
                    pending_comments = []
                else:
                    pending_comments.append(comment_body)
            continue

        if ":" in raw_line:
            seen_any_key = True
            key, val = raw_line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if current_section is None:
                current_section = {
                    "name": "General",
                    "label": "通用参数",
                    "fields": [],
                }
                sections.append(current_section)
            meta = MSDIAL_KEY_META.get(key.lower(), {})
            field_type = meta.get("type")
            if not field_type:
                if val.lower() in ("true", "false"):
                    field_type = "bool"
                else:
                    field_type = "text"
            hint = meta.get("hint") or (" ".join(pending_comments[-2:]) if pending_comments else "")
            current_section["fields"].append({
                "key": key,
                "value": val,
                "label": meta.get("label", key),
                "type": field_type,
                "options": meta.get("options", []),
                "hint": hint,
            })
            pending_comments = []

    return {
        "header": "\n".join(header_comments),
        "sections": sections,
        "raw": text,
    }


def serialize_msdial_method(data: Dict[str, object]) -> str:
    """Serialize structured MS-DIAL sections back into clean Key: value method.txt."""
    lines: List[str] = []
    header = str(data.get("header", "")).strip()
    if header:
        lines.extend(header.splitlines())
        lines.append("")
    for sec in data.get("sections", []):
        sec_name = sec.get("name", "General")
        fields = sec.get("fields", [])
        if not fields:
            continue
        lines.append(f"# {sec_name}")
        for f in fields:
            key = str(f.get("key", "")).strip()
            val = str(f.get("value", "")).strip()
            if key:
                lines.append(f"{key}: {val}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# MSFINDER.INI default schema
# ---------------------------------------------------------------------------

MSFINDER_SECTIONS: List[Dict[str, object]] = [
    {
        "name": "Formula finder parameters",
        "label": "分子式预测参数",
        "fields": [
            {"key": "LewisAndSeniorCheck", "label": "LEWIS / SENIOR 规则检查", "type": "bool", "default": "True"},
            {"key": "Ms1Tolerance", "label": "MS1 质量容差", "type": "number", "default": "0.005"},
            {"key": "IsotopicAbundanceTolerance", "label": "同位素丰度容差 (%)", "type": "number", "default": "20"},
            {"key": "MassToleranceType", "label": "质量容差类型", "type": "select", "options": ["Da", "Ppm"], "default": "Da"},
            {"key": "CommonRange", "label": "常规元素比范围 (99.7%)", "type": "bool", "default": "True"},
            {"key": "ExtendedRange", "label": "扩展元素比范围 (99.99%)", "type": "bool", "default": "False"},
            {"key": "ExtremeRange", "label": "无限制元素比范围", "type": "bool", "default": "False"},
            {"key": "ElementProbabilityCheck", "label": "元素概率检查", "type": "bool", "default": "True"},
            {"key": "Ocheck", "label": "包含 O 元素", "type": "bool", "default": "True"},
            {"key": "Ncheck", "label": "包含 N 元素", "type": "bool", "default": "True"},
            {"key": "Pcheck", "label": "包含 P 元素", "type": "bool", "default": "True"},
            {"key": "Scheck", "label": "包含 S 元素", "type": "bool", "default": "True"},
            {"key": "Fcheck", "label": "包含 F 元素", "type": "bool", "default": "False"},
            {"key": "ClCheck", "label": "包含 Cl 元素", "type": "bool", "default": "False"},
            {"key": "BrCheck", "label": "包含 Br 元素", "type": "bool", "default": "False"},
            {"key": "Icheck", "label": "包含 I 元素", "type": "bool", "default": "False"},
            {"key": "SiCheck", "label": "包含 Si 元素", "type": "bool", "default": "False"},
            {"key": "IsTmsMeoxDerivative", "label": "TMS-MEOX 衍生化合物 (GC-MS)", "type": "bool", "default": "False"},
            {"key": "MinimumTmsCount", "label": "最少 TMS 数量", "type": "number", "default": "1"},
            {"key": "MinimumMeoxCount", "label": "最少 MEOX 数量", "type": "number", "default": "0"},
            {"key": "CanExcuteMS1AdductSearch", "label": "启用 MS1 加合离子检索", "type": "bool", "default": "True"},
            {"key": "CanExcuteMS2AdductSearch", "label": "启用 MS2 加合离子检索", "type": "bool", "default": "False"},
            {"key": "MS1PositiveAdductIonList", "label": "MS1 正离子加合列表", "type": "text", "default": "[M+H]+"},
            {"key": "MS1NegativeAdductIonList", "label": "MS1 负离子加合列表", "type": "text", "default": "[M-H]-"},
            {"key": "MS2PositiveAdductIonList", "label": "MS2 正离子加合列表", "type": "text", "default": "[M+H]+"},
            {"key": "MS2NegativeAdductIonList", "label": "MS2 负离子加合列表", "type": "text", "default": "[M-H]-"},
            {"key": "FormulaMaximumReportNumber", "label": "最多报告分子式数", "type": "number", "default": "100"},
        ],
    },
    {
        "name": "Structure finder parameters",
        "label": "结构解析参数",
        "fields": [
            {"key": "TreeDepth", "label": "碎裂树深度", "type": "number", "default": "2"},
            {"key": "Ms2Tolerance", "label": "MS2 质量容差", "type": "number", "default": "0.01"},
            {"key": "RelativeAbundanceCutOff", "label": "相对丰度阈值 (%)", "type": "number", "default": "5"},
            {"key": "StructureMaximumReportNumber", "label": "最多报告结构数", "type": "number", "default": "100"},
            {"key": "IsUseEiFragmentDB", "label": "使用 EI 碎片数据库", "type": "bool", "default": "False"},
            {"key": "StructureScoreCutOff", "label": "结构得分阈值", "type": "number", "default": "0"},
        ],
    },
    {
        "name": "Data source",
        "label": "结构数据库来源",
        "fields": [
            {"key": "MinesNeverUse", "label": "MINEs：从不使用", "type": "bool", "default": "True"},
            {"key": "MinesOnlyUseForNecessary", "label": "MINEs：仅无匹配时使用", "type": "bool", "default": "False"},
            {"key": "MinesAllways", "label": "MINEs：始终使用", "type": "bool", "default": "False"},
            {"key": "PubChemNeverUse", "label": "PubChem 在线：从不使用", "type": "bool", "default": "False"},
            {"key": "PubChemOnlyUseForNecessary", "label": "PubChem 在线：仅无匹配时使用", "type": "bool", "default": "True"},
            {"key": "PubChemAllways", "label": "PubChem 在线：始终使用", "type": "bool", "default": "False"},
            {"key": "HMDB", "label": "HMDB (人体代谢组)", "type": "bool", "default": "True"},
            {"key": "YMDB", "label": "YMDB (酵母)", "type": "bool", "default": "True"},
            {"key": "PubChem", "label": "PubChem (生物分子)", "type": "bool", "default": "True"},
            {"key": "SMPDB", "label": "SMPDB (人体通路)", "type": "bool", "default": "True"},
            {"key": "UNPD", "label": "UNPD (天然产物)", "type": "bool", "default": "True"},
            {"key": "ChEBI", "label": "ChEBI (生物分子)", "type": "bool", "default": "True"},
            {"key": "PlantCyc", "label": "PlantCyc (植物)", "type": "bool", "default": "True"},
            {"key": "KNApSAcK", "label": "KNApSAcK (天然产物)", "type": "bool", "default": "True"},
            {"key": "BMDB", "label": "BMDB (牛代谢组)", "type": "bool", "default": "True"},
            {"key": "FooDB", "label": "FooDB (食物)", "type": "bool", "default": "True"},
            {"key": "ECMDB", "label": "ECMDB (大肠杆菌)", "type": "bool", "default": "True"},
            {"key": "DrugBank", "label": "DrugBank (药物)", "type": "bool", "default": "True"},
            {"key": "T3DB", "label": "T3DB (毒素)", "type": "bool", "default": "True"},
            {"key": "STOFF", "label": "STOFF (环境物质)", "type": "bool", "default": "True"},
            {"key": "NANPDB", "label": "NANPDB (天然产物)", "type": "bool", "default": "True"},
            {"key": "LipidMAPS", "label": "LIPID MAPS (脂质)", "type": "bool", "default": "True"},
            {"key": "Urine", "label": "Urine (人体尿液)", "type": "bool", "default": "True"},
            {"key": "Saliva", "label": "Saliva (人体唾液)", "type": "bool", "default": "True"},
            {"key": "Feces", "label": "Feces (人体粪便)", "type": "bool", "default": "True"},
            {"key": "Serum", "label": "Serum (人体血清)", "type": "bool", "default": "True"},
            {"key": "Csf", "label": "CSF (人体脑脊液)", "type": "bool", "default": "True"},
            {"key": "BLEXP", "label": "BLEXP (血液暴露组)", "type": "bool", "default": "True"},
            {"key": "NPA", "label": "NPA (天然产物图谱)", "type": "bool", "default": "True"},
            {"key": "COCONUT", "label": "COCONUT (天然产物)", "type": "bool", "default": "True"},
            {"key": "IsUserDefinedDB", "label": "启用用户自定义结构库", "type": "bool", "default": "False"},
            {"key": "UserDefinedDbFilePath", "label": "用户自定义结构库路径", "type": "file", "default": ""},
        ],
    },
    {
        "name": "Spectral database search",
        "label": "质谱库检索设置",
        "fields": [
            {"key": "IsRunSpectralDbSearch", "label": "运行质谱数据库检索", "type": "bool", "default": "True"},
            {"key": "IsRunInSilicoFragmenterSearch", "label": "运行理论碎裂检索", "type": "bool", "default": "True"},
            {"key": "IsPrecursorOrientedSearch", "label": "面向母离子检索", "type": "bool", "default": "True"},
            {"key": "IsUseInternalExperimentalSpectralDb", "label": "使用内置实验谱库 (MassBank/GNPS)", "type": "bool", "default": "True"},
            {"key": "IsUseInSilicoSpectralDbForLipids", "label": "使用脂质理论 MS/MS 谱库", "type": "bool", "default": "False"},
            {"key": "IsUseUserDefinedSpectralDb", "label": "使用用户自定义 MSP 谱库", "type": "bool", "default": "False"},
            {"key": "UserDefinedSpectralDbFilePath", "label": "自定义 MSP 谱库路径", "type": "file", "default": ""},
            {"key": "MassRangeMin", "label": "质量范围下限", "type": "number", "default": "0"},
            {"key": "MassRangeMax", "label": "质量范围上限", "type": "number", "default": "2000"},
            {"key": "ScoreCutOffForSpectralMatch", "label": "谱图匹配得分阈值 (%)", "type": "number", "default": "80"},
        ],
    },
    {
        "name": "Retention time & CCS",
        "label": "保留时间 (RT) 与 CCS",
        "fields": [
            {"key": "IsUsePredictedRtForStructureElucidation", "label": "结构解析使用预测 RT", "type": "bool", "default": "False"},
            {"key": "IsUseRtForFilteringCandidates", "label": "使用 RT 排除候选物", "type": "bool", "default": "False"},
            {"key": "RtToleranceForStructureElucidation", "label": "结构解析 RT 容差 (min)", "type": "number", "default": "2.5"},
            {"key": "IsUseExperimentalRtForSpectralSearching", "label": "谱库检索使用实验 RT", "type": "bool", "default": "False"},
            {"key": "RtToleranceForSpectralSearching", "label": "谱库检索 RT 容差 (min)", "type": "number", "default": "0.5"},
            {"key": "IsUsePredictedCcsForStructureElucidation", "label": "结构解析使用预测 CCS", "type": "bool", "default": "False"},
            {"key": "CcsToleranceForStructureElucidation", "label": "结构解析 CCS 容差", "type": "number", "default": "10"},
            {"key": "IsUseExperimentalCcsForSpectralSearching", "label": "谱库检索使用实验 CCS", "type": "bool", "default": "False"},
            {"key": "CcsToleranceForSpectralSearching", "label": "谱库检索 CCS 容差", "type": "number", "default": "10"},
        ],
    },
    {
        "name": "Batch job & Time out",
        "label": "批处理流程与超时",
        "fields": [
            {"key": "AllProcess", "label": "运行完整流程 (分子式+结构)", "type": "bool", "default": "True"},
            {"key": "FormulaFinder", "label": "仅运行分子式预测", "type": "bool", "default": "False"},
            {"key": "StructureFinder", "label": "仅运行结构解析", "type": "bool", "default": "False"},
            {"key": "TryTopNMolecularFormulaSearch", "label": "取前 N 个分子式进行结构解析", "type": "number", "default": "5"},
            {"key": "FormulaPredictionTimeOut", "label": "分子式预测超时 (-1=无限)", "type": "number", "default": "-1"},
            {"key": "StructurePredictionTimeOut", "label": "结构解析超时 (-1=无限)", "type": "number", "default": "-1"},
        ],
    },
]


def default_msfinder_ini_dict() -> Dict[str, object]:
    sections = []
    for sec in MSFINDER_SECTIONS:
        sections.append({
            "name": sec["name"],
            "label": sec["label"],
            "fields": [
                {
                    "key": f["key"],
                    "label": f["label"],
                    "type": f["type"],
                    "options": f.get("options", []),
                    "value": f["default"],
                    "hint": f.get("hint", ""),
                }
                for f in sec["fields"]
            ],
        })
    raw = serialize_msfinder_ini({"sections": sections})
    return {"sections": sections, "raw": raw}


def parse_msfinder_ini(text: str) -> Dict[str, object]:
    """Parse MSFINDER.INI into structured sections, preserving unknown keys."""
    kv: Dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(";") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        kv[k.strip()] = v.strip()

    known_keys = set()
    sections = []
    for sec in MSFINDER_SECTIONS:
        fields = []
        for f in sec["fields"]:
            k = f["key"]
            known_keys.add(k)
            val = kv.get(k, f["default"])
            fields.append({
                "key": k,
                "label": f["label"],
                "type": f["type"],
                "options": f.get("options", []),
                "value": val,
                "hint": f.get("hint", ""),
            })
        sections.append({"name": sec["name"], "label": sec["label"], "fields": fields})

    extras = [(k, v) for k, v in kv.items() if k not in known_keys]
    if extras:
        sections.append({
            "name": "Extra",
            "label": "其他高级参数",
            "fields": [
                {"key": k, "label": k, "type": "text", "options": [], "value": v, "hint": ""}
                for k, v in extras
            ],
        })

    return {"sections": sections, "raw": text}


def serialize_msfinder_ini(data: Dict[str, object]) -> str:
    lines: List[str] = []
    for sec in data.get("sections", []):
        lines.append(f"#{sec['name']}")
        for f in sec.get("fields", []):
            k = str(f.get("key", "")).strip()
            v = str(f.get("value", "")).strip()
            if k:
                lines.append(f"{k}={v}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
