#!/usr/bin/env python3
"""Lightweight Flask bridge that converts Web UI actions into exact CLI commands."""

from __future__ import annotations

import json
import os
import pathlib
import queue
import re
import shlex
import subprocess
import sys
import threading
import time
import uuid
from typing import Dict, List, Optional

from flask import Flask, Response, jsonify, render_template, request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from params_schema import (
    default_msfinder_ini_dict,
    parse_msdial_method,
    parse_msfinder_ini,
    serialize_msdial_method,
    serialize_msfinder_ini,
)

BASE_DIR = pathlib.Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "webui_config.json"

DEFAULT_CONFIG = {
    "msdial_bin": "/home/syu/下载/MsDial For Linux/MSDIAL5-CLI-zh-CN/MSDIALCUI",
    "msfinder_bin": "/run/media/syu/软件/MsFinder for Linux/MSFINDER-CLI-zh-CN/MsfinderConsoleApp",
}

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                cfg.update({k: str(v) for k, v in saved.items() if k in DEFAULT_CONFIG and v})
        except Exception:
            pass
    return cfg


def save_config(cfg: dict) -> None:
    clean = {k: str(cfg.get(k, DEFAULT_CONFIG[k])).strip() for k in DEFAULT_CONFIG}
    CONFIG_PATH.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


_VIRTUAL_FS_TYPES = {
    "proc", "sysfs", "devtmpfs", "devpts", "tmpfs", "cgroup", "cgroup2",
    "pstore", "bpf", "securityfs", "debugfs", "tracefs", "fusectl", "configfs",
    "mqueue", "hugetlbfs", "autofs", "squashfs", "overlay", "ramfs", "efivarfs",
    "rpc_pipefs", "nsfs", "binfmt_misc", "fuse.portal", "fuse.gvfsd-fuse",
}


def discover_mounts() -> List[dict]:
    """Discover real local disks and network shares (NAS/SMB/NFS) dynamically."""
    mounts: List[dict] = []
    seen = set()

    def add(label: str, path: str, kind: str, fstype: str = "", size_hint: str = "") -> None:
        if path in seen or not pathlib.Path(path).exists():
            return
        seen.add(path)
        mounts.append({"label": label, "path": path, "kind": kind, "fstype": fstype, "size": size_hint})

    home = str(pathlib.Path.home())
    add("主目录 (~)", home, "shortcut")
    add("MsDial 工作区", "/home/syu/下载/MsDial For Linux", "workspace")
    add("MsFinder 工作区", "/run/media/syu/软件/MsFinder for Linux", "workspace")

    # Parse /proc/mounts for all mounted disks & CIFS/NFS shares
    proc_mounts = pathlib.Path("/proc/mounts")
    if proc_mounts.exists():
        for line in proc_mounts.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if len(parts) < 3:
                continue
            src, raw_mp, fstype = parts[0], parts[1], parts[2]
            if fstype in _VIRTUAL_FS_TYPES:
                continue
            # Unescape octal escapes like \040 (space) without corrupting UTF-8 names
            mp = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), raw_mp)
            if mp.startswith("/snap/") or mp.startswith("/boot"):
                continue
            size_hint = ""
            try:
                st = os.statvfs(mp)
                total_gb = (st.f_blocks * st.f_frsize) / (1024 ** 3)
                if total_gb >= 1024:
                    size_hint = f"{total_gb / 1024:.1f}T"
                elif total_gb >= 1:
                    size_hint = f"{total_gb:.0f}G"
            except Exception:
                pass
            if fstype in ("cifs", "nfs", "nfs4", "smb3"):
                name = pathlib.Path(mp).name or src
                add(f"NAS / {name}", mp, "nas", fstype, size_hint)
            elif mp == "/":
                add("系统根目录 (/)", "/", "disk", fstype, size_hint)
            else:
                name = pathlib.Path(mp).name or mp
                add(f"本地盘 / {name}", mp, "disk", fstype, size_hint)

    # Also ensure /home/syu/NAS itself is reachable if present
    nas_root = pathlib.Path.home() / "NAS"
    if nas_root.is_dir():
        add("NAS 根目录", str(nas_root), "nas")

    return mounts


def discover_unmounted_partitions() -> List[dict]:
    """Return unmounted non-system block partitions (read-only info for user clarity)."""
    items: List[dict] = []
    try:
        res = subprocess.run(
            ["lsblk", "-J", "-o", "NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT,TYPE"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode != 0:
            return items
        data = json.loads(res.stdout)

        def walk(nodes):
            for n in nodes or []:
                if n.get("type") == "part" and not n.get("mountpoint"):
                    fstype = (n.get("fstype") or "").lower()
                    if fstype in ("ntfs", "ext4", "exfat", "btrfs", "xfs", "vfat"):
                        label = n.get("label") or ""
                        size = n.get("size") or ""
                        # Skip tiny EFI / recovery partitions
                        if size.endswith("M"):
                            continue
                        items.append({
                            "name": f"/dev/{n.get('name')}",
                            "label": label or "(无卷标)",
                            "size": size,
                            "fstype": fstype,
                        })
                walk(n.get("children"))

        walk(data.get("blockdevices"))
    except Exception:
        pass
    return items


def probe_cli_status(cfg: dict) -> dict:
    msdial_path = pathlib.Path(cfg["msdial_bin"])
    msfinder_path = pathlib.Path(cfg["msfinder_bin"])
    msdial_ok = msdial_path.is_file() and os.access(msdial_path, os.X_OK)
    msfinder_ok = msfinder_path.is_file() and os.access(msfinder_path, os.X_OK)

    msdial_version = ""
    if msdial_ok:
        try:
            res = subprocess.run(
                [str(msdial_path), "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            msdial_version = " / ".join(line.strip() for line in res.stdout.splitlines() if line.strip())
        except Exception as exc:
            msdial_version = f"检测失败: {exc}"

    msfinder_res_dir = msfinder_path.parent / "Resources"
    db_files = sorted(p.name for p in msfinder_res_dir.iterdir() if p.is_file()) if msfinder_res_dir.is_dir() else []

    mounts = discover_mounts()
    unmounted = discover_unmounted_partitions()

    return {
        "msdial_bin": cfg["msdial_bin"],
        "msdial_ok": msdial_ok,
        "msdial_version": msdial_version,
        "msfinder_bin": cfg["msfinder_bin"],
        "msfinder_ok": msfinder_ok,
        "msfinder_db_count": len(db_files),
        "msfinder_dbs": db_files,
        "quick_paths": mounts,
        "unmounted_partitions": unmounted,
    }


# ---------------------------------------------------------------------------
# In-memory job tracker (thin process runner for the exact CLI command)
# ---------------------------------------------------------------------------

class Job:
    def __init__(self, job_id: str, tool: str, args: List[str], cmd_str: str):
        self.id = job_id
        self.tool = tool
        self.args = args
        self.cmd_str = cmd_str
        self.status = "running"  # running | done | failed | stopped
        self.returncode: Optional[int] = None
        self.started_at = time.time()
        self.ended_at: Optional[float] = None
        self.lines: List[str] = []
        self.proc: Optional[subprocess.Popen] = None
        self.lock = threading.Lock()
        self.subscribers: List[queue.Queue] = []

    def push_line(self, line: str) -> None:
        with self.lock:
            self.lines.append(line)
            for q in list(self.subscribers):
                q.put(("line", line))

    def finish(self, status: str, rc: Optional[int]) -> None:
        with self.lock:
            self.status = status
            self.returncode = rc
            self.ended_at = time.time()
            for q in list(self.subscribers):
                q.put(("done", json.dumps({"status": status, "returncode": rc})))

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "id": self.id,
                "tool": self.tool,
                "cmd_str": self.cmd_str,
                "status": self.status,
                "returncode": self.returncode,
                "started_at": self.started_at,
                "ended_at": self.ended_at,
                "line_count": len(self.lines),
            }


JOBS: Dict[str, Job] = {}
JOBS_LOCK = threading.Lock()


def _run_job_thread(job: Job, bin_path: str) -> None:
    try:
        job.proc = subprocess.Popen(
            [bin_path, *job.args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            errors="replace",
            shell=False,
        )
        assert job.proc.stdout is not None
        for line in job.proc.stdout:
            job.push_line(line.rstrip("\r\n"))
        rc = job.proc.wait()
        if job.status == "stopped":
            job.finish("stopped", rc)
        else:
            job.finish("done" if rc == 0 else "failed", rc)
    except Exception as exc:
        job.push_line(f"[启动/执行错误] {exc}")
        job.finish("failed", -1)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        cfg = load_config()
        if body.get("msdial_bin"):
            cfg["msdial_bin"] = str(body["msdial_bin"]).strip()
        if body.get("msfinder_bin"):
            cfg["msfinder_bin"] = str(body["msfinder_bin"]).strip()
        save_config(cfg)
    else:
        cfg = load_config()
    return jsonify(probe_cli_status(cfg))


@app.route("/api/fs/mounts")
def api_fs_mounts():
    return jsonify({
        "mounts": discover_mounts(),
        "unmounted": discover_unmounted_partitions(),
    })


@app.route("/api/fs/list")
def api_fs_list():
    raw_path = request.args.get("path", "").strip() or str(pathlib.Path.home())
    target = pathlib.Path(raw_path).expanduser()
    if not target.exists():
        return jsonify({"error": f"路径不存在: {target}"}), 404
    if target.is_file():
        target = target.parent

    entries = []
    try:
        for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            try:
                is_dir = p.is_dir()
                size = 0 if is_dir else p.stat().st_size
                entries.append({"name": p.name, "path": str(p), "is_dir": is_dir, "size": size})
            except PermissionError:
                continue
    except PermissionError:
        return jsonify({"error": f"无权限读取目录: {target}"}), 403

    parent = str(target.parent) if target.parent != target else None
    return jsonify({"path": str(target), "parent": parent, "entries": entries})


@app.route("/api/fs/mkdir", methods=["POST"])
def api_fs_mkdir():
    body = request.get_json(silent=True) or {}
    parent = str(body.get("parent", "")).strip()
    name = str(body.get("name", "")).strip()
    if not parent or not name or "/" in name or "\\" in name:
        return jsonify({"error": "目录名不合法"}), 400
    new_dir = pathlib.Path(parent) / name
    try:
        new_dir.mkdir(parents=True, exist_ok=True)
        return jsonify({"path": str(new_dir)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/file/read", methods=["POST"])
def api_file_read():
    body = request.get_json(silent=True) or {}
    path_str = str(body.get("path", "")).strip()
    kind = str(body.get("kind", "text")).strip()
    p = pathlib.Path(path_str).expanduser()
    if not p.is_file():
        return jsonify({"error": f"文件不存在: {p}"}), 404
    try:
        content = p.read_text(encoding="utf-8-sig", errors="replace")
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
    if kind == "msdial_method":
        return jsonify({"path": str(p), "parsed": parse_msdial_method(content), "raw": content})
    if kind == "msfinder_ini":
        return jsonify({"path": str(p), "parsed": parse_msfinder_ini(content), "raw": content})
    return jsonify({"path": str(p), "raw": content})


@app.route("/api/file/write", methods=["POST"])
def api_file_write():
    body = request.get_json(silent=True) or {}
    path_str = str(body.get("path", "")).strip()
    kind = str(body.get("kind", "text")).strip()
    if not path_str:
        return jsonify({"error": "请先指定保存文件路径"}), 400
    p = pathlib.Path(path_str).expanduser()
    try:
        if "parsed" in body and body["parsed"]:
            if kind == "msdial_method":
                content = serialize_msdial_method(body["parsed"])
            elif kind == "msfinder_ini":
                content = serialize_msfinder_ini(body["parsed"])
            else:
                content = str(body.get("raw", ""))
        else:
            content = str(body.get("raw", ""))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return jsonify({"path": str(p), "bytes": len(content.encode("utf-8")), "raw": content})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/msdial/template", methods=["POST"])
def api_msdial_template():
    body = request.get_json(silent=True) or {}
    mode = str(body.get("mode", "lcms")).strip().lower()
    ionmode = str(body.get("ionmode", "Positive")).strip()
    if mode not in {"lcms", "gcms", "dims", "imms", "lcimms"}:
        return jsonify({"error": f"不支持的模板模式: {mode}"}), 400
    if ionmode not in {"Positive", "Negative", "Both"}:
        ionmode = "Positive"
    cfg = load_config()
    bin_path = cfg["msdial_bin"]
    if not pathlib.Path(bin_path).is_file():
        return jsonify({"error": f"未找到 MSDIALCUI: {bin_path}"}), 404
    try:
        res = subprocess.run(
            [bin_path, "template", mode, "--ionmode", ionmode],
            capture_output=True,
            text=True,
            timeout=20,
            errors="replace",
        )
        if res.returncode != 0:
            return jsonify({"error": res.stderr.strip() or res.stdout.strip() or f"退出码 {res.returncode}"}), 500
        raw = res.stdout
        return jsonify({"mode": mode, "ionmode": ionmode, "raw": raw, "parsed": parse_msdial_method(raw)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/msfinder/ini-default", methods=["POST"])
def api_msfinder_ini_default():
    data = default_msfinder_ini_dict()
    return jsonify({"parsed": {"sections": data["sections"]}, "raw": data["raw"]})


@app.route("/api/exec", methods=["POST"])
def api_exec():
    body = request.get_json(silent=True) or {}
    tool = str(body.get("tool", "")).strip()
    args = body.get("args", [])
    if tool not in {"msdial", "msfinder"}:
        return jsonify({"error": "tool 必须为 msdial 或 msfinder"}), 400
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        return jsonify({"error": "args 必须为字符串数组"}), 400

    cfg = load_config()
    bin_path = cfg["msdial_bin"] if tool == "msdial" else cfg["msfinder_bin"]
    if not pathlib.Path(bin_path).is_file():
        return jsonify({"error": f"未找到可执行文件: {bin_path}"}), 404

    cmd_str = " ".join(shlex.quote(x) for x in [bin_path, *args])
    job_id = uuid.uuid4().hex[:10]
    job = Job(job_id, tool, args, cmd_str)
    with JOBS_LOCK:
        JOBS[job_id] = job
    t = threading.Thread(target=_run_job_thread, args=(job, bin_path), daemon=True)
    t.start()
    return jsonify(job.snapshot())


@app.route("/api/exec/<job_id>", methods=["GET"])
def api_exec_get(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404
    snap = job.snapshot()
    with job.lock:
        snap["lines"] = list(job.lines)
    return jsonify(snap)


@app.route("/api/exec/<job_id>/stop", methods=["POST"])
def api_exec_stop(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404
    with job.lock:
        if job.status == "running" and job.proc and job.proc.poll() is None:
            job.status = "stopped"
            job.proc.terminate()
    return jsonify(job.snapshot())


@app.route("/api/exec/<job_id>/stream")
def api_exec_stream(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404

    q: queue.Queue = queue.Queue()
    with job.lock:
        backlog = list(job.lines)
        done = job.status != "running"
        final_payload = json.dumps({"status": job.status, "returncode": job.returncode})
        if not done:
            job.subscribers.append(q)

    def gen():
        for line in backlog:
            yield f"event: line\ndata: {json.dumps(line, ensure_ascii=False)}\n\n"
        if done:
            yield f"event: done\ndata: {final_payload}\n\n"
            return
        try:
            while True:
                try:
                    ev, payload = q.get(timeout=15)
                except queue.Empty:
                    yield ": keepalive\n\n"
                    continue
                if ev == "line":
                    yield f"event: line\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                elif ev == "done":
                    yield f"event: done\ndata: {payload}\n\n"
                    return
        finally:
            with job.lock:
                if q in job.subscribers:
                    job.subscribers.remove(q)

    return Response(gen(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/jobs")
def api_jobs():
    with JOBS_LOCK:
        items = [j.snapshot() for j in sorted(JOBS.values(), key=lambda x: x.started_at, reverse=True)[:30]]
    return jsonify({"jobs": items})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    print(f"MS-DIAL / MS-FINDER CLI 网页命令工作台已启动: http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
