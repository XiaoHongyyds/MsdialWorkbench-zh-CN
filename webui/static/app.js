/* MS-DIAL 5 & MS-FINDER Lightweight Web-to-CLI Console */

const state = {
  activeCmd: "overview",
  config: null,
  activeJobId: null,
  evtSource: null,
  msdialParamMode: "form",
  msfinderParamMode: "form",
  msdialMethod: { path: "", ionmode: "Positive", raw: "", parsed: null },
  msfinderIni: { path: "", raw: "", parsed: null },
  forms: {
    lcms: { input: "", output: "", method: "", acquisitiontype: "DDA", project: true, target: "" },
    gcms: { input: "", output: "", method: "", project: true },
    lcimms: { input: "", output: "", method: "", acquisitiontype: "DDA", project: true, target: "" },
    imms: { input: "", output: "", method: "", acquisitiontype: "DDA", project: true, target: "" },
    dims: { input: "", output: "", method: "", acquisitiontype: "DDA", project: true },
    msn: { input: "", output: "", method: "", targetFile: "", spectrum: "", ionmode: "Positive", format: "v1", all_edge: false, overwrite: false, alignment: false, all_pairs: false, kernels: "", redact_identity: "none", threads: "1" },
    normalize: { input: "", standards: "", output: "", unit: "NormalizedByInternalStandardPeakHeight", alignment: "0", apply_dilution: false, allow_unresolved: false, allow_mismatched: false, peak_ids_only: false },
    eic_raw: { input: "", output: "", target: "", acquisitiontype: "DDA" },
    eic_project: { input: "", output: "", format: "json" },
    rtcorrection: { input: "", library: "", output: "", method: "", selection: "", ionmode: "Positive", acquisitiontype: "DDA" },
    imagegen: { input: "" },
    mf_predict: { input: "", output: "", method: "" },
    mf_mssearch: { input: "", output: "", method: "" },
    mf_annotate: { input: "", method: "" },
    mf_generate: { input: "", output: "" },
  },
};

const CMD_DEFS = {
  lcms: {
    tool: "msdial", title: "LC-MS 数据处理 (lcms)", desc: "对液质原始数据目录或 analysis-files CSV 执行峰检测、解卷积、注释与峰对齐。",
    hasMethod: true, methodMode: "lcms",
    fields: [
      { key: "input", label: "输入目录或 CSV 文件 (-i)", type: "any", required: true, hint: "含 mzML/ABF/CDF 的目录，或含 acquisition_type 列的 CSV" },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true, hint: "建议纯英文路径" },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true, hint: "method.txt 或 .mdparameter，可在下方编辑并保存" },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["", "DDA", "SWATH", "AIF"], hint: "输入为目录时必选；输入为 CSV 时留空" },
      { key: "target", label: "靶向 m/z (-t，可选)", type: "text", hint: "仅检测单个 m/z 时填写" },
      { key: "project", label: "生成 .mdproject 项目文件 (-p)", type: "bool" },
    ],
  },
  gcms: {
    tool: "msdial", title: "GC-MS 数据处理 (gcms)", desc: "对气质原始数据执行峰提取、解卷积与谱库匹配。",
    hasMethod: true, methodMode: "gcms",
    fields: [
      { key: "input", label: "输入目录或 CSV 文件 (-i)", type: "any", required: true },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true },
      { key: "project", label: "生成 .mdproject 项目文件 (-p)", type: "bool" },
    ],
  },
  lcimms: {
    tool: "msdial", title: "LC-IM-MS 数据处理 (lcimms)", desc: "处理液相-离子淌度-质谱联用数据。",
    hasMethod: true, methodMode: "lcimms",
    fields: [
      { key: "input", label: "输入目录或 CSV 文件 (-i)", type: "any", required: true },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["", "DDA", "SWATH", "AIF"] },
      { key: "target", label: "靶向 m/z (-t，可选)", type: "text" },
      { key: "project", label: "生成 .mdproject 项目文件 (-p)", type: "bool" },
    ],
  },
  imms: {
    tool: "msdial", title: "IM-MS 数据处理 (imms)", desc: "处理离子淌度质谱数据。",
    hasMethod: true, methodMode: "imms",
    fields: [
      { key: "input", label: "输入目录或 CSV 文件 (-i)", type: "any", required: true },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["", "DDA", "SWATH", "AIF"] },
      { key: "target", label: "靶向 m/z (-t，可选)", type: "text" },
      { key: "project", label: "生成 .mdproject 项目文件 (-p)", type: "bool" },
    ],
  },
  dims: {
    tool: "msdial", title: "DI-MS 数据处理 (dims)", desc: "处理直接进样质谱数据。",
    hasMethod: true, methodMode: "dims",
    fields: [
      { key: "input", label: "输入目录或 CSV 文件 (-i)", type: "any", required: true },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["", "DDA", "SWATH", "AIF"] },
      { key: "project", label: "生成 .mdproject 项目文件 (-p)", type: "bool" },
    ],
  },
  msn: {
    tool: "msdial", title: "分子网络 (msn)", desc: "基于 MSP、.mddata、.pai2 或 .arf2 构建分子质谱相似性网络。",
    fields: [
      { key: "input", label: "输入文件或文件夹 (-i)", type: "any", required: true },
      { key: "output", label: "输出文件或目录 (-o)", type: "any", required: true },
      { key: "method", label: "方法文件 (-m)", type: "file", required: true },
      { key: "ionmode", label: "离子模式 (-ionmode)", type: "select", options: ["Positive", "Negative"] },
      { key: "format", label: "输出格式 (--format)", type: "select", options: ["v1", "v2"] },
      { key: "targetFile", label: "目标 MSP 谱库 (-t，可选)", type: "file" },
      { key: "spectrum", label: "关联 .dcl 谱图 (-s，可选)", type: "file" },
      { key: "kernels", label: "相似度核函数 (v2 --kernels)", type: "text", hint: "如 ModifiedCosine,Bonanza" },
      { key: "redact_identity", label: "脱敏字段 (v2 --redact-identity)", type: "select", options: ["none", "query", "target", "both"] },
      { key: "threads", label: "并行线程数 (v2 --threads)", type: "number" },
      { key: "alignment", label: "使用项目峰对齐结果 (--alignment)", type: "bool" },
      { key: "all_edge", label: "导出全部边 (-a)", type: "bool" },
      { key: "all_pairs", label: "写入全部峰对 (v2 --all-pairs)", type: "bool" },
      { key: "overwrite", label: "覆盖已有输出 (-overwrite)", type: "bool" },
    ],
  },
  normalize: {
    tool: "msdial", title: "内标归一化 (normalize)", desc: "使用内标表对 .mdproject 峰对齐结果执行归一化并导出矩阵。",
    fields: [
      { key: "input", label: "MS-DIAL 项目文件 (-i)", type: "file", required: true },
      { key: "standards", label: "内标表文件 (-s)", type: "file", required: true },
      { key: "output", label: "输出目录 (-o)", type: "dir", required: true },
      {
        key: "unit", label: "丰度单位 (-u)", type: "select",
        options: [
          "NormalizedByInternalStandardPeakHeight", "NormalizedByMaxPeakOnNamedPeaks",
          "NormalizedByMaxPeakOnTIC", "NormalizedByQcPeakHeight", "Area", "Height",
          "Intensity", "pmol_per_microL_plasma", "nmol_per_microL_plasma",
          "fmol_per_microL_plasma", "pmol_per_mg_tissue", "nmol_per_mg_tissue", "ng", "pg",
        ],
      },
      { key: "alignment", label: "对齐结果索引 (--alignment)", type: "number" },
      { key: "apply_dilution", label: "乘以稀释倍数 (-d)", type: "bool" },
      { key: "allow_unresolved", label: "允许未解析内标继续", type: "bool" },
      { key: "allow_mismatched", label: "允许 PeakID 不一致继续", type: "bool" },
      { key: "peak_ids_only", label: "仅按 PeakID 匹配", type: "bool" },
    ],
  },
  eic_raw: {
    tool: "msdial", title: "EIC 提取 - 原始数据 (eic raw)", desc: "从单个原始数据文件中提取目标 m/z 的 EIC。",
    fields: [
      { key: "input", label: "原始数据文件 (-i)", type: "file", required: true },
      { key: "output", label: "输出 CSV 文件 (-o)", type: "file", required: true },
      { key: "target", label: "目标 m/z 与容差 (-target)", type: "text", required: true, hint: "例如 180.063 0.01" },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["DDA", "SWATH", "AIF", "None"] },
    ],
  },
  eic_project: {
    tool: "msdial", title: "EIC 提取 - 项目文件 (eic project)", desc: "从 MS-DIAL .mdproject 项目中导出 EIC。",
    fields: [
      { key: "input", label: "项目文件 (-i)", type: "file", required: true },
      { key: "output", label: "输出文件 (-o)", type: "file", required: true },
      { key: "format", label: "输出格式 (--format)", type: "select", options: ["json", "csv"] },
    ],
  },
  rtcorrection: {
    tool: "msdial", title: "保留时间校正 (rtcorrection)", desc: "基于锚点库提取锚点 EIC 并准备保留时间校正曲线。",
    fields: [
      { key: "input", label: "原始数据目录/文件 (-i)", type: "any", required: true },
      { key: "library", label: "RT 锚点文本库 (--library)", type: "file", required: true },
      { key: "output", label: "输出 CSV 文件 (-o)", type: "file", required: true },
      { key: "method", label: "可选 LC-MS 参数文件 (-m)", type: "file" },
      { key: "selection", label: "可选已审核锚点 TSV (--selection)", type: "file" },
      { key: "ionmode", label: "离子模式 (--ionmode)", type: "select", options: ["Positive", "Negative", "Both"] },
      { key: "acquisitiontype", label: "采集模式 (--acquisitiontype)", type: "select", options: ["DDA", "SWATH", "AIF", "None"] },
    ],
  },
  imagegen: {
    tool: "msdial", title: "成像输出 (imagegen)", desc: "从包含成像分析结果的 MS-DIAL 项目生成成像输出。",
    fields: [
      { key: "input", label: "MS-DIAL 项目文件 (-i)", type: "file", required: true },
    ],
  },
  mf_predict: {
    tool: "msfinder", title: "MS-FINDER 分子式与结构预测 (predict)", desc: "对 MAT/MSP 查询目录执行分子式预测与理论碎裂结构解析。",
    hasIni: true,
    fields: [
      { key: "input", label: "MAT/MSP 查询目录或列表文件 (-i)", type: "any", required: true },
      { key: "output", label: "结果输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "MSFINDER.INI 参数文件 (-m)", type: "file", required: true },
    ],
  },
  mf_mssearch: {
    tool: "msfinder", title: "MS-FINDER 质谱库检索 (mssearch)", desc: "对 MAT/MSP 查询文件执行谱库检索。",
    hasIni: true,
    fields: [
      { key: "input", label: "MAT/MSP 查询目录或列表文件 (-i)", type: "any", required: true },
      { key: "output", label: "结果输出目录 (-o)", type: "dir", required: true },
      { key: "method", label: "MSFINDER.INI 参数文件 (-m)", type: "file", required: true },
    ],
  },
  mf_annotate: {
    tool: "msfinder", title: "MS-FINDER 碎片注释 (annotate)", desc: "对已含分子式与 SMILES 的 MAT/MSP 记录执行碎片离子注释。",
    hasIni: true,
    fields: [
      { key: "input", label: "MAT/MSP 输入目录或列表文件 (-i)", type: "any", required: true },
      { key: "method", label: "MSFINDER.INI 参数文件 (-m)", type: "file", required: true },
    ],
  },
  mf_generate: {
    tool: "msfinder", title: "MS-FINDER 生成理论碎片 (generate)", desc: "输入每行一个 SMILES 的文本文件，输出理论碎片结果。",
    fields: [
      { key: "input", label: "SMILES 文本文件 (-i)", type: "file", required: true },
      { key: "output", label: "输出文件路径 (-o)", type: "file", required: true },
    ],
  },
};

function shQuote(s) {
  if (s === "") return "''";
  if (/^[A-Za-z0-9_./:=+\-]+$/.test(s)) return s;
  return "'" + String(s).replace(/'/g, "'\\''") + "'";
}

function buildCommandArgs(cmd) {
  const f = state.forms[cmd] || {};
  const args = [];
  const pushOpt = (flag, val) => {
    if (val !== undefined && val !== null && String(val).trim() !== "") {
      args.push(flag, String(val).trim());
    }
  };
  if (["lcms", "gcms", "lcimms", "imms", "dims"].includes(cmd)) {
    args.push(cmd);
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    pushOpt("-m", f.method);
    if (f.project) args.push("-p");
    if (cmd !== "gcms") pushOpt("--acquisitiontype", f.acquisitiontype);
    if (["lcms", "lcimms", "imms"].includes(cmd)) pushOpt("-t", f.target);
  } else if (cmd === "msn") {
    args.push("msn");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    pushOpt("-m", f.method);
    pushOpt("-t", f.targetFile);
    pushOpt("-s", f.spectrum);
    pushOpt("-ionmode", f.ionmode);
    pushOpt("--format", f.format);
    if (f.alignment) args.push("--alignment");
    if (f.all_edge) args.push("-a");
    if (f.overwrite) args.push("-overwrite");
    if (f.format === "v2") {
      if (f.all_pairs) args.push("--all-pairs");
      pushOpt("--kernels", f.kernels);
      pushOpt("--redact-identity", f.redact_identity);
      pushOpt("--threads", f.threads);
    }
  } else if (cmd === "normalize") {
    args.push("normalize");
    pushOpt("-i", f.input);
    pushOpt("-s", f.standards);
    pushOpt("-o", f.output);
    pushOpt("-u", f.unit);
    pushOpt("--alignment", f.alignment);
    if (f.apply_dilution) args.push("-d");
    if (f.allow_unresolved) args.push("--allow-unresolved-standards");
    if (f.allow_mismatched) args.push("--allow-mismatched-peak-ids");
    if (f.peak_ids_only) args.push("--peak-ids-only");
  } else if (cmd === "eic_raw") {
    args.push("eic", "raw");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    if (f.target && f.target.trim()) args.push("-target", ...f.target.trim().split(/\s+/));
    pushOpt("--acquisitiontype", f.acquisitiontype);
  } else if (cmd === "eic_project") {
    args.push("eic", "project");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    pushOpt("--format", f.format);
  } else if (cmd === "rtcorrection") {
    args.push("rtcorrection");
    pushOpt("-i", f.input);
    pushOpt("--library", f.library);
    pushOpt("-o", f.output);
    pushOpt("-m", f.method);
    pushOpt("--selection", f.selection);
    pushOpt("--ionmode", f.ionmode);
    pushOpt("--acquisitiontype", f.acquisitiontype);
  } else if (cmd === "imagegen") {
    args.push("imagegen");
    pushOpt("-i", f.input);
  } else if (cmd === "mf_predict") {
    args.push("predict");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    pushOpt("-m", f.method);
  } else if (cmd === "mf_mssearch") {
    args.push("mssearch");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
    pushOpt("-m", f.method);
  } else if (cmd === "mf_annotate") {
    args.push("annotate");
    pushOpt("-i", f.input);
    pushOpt("-m", f.method);
  } else if (cmd === "mf_generate") {
    args.push("generate");
    pushOpt("-i", f.input);
    pushOpt("-o", f.output);
  }
  return args;
}

function getBinForCmd(cmd) {
  const def = CMD_DEFS[cmd];
  if (!def || !state.config) return "";
  return def.tool === "msdial" ? state.config.msdial_bin : state.config.msfinder_bin;
}

function buildCommandString(cmd) {
  const bin = getBinForCmd(cmd);
  const args = buildCommandArgs(cmd);
  return [bin, ...args].map(shQuote).join(" ");
}

function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, 2800);
}

function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function updateTopbarEnv() {
  const c = state.config || {};
  const el = document.getElementById("topbarEnv");
  if (!el) return;
  el.textContent = `MSDIALCUI: ${c.msdial_ok ? "OK" : "ERR"} · MsfinderConsoleApp: ${c.msfinder_ok ? "OK" : "ERR"}`;
}

function updateCmdBar() {
  const cmdBar = document.getElementById("cmdBar");
  const def = CMD_DEFS[state.activeCmd];
  if (!def) {
    cmdBar.hidden = true;
    return;
  }
  cmdBar.hidden = false;
  document.getElementById("cmdPreview").textContent = buildCommandString(state.activeCmd);
  document.getElementById("btnValidate").hidden = !def.hasMethod;
}

async function apiJson(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

async function copyTextSafe(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return true;
  }
  // Fallback for HTTP SSH-forwarded origins (e.g. http://127.0.0.1:8765 over remote tunnel)
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.left = "-9999px";
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  const ok = document.execCommand("copy");
  document.body.removeChild(ta);
  return ok;
}

// ---------------------------------------------------------------------------
// Overview View
// ---------------------------------------------------------------------------

function renderOverview() {
  const c = state.config || {};
  const mounts = c.quick_paths || [];
  const unmounted = c.unmounted_partitions || [];

  const mountRows = mounts.map((m) => `
    <tr>
      <td class="mono">${escapeHtml(m.kind.toUpperCase())}</td>
      <td>${escapeHtml(m.label)}</td>
      <td class="mono">${escapeHtml(m.path)}</td>
      <td class="mono">${escapeHtml(m.fstype || "-")}</td>
      <td class="mono">${escapeHtml(m.size || "-")}</td>
    </tr>
  `).join("");

  const unmountedBlock = unmounted.length ? `
    <div style="margin-top:16px">
      <h3>检测到未挂载的本地分区（只读提示）</h3>
      <table class="data-table">
        <thead><tr><th>设备</th><th>卷标</th><th>容量</th><th>文件系统</th></tr></thead>
        <tbody>
          ${unmounted.map((u) => `<tr><td class="mono">${escapeHtml(u.name)}</td><td>${escapeHtml(u.label)}</td><td class="mono">${escapeHtml(u.size)}</td><td class="mono">${escapeHtml(u.fstype)}</td></tr>`).join("")}
        </tbody>
      </table>
      <div class="hint" style="margin-top:6px">如需访问以上分区，请在系统文件管理器中点击挂载（或命令行 mount），然后点击「刷新环境与磁盘」。</div>
    </div>
  ` : "";

  document.getElementById("viewContainer").innerHTML = `
    <div class="card">
      <div class="card-header-line">
        <h2>环境与磁盘概览</h2>
        <button class="btn btn-sm" id="btnRefreshEnv">刷新环境与磁盘</button>
      </div>
      <p class="card-desc">本界面将表单操作 1:1 转换为等效的 <code>MSDIALCUI</code> / <code>MsfinderConsoleApp</code> 命令。可一键复制命令、导出 <code>.sh</code> 脚本，或直接下发到本机执行。</p>

      <div class="status-grid">
        <div class="status-card">
          <div><strong>MS-DIAL 5 CLI (MSDIALCUI)</strong></div>
          <div class="${c.msdial_ok ? "status-ok" : "status-err"}">${c.msdial_ok ? "[OK] 可执行" : "[ERROR] 未找到或不可执行"}</div>
          <div class="muted mono" style="margin-top:4px">${escapeHtml(c.msdial_version || "")}</div>
        </div>
        <div class="status-card">
          <div><strong>MS-FINDER CLI (MsfinderConsoleApp)</strong></div>
          <div class="${c.msfinder_ok ? "status-ok" : "status-err"}">${c.msfinder_ok ? "[OK] 可执行" : "[ERROR] 未找到或不可执行"}</div>
          <div class="muted mono" style="margin-top:4px">Resources 数据库文件: ${c.msfinder_db_count || 0} 个</div>
        </div>
      </div>

      <div class="form-grid">
        <div class="form-row full">
          <label>MSDIALCUI 路径</label>
          <div class="input-group">
            <input class="input mono" id="cfgMsdial" value="${escapeHtml(c.msdial_bin || "")}">
            <button class="btn" id="btnBrowseMsdial" type="button">浏览</button>
          </div>
        </div>
        <div class="form-row full">
          <label>MsfinderConsoleApp 路径</label>
          <div class="input-group">
            <input class="input mono" id="cfgMsfinder" value="${escapeHtml(c.msfinder_bin || "")}">
            <button class="btn" id="btnBrowseMsfinder" type="button">浏览</button>
          </div>
        </div>
      </div>
      <div style="margin-top:14px">
        <button class="btn btn-primary" id="btnSaveCfg" type="button">保存路径并重新检测</button>
      </div>

      <div style="margin-top:20px">
        <h3>已挂载磁盘与 NAS 共享</h3>
        <table class="data-table">
          <thead><tr><th>类型</th><th>名称</th><th>挂载路径</th><th>文件系统</th><th>容量</th></tr></thead>
          <tbody>${mountRows || '<tr><td colspan="5" class="muted">未检测到挂载项</td></tr>'}</tbody>
        </table>
      </div>
      ${unmountedBlock}

      <div class="warn-box">
        <strong>提示：</strong>MS-DIAL / MS-FINDER 底层质谱解析组件对数据路径中的中文或全角字符较为敏感，实际处理质谱数据时建议把原始数据、方法文件和输出目录放在纯英文路径下。
      </div>
    </div>
  `;

  document.getElementById("btnRefreshEnv").onclick = async () => {
    try {
      state.config = await apiJson("/api/config");
      updateTopbarEnv();
      renderOverview();
      toast("环境与磁盘信息已刷新");
    } catch (e) {
      toast("刷新失败: " + e.message);
    }
  };
  document.getElementById("btnBrowseMsdial").onclick = () => openFsPicker("file", c.msdial_bin, (p) => { document.getElementById("cfgMsdial").value = p; });
  document.getElementById("btnBrowseMsfinder").onclick = () => openFsPicker("file", c.msfinder_bin, (p) => { document.getElementById("cfgMsfinder").value = p; });
  document.getElementById("btnSaveCfg").onclick = async () => {
    try {
      state.config = await apiJson("/api/config", {
        method: "POST",
        body: JSON.stringify({
          msdial_bin: document.getElementById("cfgMsdial").value,
          msfinder_bin: document.getElementById("cfgMsfinder").value,
        }),
      });
      updateTopbarEnv();
      toast("已保存并完成检测");
      renderOverview();
    } catch (e) {
      toast("保存失败: " + e.message);
    }
  };
}

// ---------------------------------------------------------------------------
// Command Form Views
// ---------------------------------------------------------------------------

function renderFormView(cmd) {
  const def = CMD_DEFS[cmd];
  const fState = state.forms[cmd];
  const fieldsHtml = def.fields.map((fd) => {
    const val = fState[fd.key];
    const reqMark = fd.required ? '<span class="req">*</span>' : "";
    const hintHtml = fd.hint ? `<div class="hint">${escapeHtml(fd.hint)}</div>` : "";
    if (fd.type === "bool") {
      return `
        <div class="form-row">
          <label>&nbsp;</label>
          <div class="checkbox-row">
            <input type="checkbox" id="fld_${fd.key}" data-fkey="${fd.key}" ${val ? "checked" : ""}>
            <label for="fld_${fd.key}" style="font-weight:500">${escapeHtml(fd.label)}</label>
          </div>
          ${hintHtml}
        </div>`;
    }
    if (fd.type === "select") {
      const opts = fd.options.map((o) => `<option value="${escapeHtml(o)}" ${String(val) === String(o) ? "selected" : ""}>${o === "" ? "(留空)" : escapeHtml(o)}</option>`).join("");
      return `
        <div class="form-row">
          <label>${escapeHtml(fd.label)}${reqMark}</label>
          <select id="fld_${fd.key}" data-fkey="${fd.key}">${opts}</select>
          ${hintHtml}
        </div>`;
    }
    if (fd.type === "file" || fd.type === "dir" || fd.type === "any") {
      return `
        <div class="form-row full">
          <label>${escapeHtml(fd.label)}${reqMark}</label>
          <div class="input-group">
            <input class="input mono" id="fld_${fd.key}" data-fkey="${fd.key}" value="${escapeHtml(val || "")}" placeholder="点击右侧浏览或直接输入绝对路径">
            <button class="btn" type="button" data-browse="${fd.key}" data-bmode="${fd.type}">浏览</button>
          </div>
          ${hintHtml}
        </div>`;
    }
    return `
      <div class="form-row">
        <label>${escapeHtml(fd.label)}${reqMark}</label>
        <input class="input mono" type="text" id="fld_${fd.key}" data-fkey="${fd.key}" value="${escapeHtml(val || "")}">
        ${hintHtml}
      </div>`;
  }).join("");

  let extraCard = "";
  if (def.hasMethod) extraCard = renderMsdialMethodCard(def.methodMode);
  else if (def.hasIni) extraCard = renderMsfinderIniCard();

  const container = document.getElementById("viewContainer");
  container.innerHTML = `
    <div class="card">
      <div class="card-header-line">
        <h2>${escapeHtml(def.title)}</h2>
      </div>
      <p class="card-desc">${escapeHtml(def.desc)}</p>
      <div class="form-grid">${fieldsHtml}</div>
    </div>
    ${extraCard}
  `;

  container.querySelectorAll("[data-fkey]").forEach((el) => {
    const key = el.dataset.fkey;
    const handler = () => {
      fState[key] = el.type === "checkbox" ? el.checked : el.value;
      updateCmdBar();
      if (key === "format" && cmd === "msn") renderFormView(cmd);
    };
    el.addEventListener("input", handler);
    el.addEventListener("change", handler);
  });
  container.querySelectorAll("[data-browse]").forEach((btn) => {
    btn.onclick = () => {
      const key = btn.dataset.browse;
      const mode = btn.dataset.bmode;
      openFsPicker(mode, fState[key], (picked) => {
        fState[key] = picked;
        if (key === "method" && def.hasMethod) state.msdialMethod.path = picked;
        if (key === "method" && def.hasIni) state.msfinderIni.path = picked;
        renderFormView(cmd);
        updateCmdBar();
      });
    };
  });

  if (def.hasMethod) bindMsdialMethodCard(def.methodMode, cmd);
  if (def.hasIni) bindMsfinderIniCard(cmd);
  updateCmdBar();
}

function renderParamField(secIdx, fIdx, f, prefix) {
  const id = `${prefix}_${secIdx}_${fIdx}`;
  if (f.type === "bool") {
    const checked = String(f.value).toLowerCase() === "true";
    return `
      <div class="form-row">
        <div class="checkbox-row">
          <input type="checkbox" id="${id}" data-ps="${secIdx}" data-pf="${fIdx}" ${checked ? "checked" : ""}>
          <label for="${id}" style="font-weight:500">${escapeHtml(f.label)} <span class="muted mono">(${escapeHtml(f.key)})</span></label>
        </div>
      </div>`;
  }
  if (f.type === "select") {
    const opts = (f.options || []).map((o) => `<option value="${escapeHtml(o)}" ${String(f.value).toLowerCase() === String(o).toLowerCase() ? "selected" : ""}>${o === "" ? "(默认/留空)" : escapeHtml(o)}</option>`).join("");
    return `
      <div class="form-row">
        <label>${escapeHtml(f.label)} <span class="muted mono">(${escapeHtml(f.key)})</span></label>
        <select id="${id}" data-ps="${secIdx}" data-pf="${fIdx}">${opts}</select>
      </div>`;
  }
  if (f.type === "file") {
    return `
      <div class="form-row" style="grid-column:1/-1">
        <label>${escapeHtml(f.label)} <span class="muted mono">(${escapeHtml(f.key)})</span></label>
        <div class="input-group">
          <input class="input mono" id="${id}" data-ps="${secIdx}" data-pf="${fIdx}" value="${escapeHtml(f.value || "")}">
          <button class="btn btn-sm" type="button" data-pbrowse="${secIdx},${fIdx}">浏览</button>
        </div>
      </div>`;
  }
  return `
    <div class="form-row">
      <label>${escapeHtml(f.label)} <span class="muted mono">(${escapeHtml(f.key)})</span></label>
      <input class="input mono" id="${id}" data-ps="${secIdx}" data-pf="${fIdx}" value="${escapeHtml(f.value || "")}">
      ${f.hint ? `<div class="hint">${escapeHtml(f.hint)}</div>` : ""}
    </div>`;
}

function renderMsdialMethodCard(mode) {
  const m = state.msdialMethod;
  let body = "";
  if (state.msdialParamMode === "raw") {
    body = `<textarea class="code" id="msdialRawText" placeholder="点击「拉取官方默认模板」或「读取本地文件」">${escapeHtml(m.raw || "")}</textarea>`;
  } else if (m.parsed && m.parsed.sections) {
    body = m.parsed.sections.map((sec, sIdx) => `
      <details class="section-block" ${sIdx < 3 ? "open" : ""}>
        <summary><span>${escapeHtml(sec.label)} <span class="muted mono">(${escapeHtml(sec.name)})</span></span><span class="muted mono">${sec.fields.length} 项</span></summary>
        <div class="section-body">${sec.fields.map((f, fIdx) => renderParamField(sIdx, fIdx, f, "md")).join("")}</div>
      </details>
    `).join("");
  } else {
    body = `<div class="muted">尚未加载模板。点击上方「拉取官方默认模板」即可从 <code>MSDIALCUI template ${escapeHtml(mode)}</code> 生成可视化表单。</div>`;
  }

  return `
    <div class="card">
      <h3>方法文件编辑器 (method.txt)</h3>
      <div class="param-toolbar">
        <select id="mdIonMode" style="width:150px">
          <option value="Positive" ${m.ionmode === "Positive" ? "selected" : ""}>Positive (正离子)</option>
          <option value="Negative" ${m.ionmode === "Negative" ? "selected" : ""}>Negative (负离子)</option>
        </select>
        <button class="btn btn-primary btn-sm" id="btnLoadTemplate" type="button">拉取官方默认模板</button>
        <button class="btn btn-sm" id="btnOpenMethodFile" type="button">读取本地文件</button>
        <button class="btn btn-sm" id="btnSaveMethodFile" type="button">保存到 -m 路径</button>
        <span class="spacer"></span>
        <button class="btn btn-sm" id="btnToggleMdMode" type="button">${state.msdialParamMode === "form" ? "切换文本源码" : "切换可视化表单"}</button>
      </div>
      ${body}
    </div>`;
}

function bindMsdialMethodCard(mode, cmd) {
  const m = state.msdialMethod;
  document.getElementById("mdIonMode").onchange = (e) => { m.ionmode = e.target.value; };
  document.getElementById("btnLoadTemplate").onclick = async () => {
    try {
      const data = await apiJson("/api/msdial/template", {
        method: "POST",
        body: JSON.stringify({ mode, ionmode: m.ionmode }),
      });
      m.raw = data.raw;
      m.parsed = data.parsed;
      toast(`已加载 ${mode} (${m.ionmode}) 默认模板`);
      renderFormView(cmd);
    } catch (e) {
      toast("拉取模板失败: " + e.message);
    }
  };
  document.getElementById("btnOpenMethodFile").onclick = () => {
    openFsPicker("file", state.forms[cmd].method || m.path, async (picked) => {
      try {
        const data = await apiJson("/api/file/read", {
          method: "POST",
          body: JSON.stringify({ path: picked, kind: "msdial_method" }),
        });
        m.path = picked;
        m.raw = data.raw;
        m.parsed = data.parsed;
        state.forms[cmd].method = picked;
        toast("已读取方法文件");
        renderFormView(cmd);
      } catch (e) {
        toast("读取失败: " + e.message);
      }
    });
  };
  document.getElementById("btnSaveMethodFile").onclick = async () => {
    let target = state.forms[cmd].method || m.path;
    if (!target) {
      toast("请先在上方 -m 字段填写或浏览一个保存路径");
      const inp = document.getElementById("fld_method");
      if (inp) inp.focus();
      return;
    }
    try {
      const payload = state.msdialParamMode === "raw"
        ? { path: target, kind: "msdial_method", raw: document.getElementById("msdialRawText").value }
        : { path: target, kind: "msdial_method", parsed: m.parsed, raw: m.raw };
      const data = await apiJson("/api/file/write", { method: "POST", body: JSON.stringify(payload) });
      m.raw = data.raw;
      toast(`已保存 (${data.bytes} B): ${data.path}`);
      renderFormView(cmd);
    } catch (e) {
      toast("保存失败: " + e.message);
    }
  };
  document.getElementById("btnToggleMdMode").onclick = () => {
    if (state.msdialParamMode === "raw") {
      m.raw = document.getElementById("msdialRawText").value;
      state.msdialParamMode = "form";
    } else {
      if (m.parsed) m.raw = serializeMethodClient(m.parsed);
      state.msdialParamMode = "raw";
    }
    renderFormView(cmd);
  };
  if (state.msdialParamMode === "raw") {
    document.getElementById("msdialRawText").oninput = (e) => { m.raw = e.target.value; };
  } else if (m.parsed) {
    document.querySelectorAll("[data-ps]").forEach((el) => {
      const s = Number(el.dataset.ps), f = Number(el.dataset.pf);
      const upd = () => {
        m.parsed.sections[s].fields[f].value = el.type === "checkbox" ? (el.checked ? "True" : "False") : el.value;
        m.raw = serializeMethodClient(m.parsed);
      };
      el.addEventListener("input", upd);
      el.addEventListener("change", upd);
    });
    document.querySelectorAll("[data-pbrowse]").forEach((btn) => {
      btn.onclick = () => {
        const [s, f] = btn.dataset.pbrowse.split(",").map(Number);
        openFsPicker("file", m.parsed.sections[s].fields[f].value, (picked) => {
          m.parsed.sections[s].fields[f].value = picked;
          m.raw = serializeMethodClient(m.parsed);
          renderFormView(cmd);
        });
      };
    });
  }
}

function serializeMethodClient(parsed) {
  const lines = [];
  if (parsed.header && parsed.header.trim()) lines.push(parsed.header.trim(), "");
  for (const sec of parsed.sections || []) {
    lines.push(`# ${sec.name}`);
    for (const f of sec.fields || []) lines.push(`${f.key}: ${f.value}`);
    lines.push("");
  }
  return lines.join("\n").trimEnd() + "\n";
}

function serializeIniClient(parsed) {
  const lines = [];
  for (const sec of parsed.sections || []) {
    lines.push(`#${sec.name}`);
    for (const f of sec.fields || []) lines.push(`${f.key}=${f.value}`);
    lines.push("");
  }
  return lines.join("\n").trimEnd() + "\n";
}

function renderMsfinderIniCard() {
  const ini = state.msfinderIni;
  let body = "";
  if (state.msfinderParamMode === "raw") {
    body = `<textarea class="code" id="mfRawText">${escapeHtml(ini.raw || "")}</textarea>`;
  } else if (ini.parsed && ini.parsed.sections) {
    body = ini.parsed.sections.map((sec, sIdx) => `
      <details class="section-block" ${sIdx < 2 ? "open" : ""}>
        <summary><span>${escapeHtml(sec.label)} <span class="muted mono">(${escapeHtml(sec.name)})</span></span><span class="muted mono">${sec.fields.length} 项</span></summary>
        <div class="section-body">${sec.fields.map((f, fIdx) => renderParamField(sIdx, fIdx, f, "mf")).join("")}</div>
      </details>
    `).join("");
  } else {
    body = `<div class="muted">点击「加载默认参数」即可编辑可视化 <code>MSFINDER.INI</code>。</div>`;
  }
  return `
    <div class="card">
      <h3>参数文件编辑器 (MSFINDER.INI)</h3>
      <div class="param-toolbar">
        <button class="btn btn-primary btn-sm" id="btnLoadMfDefault" type="button">加载默认参数</button>
        <button class="btn btn-sm" id="btnOpenMfIni" type="button">读取本地 INI</button>
        <button class="btn btn-sm" id="btnSaveMfIni" type="button">保存到 -m 路径</button>
        <span class="spacer"></span>
        <button class="btn btn-sm" id="btnToggleMfMode" type="button">${state.msfinderParamMode === "form" ? "切换文本源码" : "切换可视化表单"}</button>
      </div>
      ${body}
    </div>`;
}

function bindMsfinderIniCard(cmd) {
  const ini = state.msfinderIni;
  document.getElementById("btnLoadMfDefault").onclick = async () => {
    try {
      const data = await apiJson("/api/msfinder/ini-default", { method: "POST" });
      ini.parsed = data.parsed;
      ini.raw = data.raw;
      toast("已加载默认 MSFINDER.INI 参数");
      renderFormView(cmd);
    } catch (e) {
      toast("加载失败: " + e.message);
    }
  };
  document.getElementById("btnOpenMfIni").onclick = () => {
    openFsPicker("file", state.forms[cmd].method || ini.path, async (picked) => {
      try {
        const data = await apiJson("/api/file/read", {
          method: "POST",
          body: JSON.stringify({ path: picked, kind: "msfinder_ini" }),
        });
        ini.path = picked;
        ini.parsed = data.parsed;
        ini.raw = data.raw;
        state.forms[cmd].method = picked;
        toast("已读取 MSFINDER.INI");
        renderFormView(cmd);
      } catch (e) {
        toast("读取失败: " + e.message);
      }
    });
  };
  document.getElementById("btnSaveMfIni").onclick = async () => {
    let target = state.forms[cmd].method || ini.path;
    if (!target) {
      toast("请先在上方 -m 字段填写或浏览一个保存路径");
      const inp = document.getElementById("fld_method");
      if (inp) inp.focus();
      return;
    }
    try {
      const payload = state.msfinderParamMode === "raw"
        ? { path: target, kind: "msfinder_ini", raw: document.getElementById("mfRawText").value }
        : { path: target, kind: "msfinder_ini", parsed: ini.parsed, raw: ini.raw };
      const data = await apiJson("/api/file/write", { method: "POST", body: JSON.stringify(payload) });
      ini.raw = data.raw;
      toast(`已保存 (${data.bytes} B): ${data.path}`);
      renderFormView(cmd);
    } catch (e) {
      toast("保存失败: " + e.message);
    }
  };
  document.getElementById("btnToggleMfMode").onclick = () => {
    if (state.msfinderParamMode === "raw") {
      ini.raw = document.getElementById("mfRawText").value;
      state.msfinderParamMode = "form";
    } else {
      if (ini.parsed) ini.raw = serializeIniClient(ini.parsed);
      state.msfinderParamMode = "raw";
    }
    renderFormView(cmd);
  };
  if (state.msfinderParamMode === "raw") {
    document.getElementById("mfRawText").oninput = (e) => { ini.raw = e.target.value; };
  } else if (ini.parsed) {
    document.querySelectorAll("[data-ps]").forEach((el) => {
      const s = Number(el.dataset.ps), f = Number(el.dataset.pf);
      const upd = () => {
        ini.parsed.sections[s].fields[f].value = el.type === "checkbox" ? (el.checked ? "True" : "False") : el.value;
        ini.raw = serializeIniClient(ini.parsed);
      };
      el.addEventListener("input", upd);
      el.addEventListener("change", upd);
    });
    document.querySelectorAll("[data-pbrowse]").forEach((btn) => {
      btn.onclick = () => {
        const [s, f] = btn.dataset.pbrowse.split(",").map(Number);
        openFsPicker("file", ini.parsed.sections[s].fields[f].value, (picked) => {
          ini.parsed.sections[s].fields[f].value = picked;
          ini.raw = serializeIniClient(ini.parsed);
          renderFormView(cmd);
        });
      };
    });
  }
}

// ---------------------------------------------------------------------------
// Execute & SSE Log Stream
// ---------------------------------------------------------------------------

function setTermStatus(status, label) {
  const pill = document.getElementById("termStatus");
  pill.className = "status-tag " + (status || "");
  pill.textContent = label;
  document.getElementById("btnStopCmd").hidden = status !== "running";
}

function appendTerm(text) {
  const body = document.getElementById("termBody");
  body.textContent += (body.textContent ? "\n" : "") + text;
  body.scrollTop = body.scrollHeight;
}

async function execCli(tool, args) {
  if (state.evtSource) {
    state.evtSource.close();
    state.evtSource = null;
  }
  const term = document.getElementById("termBody");
  term.textContent = `$ ${[tool === "msdial" ? state.config.msdial_bin : state.config.msfinder_bin, ...args].map(shQuote).join(" ")}\n`;
  setTermStatus("running", "RUNNING");
  try {
    const job = await apiJson("/api/exec", {
      method: "POST",
      body: JSON.stringify({ tool, args }),
    });
    state.activeJobId = job.id;
    const es = new EventSource(`/api/exec/${job.id}/stream`);
    state.evtSource = es;
    es.addEventListener("line", (e) => appendTerm(JSON.parse(e.data)));
    es.addEventListener("done", (e) => {
      const info = JSON.parse(e.data);
      const label = info.status === "done" ? `DONE (rc=${info.returncode})` : info.status === "stopped" ? "STOPPED" : `FAILED (rc=${info.returncode})`;
      setTermStatus(info.status, label);
      appendTerm(`\n[${label}]`);
      es.close();
      state.evtSource = null;
    });
    es.onerror = () => {
      es.close();
      state.evtSource = null;
    };
  } catch (e) {
    setTermStatus("failed", "ERROR");
    appendTerm("[错误] " + e.message);
  }
}

function exportShellScript() {
  const cmd = state.activeCmd;
  const def = CMD_DEFS[cmd];
  if (!def) return;
  const lines = ["#!/usr/bin/env bash", "set -euo pipefail", ""];
  if (def.hasMethod && state.msdialMethod.raw && state.forms[cmd].method) {
    lines.push(`# 写入方法文件: ${state.forms[cmd].method}`);
    lines.push(`cat > ${shQuote(state.forms[cmd].method)} <<'EOF_METHOD'`);
    lines.push(state.msdialMethod.raw.trimEnd());
    lines.push("EOF_METHOD", "");
  }
  if (def.hasIni && state.msfinderIni.raw && state.forms[cmd].method) {
    lines.push(`# 写入参数文件: ${state.forms[cmd].method}`);
    lines.push(`cat > ${shQuote(state.forms[cmd].method)} <<'EOF_INI'`);
    lines.push(state.msfinderIni.raw.trimEnd());
    lines.push("EOF_INI", "");
  }
  lines.push("# 执行命令");
  lines.push(buildCommandString(cmd), "");
  const blob = new Blob([lines.join("\n")], { type: "text/x-shellscript;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `run_${cmd}.sh`;
  a.click();
  URL.revokeObjectURL(a.href);
  toast(`已导出 run_${cmd}.sh`);
}

// ---------------------------------------------------------------------------
// 2-Pane File/Folder/Disk/NAS Browser Modal
// ---------------------------------------------------------------------------

let fsCtx = { mode: "any", currentDir: "", selected: "", selectedIsDir: false, cb: null };

function closeFsModal() {
  document.getElementById("fsModal").hidden = true;
  document.getElementById("fsMkdirBar").hidden = true;
  fsCtx.cb = null;
}

function updateFsSelectedDisplay() {
  const target = fsCtx.selected || fsCtx.currentDir || "-";
  document.getElementById("fsSelectedText").textContent = target;
  const btn = document.getElementById("fsConfirm");
  if (fsCtx.mode === "file") {
    btn.disabled = !fsCtx.selected || fsCtx.selectedIsDir;
    btn.textContent = fsCtx.selected && !fsCtx.selectedIsDir ? "确认选择文件" : "请选择文件";
  } else if (fsCtx.mode === "dir") {
    btn.disabled = !target || target === "-";
    btn.textContent = fsCtx.selected && fsCtx.selectedIsDir ? "确认所选目录" : "使用当前目录";
  } else {
    btn.disabled = !target || target === "-";
    btn.textContent = "确认选择";
  }
}

async function renderFsSidebar() {
  const sb = document.getElementById("fsSidebar");
  let data;
  try {
    data = await apiJson("/api/fs/mounts");
  } catch {
    data = { mounts: state.config?.quick_paths || [], unmounted: [] };
  }
  const groups = [
    { key: "shortcut", title: "常用与工作区", match: (m) => m.kind === "shortcut" || m.kind === "workspace" },
    { key: "disk", title: "本地硬盘", match: (m) => m.kind === "disk" },
    { key: "nas", title: "NAS 网络共享", match: (m) => m.kind === "nas" },
  ];
  let html = "";
  for (const g of groups) {
    const items = (data.mounts || []).filter(g.match);
    if (!items.length) continue;
    html += `<div class="fs-side-group">${g.title}</div>`;
    for (const it of items) {
      const active = fsCtx.currentDir === it.path ? "active" : "";
      html += `
        <button type="button" class="fs-side-item ${active}" data-mount="${escapeHtml(it.path)}" title="${escapeHtml(it.path)}">
          <span>${escapeHtml(it.label)}</span>
          <span class="fs-side-meta">${escapeHtml(it.size || "")}</span>
        </button>`;
    }
  }
  if ((data.unmounted || []).length) {
    html += `<div class="fs-side-group">未挂载分区</div>`;
    for (const u of data.unmounted) {
      html += `<div class="fs-side-unmounted" title="${escapeHtml(u.name)} (${escapeHtml(u.fstype)})"><span>${escapeHtml(u.label)}</span><span class="mono">${escapeHtml(u.size)}</span></div>`;
    }
  }
  sb.innerHTML = html;
  sb.querySelectorAll("[data-mount]").forEach((btn) => {
    btn.onclick = () => loadFsDir(btn.dataset.mount);
  });
}

async function openFsPicker(mode, initialPath, cb) {
  fsCtx = { mode, currentDir: "", selected: "", selectedIsDir: false, cb };
  document.getElementById("fsModalTitle").textContent =
    mode === "dir" ? "选择文件夹" : mode === "file" ? "选择文件" : "选择文件或文件夹";
  document.getElementById("fsModeTag").textContent =
    mode === "dir" ? "DIRECTORY" : mode === "file" ? "FILE" : "FILE / DIR";
  document.getElementById("fsMkdirBar").hidden = true;
  document.getElementById("fsModal").hidden = false;

  await renderFsSidebar();
  await loadFsDir(initialPath || (state.config?.quick_paths?.[0]?.path) || "");
}

async function loadFsDir(path) {
  try {
    const data = await apiJson(`/api/fs/list?path=${encodeURIComponent(path || "")}`);
    fsCtx.currentDir = data.path;
    fsCtx.selected = "";
    fsCtx.selectedIsDir = false;
    document.getElementById("fsCurrentPath").value = data.path;
    const upBtn = document.getElementById("fsUp");
    upBtn.disabled = !data.parent;
    upBtn.onclick = () => data.parent && loadFsDir(data.parent);

    // Highlight active mount in sidebar
    document.querySelectorAll("#fsSidebar .fs-side-item").forEach((b) => {
      b.classList.toggle("active", b.dataset.mount === data.path);
    });

    const list = document.getElementById("fsList");
    list.innerHTML = "";
    if (!data.entries.length) {
      list.innerHTML = `<div class="muted" style="padding:18px 12px">此目录为空。</div>`;
    }
    for (const ent of data.entries) {
      const row = document.createElement("div");
      row.className = "fs-item";
      const badge = ent.is_dir ? '<span class="fs-badge dir">DIR</span>' : '<span class="fs-badge">FILE</span>';
      const sizeStr = ent.is_dir ? "-" : formatBytes(ent.size);
      row.innerHTML = `${badge}<span class="fs-name" title="${escapeHtml(ent.name)}">${escapeHtml(ent.name)}</span><span class="fs-size">${sizeStr}</span>`;
      row.onclick = () => {
        list.querySelectorAll(".fs-item").forEach((x) => x.classList.remove("selected"));
        row.classList.add("selected");
        fsCtx.selected = ent.path;
        fsCtx.selectedIsDir = ent.is_dir;
        updateFsSelectedDisplay();
      };
      row.ondblclick = () => {
        if (ent.is_dir) loadFsDir(ent.path);
        else if (fsCtx.mode !== "dir") finishFsPicker(ent.path);
      };
      list.appendChild(row);
    }
    updateFsSelectedDisplay();
  } catch (e) {
    toast("无法打开目录: " + e.message);
  }
}

function finishFsPicker(path) {
  const cb = fsCtx.cb;
  closeFsModal();
  if (cb && path) cb(path);
}

function formatBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1048576) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1073741824) return `${(n / 1048576).toFixed(1)} MB`;
  return `${(n / 1073741824).toFixed(2)} GB`;
}

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------

function switchCmd(cmd) {
  state.activeCmd = cmd;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.cmd === cmd));
  if (cmd === "overview") renderOverview();
  else renderFormView(cmd);
  updateCmdBar();
}

async function init() {
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.onclick = () => switchCmd(b.dataset.cmd);
  });
  document.getElementById("btnCopyCmd").onclick = async () => {
    try {
      const ok = await copyTextSafe(buildCommandString(state.activeCmd));
      toast(ok ? "已复制完整 CLI 命令" : "复制失败，请手动选中复制");
    } catch {
      toast("请手动选中命令复制");
    }
  };
  document.getElementById("btnExportSh").onclick = exportShellScript;
  document.getElementById("btnRunCmd").onclick = () => {
    const def = CMD_DEFS[state.activeCmd];
    if (!def) return;
    execCli(def.tool, buildCommandArgs(state.activeCmd));
  };
  document.getElementById("btnValidate").onclick = () => {
    const def = CMD_DEFS[state.activeCmd];
    const m = state.forms[state.activeCmd]?.method;
    if (!def || !def.hasMethod) return;
    if (!m) { toast("请先填写或保存方法文件路径 (-m)"); return; }
    execCli("msdial", ["validate", def.methodMode, "-m", m]);
  };
  document.getElementById("btnStopCmd").onclick = async () => {
    if (!state.activeJobId) return;
    await apiJson(`/api/exec/${state.activeJobId}/stop`, { method: "POST" });
  };
  document.getElementById("btnClearTerm").onclick = () => {
    document.getElementById("termBody").textContent = "";
  };

  // Modal bindings (close / cancel / backdrop click / ESC / inline mkdir)
  document.getElementById("fsClose").onclick = closeFsModal;
  document.getElementById("fsCancel").onclick = closeFsModal;
  document.getElementById("fsModal").onclick = (e) => {
    if (e.target.id === "fsModal") closeFsModal();
  };
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !document.getElementById("fsModal").hidden) {
      closeFsModal();
    }
  });
  document.getElementById("fsGo").onclick = () => loadFsDir(document.getElementById("fsCurrentPath").value);
  document.getElementById("fsCurrentPath").addEventListener("keydown", (e) => {
    if (e.key === "Enter") loadFsDir(e.target.value);
  });
  document.getElementById("fsRefresh").onclick = async () => {
    await renderFsSidebar();
    await loadFsDir(fsCtx.currentDir);
    toast("已刷新目录与磁盘列表");
  };
  document.getElementById("fsMkdir").onclick = () => {
    const bar = document.getElementById("fsMkdirBar");
    bar.hidden = false;
    const inp = document.getElementById("fsMkdirName");
    inp.value = "";
    inp.focus();
  };
  document.getElementById("fsMkdirCancel").onclick = () => {
    document.getElementById("fsMkdirBar").hidden = true;
  };
  document.getElementById("fsMkdirConfirm").onclick = async () => {
    const name = document.getElementById("fsMkdirName").value.trim();
    if (!name) return;
    try {
      const r = await apiJson("/api/fs/mkdir", {
        method: "POST",
        body: JSON.stringify({ parent: fsCtx.currentDir, name }),
      });
      document.getElementById("fsMkdirBar").hidden = true;
      await loadFsDir(r.path);
      toast("已创建目录: " + name);
    } catch (e) {
      toast("新建失败: " + e.message);
    }
  };
  document.getElementById("fsConfirm").onclick = () => {
    const target = fsCtx.selected || fsCtx.currentDir;
    if (fsCtx.mode === "file" && (!fsCtx.selected || fsCtx.selectedIsDir)) {
      toast("请先单击选中一个文件，或双击进入文件夹");
      return;
    }
    finishFsPicker(target);
  };

  try {
    state.config = await apiJson("/api/config");
  } catch (e) {
    state.config = {};
    toast("加载环境状态失败: " + e.message);
  }
  updateTopbarEnv();
  switchCmd("overview");
}

init();
