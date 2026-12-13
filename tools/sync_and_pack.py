#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
sync_and_pack.py - Mother Hub Bidirectional Sync, Bundle Packer & Smoke Verifier
Project: Lossless 3-Tier Memory & Context Governance Hub
==============================================================================
100% Python 3.8+ Standard Library (Zero Third-Party Dependencies).
Capabilities:
  --pull-live : Pull active global configs (~/.gemini/config/{skills,rules,plugins})
                back into hub installer/payload/ & plugins/desktop-context/.
  --push-live : Push hub modifications to local ~/.gemini/config/ global dirs.
  --pack      : (Default ON) Build deterministic dist/three-tier-memory-v3.0-universal-bundle.zip
                with pure LF and 0o100755 executable bits on .sh & pre-commit* scripts, and mirror
                installer/README.md -> dist/README.md (pure LF, byte-identical).
  --verify    : Run isolated 7-agent full smoke test + dist/README.md mirror byte-equality check
                + install_windows.ps1 launcher check + privacy zero-leak scan + desktop-context
                unit tests (stdin=DEVNULL, timeout=30).
==============================================================================
"""

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from typing import Dict, Iterable, List, Set, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

VERSION = "v3.1.5"
BUNDLE_ARCHIVE_PREFIX = "three-tier-memory-v3-installer"
BUNDLE_ZIP_NAME = "three-tier-memory-v3.0-universal-bundle.zip"
DETERMINISTIC_ZIP_TIME = (2026, 1, 1, 0, 0, 0)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

IGNORE_DIR_NAMES: Set[str] = {
    ".git",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".memory_cache",
    ".data",
    "chat_archive",
}
IGNORE_FILE_SUFFIXES: Tuple[str, ...] = (".pyc", ".pyo", ".pyd", ".tmp", ".class")
IGNORE_FILE_NAMES: Set[str] = {".DS_Store", ".env"}
EXTRA_MANAGED_SKILLS: Tuple[str, ...] = ("auto-swarm",)

DESKTOP_CONTEXT_RUNTIME_FILES: Tuple[str, ...] = (
    "plugin.json",
    "LICENSE",
    "README.md",
    "assets/logo.svg",
    "sidecars/context/sidecar.json",
    "sidecars/context/package.json",
    "sidecars/context/main.mjs",
    "sidecars/context/relay_engine.mjs",
    "sidecars/context/context_report.py",
    "sidecars/context/index.html",
)


def norm_posix(path: str) -> str:
    return os.path.abspath(path).replace("\\", "/")


def _should_skip_file(filename: str) -> bool:
    if filename in IGNORE_FILE_NAMES:
        return True
    return filename.endswith(IGNORE_FILE_SUFFIXES)


def _unlink_safe(file_path: str) -> None:
    try:
        os.remove(file_path)
    except PermissionError:
        os.chmod(file_path, stat.S_IWRITE)
        os.remove(file_path)


def _sync_tree_clean(
    src_dir: str,
    dst_dir: str,
    preserve_top_entries: Iterable[str] = (),
) -> int:
    """In-place differential mirror src_dir -> dst_dir (safe when live sidecar holds cwd on Windows)."""
    if not os.path.isdir(src_dir):
        raise FileNotFoundError(f"Source directory does not exist: {norm_posix(src_dir)}")

    preserve_set = {".git", *preserve_top_entries}
    os.makedirs(dst_dir, exist_ok=True)

    expected_rel_files: Set[str] = set()
    expected_rel_dirs: Set[str] = set()
    copied = 0

    for dirpath, dirnames, filenames in os.walk(src_dir):
        dirnames[:] = [d for d in sorted(dirnames) if d not in IGNORE_DIR_NAMES]
        rel_dir = os.path.relpath(dirpath, src_dir)
        if rel_dir != ".":
            expected_rel_dirs.add(norm_posix(rel_dir))
        target_sub = dst_dir if rel_dir == "." else os.path.join(dst_dir, rel_dir)
        os.makedirs(target_sub, exist_ok=True)
        for fn in sorted(filenames):
            if _should_skip_file(fn):
                continue
            rel_file = fn if rel_dir == "." else norm_posix(os.path.join(rel_dir, fn))
            expected_rel_files.add(rel_file)
            shutil.copy2(os.path.join(dirpath, fn), os.path.join(target_sub, fn))
            copied += 1

    # Prune only stale files/dirs absent from src_dir (never rmdir active directories that still exist!)
    for dirpath, dirnames, filenames in os.walk(dst_dir, topdown=False):
        rel_dir = os.path.relpath(dirpath, dst_dir)
        top_part = "" if rel_dir == "." else norm_posix(rel_dir).split("/", 1)[0]
        if top_part in preserve_set:
            continue

        for fn in filenames:
            if rel_dir == "." and fn in preserve_set:
                continue
            rel_file = fn if rel_dir == "." else norm_posix(os.path.join(rel_dir, fn))
            if rel_file not in expected_rel_files:
                _unlink_safe(os.path.join(dirpath, fn))

        if rel_dir != "." and norm_posix(rel_dir) not in expected_rel_dirs:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass

    return copied


def get_live_gemini_paths(home_dir: str) -> Tuple[str, str, str]:
    cfg_root = os.path.join(home_dir, ".gemini", "config")
    return (
        os.path.join(cfg_root, "skills", "three-tier-memory"),
        os.path.join(cfg_root, "rules", "context-routing.md"),
        os.path.join(cfg_root, "plugins", "desktop-context"),
    )


def get_hub_asset_paths(project_root: str) -> Tuple[str, str, str]:
    return (
        os.path.join(project_root, "installer", "payload", "skills", "three-tier-memory"),
        os.path.join(project_root, "installer", "payload", "rules", "context-routing.md"),
        os.path.join(project_root, "plugins", "desktop-context"),
    )


HUB_PAYLOAD_ENGINE_MAP = {
    "verify_memory_health.py": "memory_audit.py",
    "seal_memory.py": "memory_seal.py",
    "neuron_audit.py": "neuron_audit.py",
    "neural_indexer.py": "neural_indexer.py",
    "neural_router.py": "neural_router.py",
    "neural_mcp_server.py": "neural_mcp_server.py",
    "context_guard_hook.py": "context_guard_hook.py",
    "right_brain.py": "right_brain.py",
    "memory_dashboard.py": "memory_dashboard.py",
}


def _sync_hub_payload_engines(project_root: str, hub_skill: str, direction: str) -> None:
    """Keep hub `tools/` engine scripts and `installer/payload/.../scripts/` 100% aligned."""
    scripts_dir = os.path.join(hub_skill, "scripts")
    tools_dir = os.path.join(project_root, "tools")
    os.makedirs(scripts_dir, exist_ok=True)
    os.makedirs(tools_dir, exist_ok=True)
    for payload_name, hub_name in HUB_PAYLOAD_ENGINE_MAP.items():
        sp = os.path.join(scripts_dir, payload_name)
        tp = os.path.join(tools_dir, hub_name)
        if direction == "payload_to_hub":
            if os.path.isfile(sp):
                shutil.copy2(sp, tp)
        elif direction == "bidirectional_before_push":
            sp_ok, tp_ok = os.path.isfile(sp), os.path.isfile(tp)
            if sp_ok and tp_ok:
                with open(sp, "rb") as fs, open(tp, "rb") as ft:
                    same = fs.read() == ft.read()
                if not same:
                    if os.path.getmtime(tp) >= os.path.getmtime(sp):
                        shutil.copy2(tp, sp)
                    else:
                        shutil.copy2(sp, tp)
            elif tp_ok:
                shutil.copy2(tp, sp)
            elif sp_ok:
                shutil.copy2(sp, tp)


def pull_live_to_hub(project_root: str, home_dir: str) -> None:
    live_skill, live_rule, live_plugin = get_live_gemini_paths(home_dir)
    hub_skill, hub_rule, hub_plugin = get_hub_asset_paths(project_root)

    n_skill = _sync_tree_clean(live_skill, hub_skill)
    live_skills_root = os.path.dirname(live_skill)
    hub_skills_root = os.path.dirname(hub_skill)
    extra_synced: List[str] = []
    for skill_name in EXTRA_MANAGED_SKILLS:
        src_extra = os.path.join(live_skills_root, skill_name)
        dst_extra = os.path.join(hub_skills_root, skill_name)
        if os.path.isdir(src_extra):
            cnt = _sync_tree_clean(src_extra, dst_extra)
            extra_synced.append(f"{skill_name}={cnt}")

    os.makedirs(os.path.dirname(hub_rule), exist_ok=True)
    shutil.copy2(live_rule, hub_rule)
    n_plugin = _sync_tree_clean(live_plugin, hub_plugin, preserve_top_entries=())

    # Keep hub's own tools/ engine scripts aligned with payload scripts
    _sync_hub_payload_engines(project_root, hub_skill, "payload_to_hub")

    extra_msg = f", companion=[{', '.join(extra_synced)}]" if extra_synced else ""
    print(
        f"📥 [--pull-live] 已从 ~/.gemini/config 拉取同步回母仓: "
        f"skill={n_skill} files{extra_msg}, rule=1 file, desktop-context={n_plugin} files"
    )


def _upsert_live_antigravity_hooks(hooks_json_path: str) -> None:
    import json

    py_cmd = "python" if os.name == "nt" else ("python3" if shutil.which("python3") else "python")
    base_cmd = f"{py_cmd} -B skills/three-tier-memory/scripts/context_guard_hook.py"
    hook_key = "three-tier-memory-context-guard"
    entry = {
        "SessionStart": [
            {
                "type": "command",
                "command": f"{base_cmd} --event SessionStart",
                "timeout": 10,
            }
        ],
        "PreInvocation": [
            {
                "type": "command",
                "command": f"{base_cmd} --event PreInvocation",
                "timeout": 10,
            }
        ],
        "PreToolUse": [
            {
                "matcher": "read_file",
                "hooks": [
                    {
                        "type": "command",
                        "command": f"{base_cmd} --event PreToolUse",
                        "timeout": 10,
                    }
                ],
            },
            {
                "matcher": "run_command",
                "hooks": [
                    {
                        "type": "command",
                        "command": f"{base_cmd} --event PreToolUse",
                        "timeout": 5,
                    }
                ],
            },
        ],
        "Stop": [
            {
                "type": "command",
                "command": f"{base_cmd} --event Stop",
                "timeout": 10,
            }
        ],
    }

    os.makedirs(os.path.dirname(os.path.abspath(hooks_json_path)), exist_ok=True)
    data = {}
    if os.path.isfile(hooks_json_path):
        try:
            with open(hooks_json_path, "r", encoding="utf-8") as f:
                raw = f.read().strip()
                if raw:
                    loaded = json.loads(raw)
                    if isinstance(loaded, dict):
                        data = loaded
        except Exception:
            data = {}

    data[hook_key] = entry
    with open(hooks_json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _load_installer_module(project_root: str):
    install_py = os.path.join(project_root, "installer", "install.py")
    if not os.path.isfile(install_py):
        raise FileNotFoundError(f"Missing installer module: {norm_posix(install_py)}")
    spec = importlib.util.spec_from_file_location("ttm_hub_installer_mod", install_py)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load installer module spec: {norm_posix(install_py)}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sync_payload_desktop_context(project_root: str) -> int:
    """Mirror exact DESKTOP_CONTEXT_RUNTIME_FILES (pure LF) into installer/payload/plugins/desktop-context/."""
    _, _, hub_plugin = get_hub_asset_paths(project_root)
    if not os.path.isdir(hub_plugin):
        raise FileNotFoundError(f"Missing desktop-context plugin source directory: {norm_posix(hub_plugin)}")

    payload_plugin = os.path.join(project_root, "installer", "payload", "plugins", "desktop-context")
    os.makedirs(payload_plugin, exist_ok=True)

    expected_rel_files: Set[str] = set()
    expected_rel_dirs: Set[str] = set()

    for rel_posix in DESKTOP_CONTEXT_RUNTIME_FILES:
        parts = rel_posix.split("/")
        src_file = os.path.join(hub_plugin, *parts)
        if not os.path.isfile(src_file):
            raise FileNotFoundError(f"Missing desktop-context runtime file: {norm_posix(src_file)}")
        with open(src_file, "rb") as f:
            raw_bytes = f.read()
        lf_bytes = raw_bytes.replace(b"\r\n", b"\n")
        if lf_bytes != raw_bytes:
            with open(src_file, "wb") as f:
                f.write(lf_bytes)

        dst_file = os.path.join(payload_plugin, *parts)
        os.makedirs(os.path.dirname(dst_file), exist_ok=True)
        with open(dst_file, "wb") as f:
            f.write(lf_bytes)

        expected_rel_files.add(rel_posix)
        for idx in range(1, len(parts)):
            expected_rel_dirs.add("/".join(parts[:idx]))

    for dirpath, _dirnames, filenames in os.walk(payload_plugin, topdown=False):
        rel_dir = os.path.relpath(dirpath, payload_plugin)
        rel_dir_posix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/").replace("\\", "/")
        for fn in filenames:
            rel_file = fn if not rel_dir_posix else f"{rel_dir_posix}/{fn}"
            if rel_file not in expected_rel_files:
                _unlink_safe(os.path.join(dirpath, fn))
        if rel_dir_posix and rel_dir_posix not in expected_rel_dirs:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass

    return len(expected_rel_files)


def _verify_desktop_context_three_source_sync(project_root: str, zip_path: str) -> None:
    """Enforce 100% SHA-256 identity across plugins/desktop-context, installer/payload mirror, and bundle zip."""
    _, _, hub_plugin = get_hub_asset_paths(project_root)
    payload_plugin = os.path.join(project_root, "installer", "payload", "plugins", "desktop-context")
    if not os.path.isdir(payload_plugin):
        raise RuntimeError(
            f"Missing mirrored desktop-context payload dir: {norm_posix(payload_plugin)} (run --pack to regenerate)"
        )

    expected_set = set(DESKTOP_CONTEXT_RUNTIME_FILES)
    actual_payload_files: Set[str] = set()
    for dirpath, _dirnames, filenames in os.walk(payload_plugin):
        rel_dir = os.path.relpath(dirpath, payload_plugin)
        rel_dir_posix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/").replace("\\", "/")
        for fn in filenames:
            rel_file = fn if not rel_dir_posix else f"{rel_dir_posix}/{fn}"
            actual_payload_files.add(rel_file)

    if actual_payload_files != expected_set:
        missing_p = sorted(expected_set - actual_payload_files)
        extra_p = sorted(actual_payload_files - expected_set)
        raise RuntimeError(
            f"installer/payload/plugins/desktop-context file set mismatch: missing={missing_p}, unexpected={extra_p}"
        )

    with zipfile.ZipFile(zip_path, "r") as zf:
        all_names = zf.namelist()
        if len(all_names) != len(set(all_names)):
            seen: Set[str] = set()
            dups = sorted({n for n in all_names if n in seen or seen.add(n)})  # type: ignore[func-returns-value]
            raise RuntimeError(f"Duplicate entries detected in bundle zip: {dups}")

        for rel_posix in DESKTOP_CONTEXT_RUNTIME_FILES:
            hub_file = os.path.join(hub_plugin, *rel_posix.split("/"))
            payload_file = os.path.join(payload_plugin, *rel_posix.split("/"))
            arcname = f"{BUNDLE_ARCHIVE_PREFIX}/payload/plugins/desktop-context/{rel_posix}"
            if not os.path.isfile(hub_file):
                raise RuntimeError(f"Missing hub desktop-context source file: {norm_posix(hub_file)}")
            if not os.path.isfile(payload_file):
                raise RuntimeError(f"Missing payload mirror file: {norm_posix(payload_file)}")
            with open(hub_file, "rb") as f:
                hub_bytes = f.read()
            with open(payload_file, "rb") as f:
                payload_bytes = f.read()
            zip_bytes = zf.read(arcname)

            if b"\r\n" in payload_bytes:
                raise RuntimeError(f"CRLF detected in payload mirror file: {rel_posix}")
            if b"\r\n" in zip_bytes:
                raise RuntimeError(f"CRLF detected in zip desktop-context entry: {arcname}")

            hub_sha = _sha256_bytes(hub_bytes)
            payload_sha = _sha256_bytes(payload_bytes)
            zip_sha = _sha256_bytes(zip_bytes)
            if not (hub_sha == payload_sha == zip_sha):
                raise RuntimeError(
                    f"Three-source SHA-256 mismatch on desktop-context/{rel_posix}: "
                    f"hub={hub_sha[:12]}, payload={payload_sha[:12]}, zip={zip_sha[:12]}"
                )


def push_hub_to_live(project_root: str, home_dir: str) -> None:
    live_skill, live_rule, live_plugin = get_live_gemini_paths(home_dir)
    hub_skill, hub_rule, hub_plugin = get_hub_asset_paths(project_root)
    live_hooks = os.path.join(home_dir, ".gemini", "config", "hooks.json")

    # Ensure hub tools/ <-> payload scripts/ (including right_brain.py) are synced before live push
    _sync_hub_payload_engines(project_root, hub_skill, "bidirectional_before_push")

    n_skill = _sync_tree_clean(hub_skill, live_skill)
    live_skills_root = os.path.dirname(live_skill)
    hub_skills_root = os.path.dirname(hub_skill)
    extra_synced: List[str] = []
    for skill_name in EXTRA_MANAGED_SKILLS:
        src_extra = os.path.join(hub_skills_root, skill_name)
        dst_extra = os.path.join(live_skills_root, skill_name)
        if os.path.isdir(src_extra):
            cnt = _sync_tree_clean(src_extra, dst_extra)
            extra_synced.append(f"{skill_name}={cnt}")

    os.makedirs(os.path.dirname(live_rule), exist_ok=True)
    shutil.copy2(hub_rule, live_rule)
    _upsert_live_antigravity_hooks(live_hooks)
    n_plugin = _sync_tree_clean(hub_plugin, live_plugin, preserve_top_entries=(".git", ".data", ".env", "node_modules"))

    installer_mod = _load_installer_module(project_root)
    restart_info = installer_mod.restart_resident_desktop_context_sidecar(home_dir)
    restart_msg = (
        f", sidecar_hot_restart={restart_info.get('method')}(pid={restart_info.get('pid')})"
        if isinstance(restart_info, dict) and restart_info.get("restarted")
        else ", sidecar_hot_restart=none"
    )

    extra_msg = f", companion=[{', '.join(extra_synced)}]" if extra_synced else ""
    print(
        f"📤 [--push-live] 已将母仓最新资产推送生效至 ~/.gemini/config: "
        f"skill={n_skill} files{extra_msg}, rule=1 file, hooks=1 file, desktop-context={n_plugin} files{restart_msg}"
    )


def _is_exec_unix_script(filename: str) -> bool:
    return filename.endswith(".sh") or filename.startswith("pre-commit")


def _sync_dist_readme(project_root: str) -> str:
    src_readme = os.path.join(project_root, "installer", "README.md")
    if not os.path.isfile(src_readme):
        raise FileNotFoundError(f"Missing installer README source: {norm_posix(src_readme)}")
    dist_dir = os.path.join(project_root, "dist")
    os.makedirs(dist_dir, exist_ok=True)
    dst_readme = os.path.join(dist_dir, "README.md")
    with open(src_readme, "rb") as f:
        raw_bytes = f.read().replace(b"\r\n", b"\n")
    with open(dst_readme, "wb") as f:
        f.write(raw_bytes)
    return dst_readme


def _verify_dist_readme_mirror(project_root: str) -> None:
    src_readme = os.path.join(project_root, "installer", "README.md")
    dist_readme = os.path.join(project_root, "dist", "README.md")
    if not os.path.isfile(src_readme):
        raise RuntimeError(f"Missing installer README source: {norm_posix(src_readme)}")
    if not os.path.isfile(dist_readme):
        raise RuntimeError(
            f"Missing mirrored dist/README.md: {norm_posix(dist_readme)} (run --pack to regenerate)"
        )
    with open(src_readme, "rb") as f:
        src_bytes = f.read()
    with open(dist_readme, "rb") as f:
        dist_bytes = f.read()
    if b"\r\n" in src_bytes:
        raise RuntimeError("CRLF detected in installer/README.md; expected pure LF")
    if b"\r\n" in dist_bytes:
        raise RuntimeError("CRLF detected in dist/README.md; expected pure LF")
    if dist_bytes != src_bytes:
        raise RuntimeError(
            f"dist/README.md is out of sync with installer/README.md "
            f"(dist={len(dist_bytes)}B vs installer={len(src_bytes)}B); run --pack to resync"
        )


def pack_universal_bundle(project_root: str) -> str:
    installer_dir = os.path.join(project_root, "installer")
    if not os.path.isdir(installer_dir):
        raise FileNotFoundError(f"Missing installer source directory: {norm_posix(installer_dir)}")

    hub_skill, _, hub_plugin = get_hub_asset_paths(project_root)
    if not os.path.isdir(hub_plugin):
        raise FileNotFoundError(f"Missing desktop-context plugin source directory: {norm_posix(hub_plugin)}")
    _sync_hub_payload_engines(project_root, hub_skill, "bidirectional_before_push")
    _sync_payload_desktop_context(project_root)
    _sync_dist_readme(project_root)

    dist_dir = os.path.join(project_root, "dist")
    os.makedirs(dist_dir, exist_ok=True)
    zip_path = os.path.join(dist_dir, BUNDLE_ZIP_NAME)

    entries: List[Tuple[str, str, bool]] = []
    seen_arcnames: Set[str] = set()
    payload_dc_prefix = "payload/plugins/desktop-context/"
    for dirpath, dirnames, filenames in os.walk(installer_dir):
        dirnames[:] = [d for d in sorted(dirnames) if d not in IGNORE_DIR_NAMES]
        for fn in sorted(filenames):
            if _should_skip_file(fn):
                continue
            abs_p = os.path.join(dirpath, fn)
            rel_p = os.path.relpath(abs_p, installer_dir).replace(os.sep, "/")
            if rel_p == "payload/plugins/desktop-context" or rel_p.startswith(payload_dc_prefix):
                continue
            arcname = f"{BUNDLE_ARCHIVE_PREFIX}/{rel_p}"
            if arcname not in seen_arcnames:
                seen_arcnames.add(arcname)
                entries.append((abs_p, arcname, _is_exec_unix_script(fn)))

    # Single-source embed desktop-context runtime whitelist directly from hub plugins/desktop-context/
    for rel_posix in DESKTOP_CONTEXT_RUNTIME_FILES:
        abs_p = os.path.join(hub_plugin, *rel_posix.split("/"))
        if not os.path.isfile(abs_p):
            raise FileNotFoundError(f"Missing desktop-context runtime file: {norm_posix(abs_p)}")
        arcname = f"{BUNDLE_ARCHIVE_PREFIX}/payload/plugins/desktop-context/{rel_posix}"
        if arcname not in seen_arcnames:
            seen_arcnames.add(arcname)
            entries.append((abs_p, arcname, _is_exec_unix_script(os.path.basename(abs_p))))

    entries.sort(key=lambda item: item[1])

    dc_arc_prefix = f"{BUNDLE_ARCHIVE_PREFIX}/payload/plugins/desktop-context/"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for abs_p, arcname, is_exec in entries:
            with open(abs_p, "rb") as f:
                raw_bytes = f.read()
            if is_exec or arcname.startswith(dc_arc_prefix):
                raw_bytes = raw_bytes.replace(b"\r\n", b"\n")
            zinfo = zipfile.ZipInfo(filename=arcname, date_time=DETERMINISTIC_ZIP_TIME)
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zinfo.create_system = 3  # Unix permissions metadata
            unix_mode = 0o100755 if is_exec else 0o100644
            zinfo.external_attr = unix_mode << 16
            zf.writestr(zinfo, raw_bytes)

    size_kb = os.path.getsize(zip_path) / 1024.0
    print(
        f"📦 [--pack] 已生成通用安装包: dist/{BUNDLE_ZIP_NAME} "
        f"({len(entries)} 个文件 | {size_kb:.1f} KB | 含 desktop-context 物理镜像与 zip {len(DESKTOP_CONTEXT_RUNTIME_FILES)} 文件 | 已同步 dist/README.md | .sh & pre-commit* 纯 LF + 0o100755)"
    )
    return zip_path


def _audit_privacy_and_archive_invariants(project_root: str, zip_path: str, home_dir: str) -> None:
    current_user = os.path.basename(os.path.normpath(home_dir))
    user_token = current_user.lower() if len(current_user) >= 3 else ""

    if not os.path.isfile(zip_path):
        raise FileNotFoundError(f"Bundle zip not found for verification: {norm_posix(zip_path)}")

    plugin_prefix = f"{BUNDLE_ARCHIVE_PREFIX}/payload/plugins/desktop-context/"
    plugin_members: Set[str] = set()

    with zipfile.ZipFile(zip_path, "r") as zf:
        exec_checked = 0
        for info in zf.infolist():
            base_fn = os.path.basename(info.filename)
            data = zf.read(info.filename)
            if info.filename.startswith(plugin_prefix):
                rel_plugin = info.filename[len(plugin_prefix):]
                plugin_members.add(rel_plugin)
                if info.create_system != 3 or (info.external_attr >> 16) != 0o100644:
                    raise RuntimeError(
                        f"desktop-context archive metadata mismatch on {info.filename}: "
                        f"create_system={info.create_system}, mode={oct(info.external_attr >> 16)}"
                    )
            if _is_exec_unix_script(base_fn):
                mode = info.external_attr >> 16
                if mode != 0o100755:
                    raise RuntimeError(f"Archive permission mismatch on {info.filename}: got {oct(mode)}, expected 0o100755")
                if b"\r\n" in data:
                    raise RuntimeError(f"CRLF detected in Unix executable script inside zip: {info.filename}")
                exec_checked += 1

            if user_token and not base_fn.endswith((".png", ".jpg", ".gif", ".ico")):
                txt_low = data.decode("utf-8", errors="ignore").lower()
                if f"users/{user_token}" in txt_low or f"users\\{user_token}" in txt_low or f"home/{user_token}" in txt_low:
                    raise RuntimeError(f"Privacy leak detected in bundle member: {info.filename}")

    expected_plugin_set = set(DESKTOP_CONTEXT_RUNTIME_FILES)
    if plugin_members != expected_plugin_set:
        missing_p = sorted(expected_plugin_set - plugin_members)
        extra_p = sorted(plugin_members - expected_plugin_set)
        raise RuntimeError(
            f"desktop-context zip whitelist mismatch: missing={missing_p}, unexpected={extra_p}"
        )

    if exec_checked < 2:
        raise RuntimeError(f"Expected >= 2 executable Unix scripts (.sh / pre-commit*), found {exec_checked}")

    # Scan hub source directories for personal path leaks as well
    for sub in ("installer", "plugins", "tools", "docs"):
        sub_dir = os.path.join(project_root, sub)
        if not os.path.isdir(sub_dir):
            continue
        for dp, dn, filenames in os.walk(sub_dir):
            dn[:] = [d for d in dn if d not in IGNORE_DIR_NAMES]
            for fn in filenames:
                if _should_skip_file(fn) or fn.endswith((".png", ".svg", ".zip")):
                    continue
                p = os.path.join(dp, fn)
                if user_token:
                    txt_low = open(p, "r", encoding="utf-8", errors="ignore").read().lower()
                    if f"users/{user_token}" in txt_low or f"users\\{user_token}" in txt_low or f"home/{user_token}" in txt_low:
                        rel_p = os.path.relpath(p, project_root).replace(os.sep, "/")
                        raise RuntimeError(f"Privacy path leak detected in hub file: {rel_p}")


def verify_universal_bundle(project_root: str, zip_path: str, home_dir: str) -> None:
    _audit_privacy_and_archive_invariants(project_root, zip_path, home_dir)
    _verify_dist_readme_mirror(project_root)
    _verify_desktop_context_three_source_sync(project_root, zip_path)

    with tempfile.TemporaryDirectory(prefix="ttm_hub_verify_") as tmp_root:
        extract_dir = os.path.join(tmp_root, "unpacked")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        bundle_dir = os.path.join(extract_dir, BUNDLE_ARCHIVE_PREFIX)
        install_py = os.path.join(bundle_dir, "install.py")
        install_ps1 = os.path.join(bundle_dir, "install_windows.ps1")

        # Isolate Right-Brain federation, config & dashboard workspace registry inside tmp_root (never touch host ~/.gemini/)
        sandbox_fed_root = os.path.join(tmp_root, "mock_federation_root")
        sandbox_rb_cfg = os.path.join(tmp_root, "mock_right_brain_config.json")
        sandbox_ws_reg = os.path.join(tmp_root, "mock_ws_registry.json")
        sandbox_env = os.environ.copy()
        sandbox_env["TTM_FEDERATION_ROOT"] = sandbox_fed_root
        sandbox_env["TTM_RIGHT_BRAIN_CONFIG"] = sandbox_rb_cfg
        sandbox_env["TTM_DASHBOARD_REGISTRY_PATH"] = sandbox_ws_reg
        for _k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
            sandbox_env.pop(_k, None)

        # 1. 7-Agent Full Smoke Test + Project Scaffold + MCP Binding + desktop-context Auto-Install
        sandbox_home = os.path.join(tmp_root, "mock_home_all")
        sandbox_proj = os.path.join(tmp_root, "mock_proj")
        os.makedirs(sandbox_home, exist_ok=True)
        os.makedirs(sandbox_proj, exist_ok=True)

        # Pre-seed Antigravity config.json with desktop-context disabled & another plugin disabled
        sandbox_ag_cfg_dir = os.path.join(sandbox_home, ".gemini", "config")
        os.makedirs(sandbox_ag_cfg_dir, exist_ok=True)
        sandbox_ag_cfg = os.path.join(sandbox_ag_cfg_dir, "config.json")
        with open(sandbox_ag_cfg, "w", encoding="utf-8", newline="\n") as f:
            json.dump(
                {
                    "plugins": {
                        "desktop-context": {"enabled": False},
                        "other-plugin": {"enabled": False},
                    }
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
            f.write("\n")

        # Pre-seed an unrelated user sibling skill to guarantee install & --uninstall never touch it
        sandbox_user_skill = os.path.join(sandbox_ag_cfg_dir, "skills", "user-custom-keep", "SKILL.md")
        os.makedirs(os.path.dirname(sandbox_user_skill), exist_ok=True)
        with open(sandbox_user_skill, "w", encoding="utf-8", newline="\n") as f:
            f.write("---\nname: user-custom-keep\ndescription: unrelated user skill\n---\n")

        cmd_all = [
            sys.executable,
            "-B",
            install_py,
            "--agents",
            "all",
            "--home",
            sandbox_home,
            "--init-project",
            sandbox_proj,
            "--bind-mcp",
            sandbox_proj,
            "--yes",
        ]
        res_all = subprocess.run(
            cmd_all,
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_all.returncode != 0:
            raise RuntimeError(
                f"7-agent install.py smoke test failed (rc={res_all.returncode}):\n"
                f"{res_all.stdout}\n{res_all.stderr}"
            )

        ag_plugin_root = os.path.join(sandbox_home, ".gemini", "config", "plugins", "desktop-context")
        expected_artifacts = [
            os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "scripts", "context_guard_hook.py"),
            os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "scripts", "seal_memory.py"),
            os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "scripts", "right_brain.py"),
            os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "scripts", "memory_dashboard.py"),
            os.path.join(sandbox_home, ".gemini", "config", "skills", "auto-swarm", "SKILL.md"),
            os.path.join(sandbox_home, ".gemini", "config", "rules", "context-routing.md"),
            os.path.join(sandbox_home, ".gemini", "config", "hooks.json"),
            *[os.path.join(ag_plugin_root, *rel.split("/")) for rel in DESKTOP_CONTEXT_RUNTIME_FILES],
            os.path.join(sandbox_home, ".claude", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".claude", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home, ".claude", "CLAUDE.md"),
            os.path.join(sandbox_home, ".codex", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".codex", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home, ".codex", "AGENTS.md"),
            os.path.join(sandbox_home, ".gemini", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".gemini", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home, ".gemini", "GEMINI.md"),
            os.path.join(sandbox_home, ".cursor", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".cursor", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home, ".cursor", "rules", "context-routing.mdc"),
            os.path.join(sandbox_home, ".config", "opencode", "skills", "three-tier-memory", "SKILL.md"),
            os.path.join(sandbox_home, ".config", "opencode", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home, ".config", "opencode", "AGENTS.md"),
            os.path.join(sandbox_home, ".deepseek-harness", "deepseek_harness_adapter.py"),
            os.path.join(sandbox_home, ".deepseek-harness", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_proj, "PROJECT_HANDOVER.md"),
            os.path.join(sandbox_proj, ".memory_cache", "hippocampus.db"),
            os.path.join(sandbox_proj, "tools", "memory_seal.py"),
            os.path.join(sandbox_proj, "tools", "right_brain.py"),
            os.path.join(sandbox_proj, "tools", "memory_dashboard.py"),
            os.path.join(sandbox_proj, "tools", "neural_mcp_server.py"),
        ]
        missing = [norm_posix(p) for p in expected_artifacts if not os.path.isfile(p)]
        if missing:
            raise RuntimeError(f"7-agent smoke test missing expected outputs: {missing}")
        if not os.path.isfile(sandbox_user_skill):
            raise RuntimeError("7-agent install unexpectedly removed unrelated sibling skill user-custom-keep")

        # Verify Antigravity config.json re-enabled desktop-context without touching other-plugin
        with open(sandbox_ag_cfg, "r", encoding="utf-8") as f:
            cfg_after = json.load(f)
        if cfg_after.get("plugins", {}).get("desktop-context", {}).get("enabled") is not True:
            raise RuntimeError(f"Expected desktop-context.enabled to be restored to True, got: {cfg_after}")
        if cfg_after.get("plugins", {}).get("other-plugin", {}).get("enabled") is not False:
            raise RuntimeError(f"Unexpected mutation on other-plugin in config.json: {cfg_after}")

        # Verify memory_dashboard.locate_dashboard_html() hits real installed index.html (both Antigravity & non-Antigravity)
        dash_env_ag = sandbox_env.copy()
        dash_env_ag.pop("TTM_DASHBOARD_HTML_PATH", None)
        dash_env_ag["ANTIGRAVITY_GEMINI_DIR"] = os.path.join(sandbox_home, ".gemini")
        ag_scripts_dir = os.path.join(sandbox_home, ".gemini", "config", "skills", "three-tier-memory", "scripts")
        exp_ag_html = os.path.abspath(os.path.join(ag_plugin_root, "sidecars", "context", "index.html"))
        res_dash_ag = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import os, sys; sys.path.insert(0, sys.argv[1]); import memory_dashboard as md; "
                "got = md.locate_dashboard_html(); "
                "assert got and os.path.normcase(os.path.abspath(got)) == os.path.normcase(os.path.abspath(sys.argv[2])), f'got={got!r} exp={sys.argv[2]!r}'",
                ag_scripts_dir,
                exp_ag_html,
            ],
            env=dash_env_ag,
            stdin=subprocess.DEVNULL,
            timeout=15,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_dash_ag.returncode != 0:
            raise RuntimeError(f"Antigravity locate_dashboard_html() check failed:\n{res_dash_ag.stdout}\n{res_dash_ag.stderr}")

        dash_env_claude = sandbox_env.copy()
        dash_env_claude.pop("TTM_DASHBOARD_HTML_PATH", None)
        dash_env_claude["ANTIGRAVITY_GEMINI_DIR"] = os.path.join(tmp_root, "isolated_empty_gemini")
        claude_scripts_dir = os.path.join(sandbox_home, ".claude", "skills", "three-tier-memory", "scripts")
        exp_claude_html = os.path.abspath(
            os.path.join(sandbox_home, ".claude", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html")
        )
        res_dash_claude = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import os, sys; sys.path.insert(0, sys.argv[1]); import memory_dashboard as md; "
                "got = md.locate_dashboard_html(); "
                "assert got and os.path.normcase(os.path.abspath(got)) == os.path.normcase(os.path.abspath(sys.argv[2])), f'got={got!r} exp={sys.argv[2]!r}'",
                claude_scripts_dir,
                exp_claude_html,
            ],
            env=dash_env_claude,
            stdin=subprocess.DEVNULL,
            timeout=15,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_dash_claude.returncode != 0:
            raise RuntimeError(f"Claude Code locate_dashboard_html() check failed:\n{res_dash_claude.stdout}\n{res_dash_claude.stderr}")

        # Verify deployed neural_mcp_server.py tools/list & DeepSeek adapter expose Right-Brain tools
        mcp_check_code = (
            "import json, os, subprocess, sys\n"
            "proj, adapter_dir, exp_cfg = sys.argv[1], sys.argv[2], sys.argv[3]\n"
            "req = '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{}}\\n'\n"
            "req += '{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\",\"params\":{}}\\n'\n"
            "p = subprocess.run([sys.executable, '-B', os.path.join(proj, 'tools', 'neural_mcp_server.py'), '--project-root', proj],\n"
            "                   input=req, timeout=20, capture_output=True, text=True, encoding='utf-8')\n"
            "assert p.returncode == 0, p.stderr\n"
            "lines = [json.loads(x) for x in p.stdout.splitlines() if x.strip()]\n"
            "names = {t['name'] for t in lines[-1]['result']['tools']}\n"
            "req_rb = {'right_brain_memorize', 'right_brain_recall', 'right_brain_federation'}\n"
            "assert req_rb.issubset(names), f'Missing Right-Brain MCP tools: {names}'\n"
            "sys.path.insert(0, adapter_dir)\n"
            "import deepseek_harness_adapter as dsa\n"
            "ds_names = {t['function']['name'] for t in dsa.get_deepseek_tools()}\n"
            "assert req_rb.issubset(ds_names), f'Missing DeepSeek Right-Brain schemas: {ds_names}'\n"
            "st = json.loads(dsa.dispatch_memory_tool('right_brain_federation', {'action': 'status'}, project_root=proj))\n"
            "assert st.get('scope', {}).get('mode') == 'local', st\n"
            "assert os.path.abspath(st.get('embedding', {}).get('config_path', '')) == os.path.abspath(exp_cfg), st\n"
        )
        res_mcp_rb = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                mcp_check_code,
                sandbox_proj,
                os.path.join(sandbox_home, ".deepseek-harness"),
                sandbox_rb_cfg,
            ],
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_mcp_rb.returncode != 0:
            raise RuntimeError(
                f"Right-Brain MCP tools/list & DeepSeek smoke test failed (rc={res_mcp_rb.returncode}):\n"
                f"{res_mcp_rb.stdout}\n{res_mcp_rb.stderr}"
            )

        # Verify full tools/tests unit test suite in isolated sandbox
        tools_test_dir = os.path.join(project_root, "tools", "tests")
        if os.path.isdir(tools_test_dir):
            res_rb_ut = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tools/tests", "-q"],
                cwd=project_root,
                env=sandbox_env,
                stdin=subprocess.DEVNULL,
                timeout=120,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res_rb_ut.returncode != 0:
                raise RuntimeError(
                    f"Right-Brain unit tests (tools/tests) failed (rc={res_rb_ut.returncode}):\n"
                    f"{res_rb_ut.stdout}\n{res_rb_ut.stderr}"
                )

        # Verify hooks.json structure & zero personal path leakage
        import sqlite3

        hooks_json_file = os.path.join(sandbox_home, ".gemini", "config", "hooks.json")
        hooks_raw = open(hooks_json_file, "r", encoding="utf-8").read()
        hooks_obj = json.loads(hooks_raw)
        guard_cfg = hooks_obj.get("three-tier-memory-context-guard")
        if not isinstance(guard_cfg, dict):
            raise RuntimeError("hooks.json missing top-level key 'three-tier-memory-context-guard'")
        for ev_key in ("SessionStart", "PreInvocation", "PreToolUse", "Stop"):
            if ev_key not in guard_cfg or not isinstance(guard_cfg[ev_key], list) or not guard_cfg[ev_key]:
                raise RuntimeError(f"hooks.json missing event handler array: {ev_key}")
        pre_matchers = [m.get("matcher") for m in guard_cfg["PreToolUse"] if isinstance(m, dict)]
        if guard_cfg["PreToolUse"][0].get("matcher") != "read_file" or "run_command" not in pre_matchers:
            raise RuntimeError(
                f"hooks.json PreToolUse must contain 'read_file' and 'run_command' matchers: {pre_matchers}"
            )

        # End-to-end 6-case subprocess smoke test for context_guard_hook.py (protobuf SQLite + SESSION_RELAY.md + Stop auto-relay)
        def _pb_varint(n: int) -> bytes:
            if n < 0:
                n &= (1 << 64) - 1
            out = bytearray()
            while True:
                b = n & 0x7F
                n >>= 7
                if n:
                    out.append(b | 0x80)
                else:
                    out.append(b)
                    return bytes(out)

        def _pb_int(fn: int, val: int) -> bytes:
            return _pb_varint((fn << 3) | 0) + _pb_varint(val)

        def _pb_bytes(fn: int, buf: bytes) -> bytes:
            return _pb_varint((fn << 3) | 2) + _pb_varint(len(buf)) + buf

        mock_db_dir = os.path.join(tmp_root, "mock_conv_dbs")
        os.makedirs(mock_db_dir, exist_ok=True)

        def _make_conv_db(cid: str, total_tokens: int, budget: int = 256_000, compacted_after_gen: bool = False) -> str:
            db_p = os.path.join(mock_db_dir, f"{cid}.db")
            sys_tok = 25_000
            chat_tok = max(0, total_tokens - sys_tok)
            grp_sys = _pb_int(2, 1) + _pb_int(4, sys_tok)
            item_user = _pb_bytes(1, b"0: USER_INPUT") + _pb_int(3, chat_tok)
            grp_chat = _pb_int(2, 7) + _pb_int(4, chat_tok) + _pb_bytes(5, item_user)
            breakdown = _pb_bytes(1, grp_sys) + _pb_bytes(1, grp_chat)
            cwm = _pb_bytes(3, breakdown) + _pb_int(4, budget)
            chat_start = _pb_int(2, -1) + _pb_bytes(10, cwm)
            gen_blob = _pb_bytes(1, _pb_bytes(9, chat_start))

            conn = sqlite3.connect(db_p)
            try:
                conn.execute(
                    "CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_type INTEGER, status INTEGER, metadata BLOB, step_payload BLOB)"
                )
                conn.execute("CREATE TABLE gen_metadata (idx INTEGER PRIMARY KEY, data BLOB)")
                u_payload = _pb_int(1, 14) + _pb_int(4, 3) + _pb_bytes(19, _pb_bytes(2, b"implement feature"))
                conn.execute("INSERT INTO steps VALUES (0, 14, 3, ?, ?)", (b"", u_payload))
                if compacted_after_gen:
                    ck_inner = _pb_int(1, 0) + _pb_bytes(4, b"compact") + _pb_bytes(5, b"summary after compaction")
                    ck_payload = _pb_int(1, 23) + _pb_int(4, 3) + _pb_bytes(30, ck_inner)
                    conn.execute("INSERT INTO steps VALUES (1, 23, 3, ?, ?)", (b"", ck_payload))
                conn.execute("INSERT INTO gen_metadata VALUES (0, ?)", (gen_blob,))
                conn.commit()
            finally:
                conn.close()
            return cid

        mock_relay_dir = os.path.join(tmp_root, "mock_relay_state")
        hook_cwd = os.path.join(sandbox_home, ".gemini", "config")
        hook_rel_script = os.path.join("skills", "three-tier-memory", "scripts", "context_guard_hook.py")
        hook_env = sandbox_env.copy()
        hook_env["TTM_CONV_DB_DIR"] = mock_db_dir
        hook_env["TTM_RELAY_STATE_DIR"] = mock_relay_dir
        hook_env["TTM_DASHBOARD_REGISTRY_PATH"] = os.path.join(tmp_root, "mock_ws_registry.json")

        def _invoke_hook(event_name: str, stdin_obj: dict) -> dict:
            proc = subprocess.run(
                [sys.executable, "-B", hook_rel_script, "--event", event_name],
                cwd=hook_cwd,
                env=hook_env,
                input=json.dumps(stdin_obj, ensure_ascii=False),
                timeout=30,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Hook {event_name} exited {proc.returncode}: {proc.stderr}")
            return json.loads(proc.stdout.strip() or "{}")

        # Case 1: 100k -> allow
        cid_100k = _make_conv_db("conv-100k", 100_000)
        out_100k = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": cid_100k,
                "toolCall": {"name": "read_file", "args": {"Path": "/repo/src/core.py", "StartLine": 1, "EndLine": 400}},
            },
        )
        if out_100k.get("decision") != "allow":
            raise RuntimeError(f"Hook smoke case 1 (100k allow) failed: {out_100k}")

        # Case 2: 195k -> PreInvocation injects context gauge warning
        cid_195k = _make_conv_db("conv-195k", 195_000)
        out_195k = _invoke_hook("PreInvocation", {"conversationId": cid_195k, "workspacePaths": [sandbox_proj]})
        inj_195k = json.dumps(out_195k, ensure_ascii=False)
        if "injectSteps" not in out_195k or "195.0k" not in inj_195k or "SESSION_RELAY.md" not in inj_195k:
            raise RuntimeError(f"Hook smoke case 2 (195k PreInvocation warning) failed: {out_195k}")

        # Case 3: 220k -> PreToolUse denies 400-line read_file, allows 30-line narrow slice
        cid_220k = _make_conv_db("conv-220k", 220_000)
        out_220k_wide = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": cid_220k,
                "toolCall": {"name": "read_file", "args": {"Path": "/repo/src/core.py", "StartLine": 1, "EndLine": 400}},
            },
        )
        out_220k_narrow = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": cid_220k,
                "toolCall": {"name": "read_file", "args": {"Path": "/repo/src/core.py", "StartLine": 10, "EndLine": 39}},
            },
        )
        if out_220k_wide.get("decision") != "deny" or out_220k_narrow.get("decision") != "allow":
            raise RuntimeError(
                f"Hook smoke case 3 (220k wide=deny / narrow=allow) failed: wide={out_220k_wide}, narrow={out_220k_narrow}"
            )

        # Case 4: SessionStart detects .memory_cache/SESSION_RELAY.md and injects relay prompt
        relay_file = os.path.join(sandbox_proj, ".memory_cache", "SESSION_RELAY.md")
        with open(relay_file, "w", encoding="utf-8", newline="\n") as rf:
            rf.write("# Session Relay\n- Target: Stage 2\n- Remaining: tools/router.py L10..L50\n")
        out_relay = _invoke_hook(
            "SessionStart",
            {"conversationId": cid_100k, "workspacePaths": [sandbox_proj]},
        )
        os.remove(relay_file)
        inj_relay = json.dumps(out_relay, ensure_ascii=False)
        if "injectSteps" not in out_relay or "SESSION_RELAY.consumed.md" not in inj_relay:
            raise RuntimeError(f"Hook smoke case 4 (SessionStart SESSION_RELAY.md) failed: {out_relay}")

        # Case 5: Post-compaction STEP_CHECKPOINT resets watermark (no false-positive block!)
        cid_compacted = _make_conv_db("conv-compacted", 225_000, compacted_after_gen=True)
        out_post_ck = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": cid_compacted,
                "toolCall": {"name": "read_file", "args": {"Path": "/repo/src/core.py", "StartLine": 1, "EndLine": 400}},
            },
        )
        out_post_ck_inv = _invoke_hook("PreInvocation", {"conversationId": cid_compacted})
        if out_post_ck.get("decision") != "allow" or out_post_ck_inv != {}:
            raise RuntimeError(
                f"Hook smoke case 5 (post-STEP_CHECKPOINT reset) failed: tool={out_post_ck}, inv={out_post_ck_inv}"
            )

        # Case 6: Stop auto-relay queue, USER_CANCELED guard, fingerprint idempotency & human hop reset
        with open(relay_file, "w", encoding="utf-8", newline="\n") as rf:
            rf.write("<!-- AUTO_RELAY: READY -->\n# 阶段测试目标\n- Remaining: tools/sync_and_pack.py\n")
        relay_state_file = os.path.join(mock_relay_dir, "relay_state.json")
        out_stop_cancel = _invoke_hook(
            "Stop",
            {
                "conversationId": cid_100k,
                "workspacePaths": [sandbox_proj],
                "terminationReason": "USER_CANCELED",
                "fullyIdle": True,
            },
        )
        if out_stop_cancel != {}:
            raise RuntimeError(f"Hook smoke case 6 (USER_CANCELED output) failed: {out_stop_cancel}")
        if os.path.isfile(relay_state_file):
            with open(relay_state_file, "r", encoding="utf-8") as rsf:
                st_cancel = json.load(rsf)
            if st_cancel.get("jobs"):
                raise RuntimeError(f"Hook smoke case 6 (USER_CANCELED must not enqueue job) failed: {st_cancel}")

        stop_ok_payload = {
            "conversationId": cid_100k,
            "workspacePaths": [sandbox_proj],
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": True,
        }
        out_stop_ok = _invoke_hook("Stop", stop_ok_payload)
        if out_stop_ok != {} or not os.path.isfile(relay_state_file):
            raise RuntimeError(f"Hook smoke case 6 (Stop NO_TOOL_CALL enqueue) failed: out={out_stop_ok}")
        with open(relay_state_file, "r", encoding="utf-8") as rsf:
            st_enq = json.load(rsf)
        enq_jobs = st_enq.get("jobs") or []
        if (
            len(enq_jobs) != 1
            or enq_jobs[0].get("status") != "pending"
            or enq_jobs[0].get("hopIndex") != 1
        ):
            raise RuntimeError(f"Hook smoke case 6 (Stop pending job assertion) failed: {st_enq}")

        out_stop_dup = _invoke_hook("Stop", stop_ok_payload)
        with open(relay_state_file, "r", encoding="utf-8") as rsf:
            st_dup = json.load(rsf)
        if out_stop_dup != {} or len(st_dup.get("jobs") or []) != 1:
            raise RuntimeError(f"Hook smoke case 6 (Stop fingerprint idempotency) failed: {st_dup}")

        ws_key_test = st_dup["jobs"][0]["workspaceKey"]
        st_dup["workspaces"][ws_key_test]["current_hops"] = 2
        st_dup["workspaces"][ws_key_test]["paused_hop_limit"] = True
        with open(relay_state_file, "w", encoding="utf-8", newline="\n") as rsf:
            json.dump(st_dup, rsf, ensure_ascii=False, indent=2)

        _invoke_hook(
            "PreInvocation",
            {
                "conversationId": cid_100k,
                "workspacePaths": [sandbox_proj],
                "lastUserInput": "人工介入新指令",
            },
        )
        with open(relay_state_file, "r", encoding="utf-8") as rsf:
            st_reset = json.load(rsf)
        if st_reset["workspaces"][ws_key_test].get("current_hops") != 0:
            raise RuntimeError(f"Hook smoke case 6 (human PreInvocation hop reset) failed: {st_reset}")
        os.remove(relay_file)

        # Case 7: PreToolUse(run_command) physical non-TTY stdin hang guard & 180s default watchdog
        out_rc_rg = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": "subagent-no-db",
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "CommandLine": 'rg -n -g *.rb "def .*rebuild_axis_grid_for_scale"',
                        "WaitMsBeforeAsync": 5000,
                    },
                },
            },
        )
        if out_rc_rg.get("decision") != "deny" or not out_rc_rg.get("reason"):
            raise RuntimeError(f"Hook smoke case 7a (rg non-TTY deny) failed: {out_rc_rg}")

        out_rc_echo = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": "subagent-no-db",
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "CommandLine": "echo hello",
                        "WaitMsBeforeAsync": 5000,
                    },
                },
            },
        )
        if out_rc_echo.get("decision") != "allow" or out_rc_echo.get("overwrite") != {
            "NotificationTimeoutSeconds": 180
        }:
            raise RuntimeError(f"Hook smoke case 7b (run_command 180s watchdog overwrite) failed: {out_rc_echo}")

        out_rc_explicit = _invoke_hook(
            "PreToolUse",
            {
                "conversationId": "subagent-no-db",
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "CommandLine": "echo hello",
                        "WaitMsBeforeAsync": 5000,
                        "NotificationTimeoutSeconds": 60,
                    },
                },
            },
        )
        if out_rc_explicit != {"decision": "allow"}:
            raise RuntimeError(
                f"Hook smoke case 7c (run_command explicit timeout must return decision=allow) failed: {out_rc_explicit}"
            )

        rule_check_targets = [
            os.path.join(sandbox_home, ".gemini", "config", "rules", "context-routing.md"),
            os.path.join(sandbox_home, ".claude", "CLAUDE.md"),
            os.path.join(sandbox_home, ".codex", "AGENTS.md"),
            os.path.join(sandbox_home, ".gemini", "GEMINI.md"),
            os.path.join(sandbox_home, ".cursor", "rules", "context-routing.mdc"),
            os.path.join(sandbox_home, ".config", "opencode", "AGENTS.md"),
            os.path.join(sandbox_proj, ".agents", "rules", "neural-memory-router.md"),
        ]
        for r_path in rule_check_targets:
            r_txt = open(r_path, "r", encoding="utf-8", errors="replace").read()
            if (
                "PARTIAL_HANDOVER" not in r_txt
                or "1,200" not in r_txt
                or "plan_execute_protocol" not in r_txt
                or "SESSION_RELAY.md" not in r_txt
            ):
                raise RuntimeError(
                    f"Hard arithmetic budget / PARTIAL_HANDOVER / plan_execute_protocol / SESSION_RELAY.md contract missing in {norm_posix(r_path)}"
                )

        # 1b. Verify --no-context-monitor skips plugin & standalone Web UI asset
        sandbox_home_nocm = os.path.join(tmp_root, "mock_home_no_cm")
        os.makedirs(sandbox_home_nocm, exist_ok=True)
        res_nocm = subprocess.run(
            [
                sys.executable,
                "-B",
                install_py,
                "--agents",
                "antigravity,claude",
                "--home",
                sandbox_home_nocm,
                "--no-context-monitor",
                "--yes",
            ],
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_nocm.returncode != 0:
            raise RuntimeError(f"--no-context-monitor smoke test failed:\n{res_nocm.stdout}\n{res_nocm.stderr}")
        if os.path.exists(os.path.join(sandbox_home_nocm, ".gemini", "config", "plugins", "desktop-context")):
            raise RuntimeError("--no-context-monitor should not install Antigravity desktop-context plugin")
        if os.path.exists(
            os.path.join(sandbox_home_nocm, ".claude", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html")
        ):
            raise RuntimeError("--no-context-monitor should not install Claude standalone dashboard index.html")

        # 1c. Verify in-place upgrade preserves .data / .env and --uninstall cleans desktop-context cleanly
        preserve_data_file = os.path.join(ag_plugin_root, ".data", "relay_state.json")
        preserve_env_file = os.path.join(ag_plugin_root, ".env")
        os.makedirs(os.path.dirname(preserve_data_file), exist_ok=True)
        with open(preserve_data_file, "w", encoding="utf-8") as f:
            f.write('{"keep": true}\n')
        with open(preserve_env_file, "w", encoding="utf-8") as f:
            f.write("KEEP=1\n")
        res_reinstall = subprocess.run(
            [sys.executable, "-B", install_py, "--agents", "antigravity", "--home", sandbox_home, "--yes"],
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_reinstall.returncode != 0 or not os.path.isfile(preserve_data_file) or not os.path.isfile(preserve_env_file):
            raise RuntimeError("In-place desktop-context upgrade failed to preserve .data/.env runtime entries")

        res_uninst = subprocess.run(
            [sys.executable, "-B", install_py, "--agents", "all", "--home", sandbox_home, "--uninstall", "--yes"],
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_uninst.returncode != 0:
            raise RuntimeError(f"--uninstall smoke test failed:\n{res_uninst.stdout}\n{res_uninst.stderr}")
        if os.path.exists(ag_plugin_root):
            raise RuntimeError(f"--uninstall failed to remove desktop-context plugin dir: {norm_posix(ag_plugin_root)}")
        sandbox_auto_swarm_dir = os.path.join(sandbox_home, ".gemini", "config", "skills", "auto-swarm")
        if os.path.exists(sandbox_auto_swarm_dir):
            raise RuntimeError(f"--uninstall failed to remove auto-swarm skill dir: {norm_posix(sandbox_auto_swarm_dir)}")
        if not os.path.isfile(sandbox_user_skill):
            raise RuntimeError("--uninstall unexpectedly removed unrelated sibling skill user-custom-keep")
        if os.path.exists(os.path.join(sandbox_home, ".claude", "skills", "three-tier-memory")):
            raise RuntimeError("--uninstall failed to remove Claude skill dir (and embedded index.html)")

        # 1d. Live-Upgrade Smoke Test: Legacy 4-Option Running Sidecar -> v3.1.5 + Fail-Closed Missing Payload
        node_exe = shutil.which("node")
        if not node_exe:
            raise RuntimeError("Node.js executable ('node') is required for live-upgrade Sidecar smoke test")

        sandbox_home_upgrade = os.path.join(tmp_root, "mock_home_live_upgrade")
        old_plugin_dir = os.path.join(sandbox_home_upgrade, ".gemini", "config", "plugins", "desktop-context")
        old_sidecar_dir = os.path.join(old_plugin_dir, "sidecars", "context")
        old_relay_dir = os.path.join(sandbox_home_upgrade, ".gemini", "antigravity", "context_relay")
        old_logs_dir = os.path.join(
            sandbox_home_upgrade, ".gemini", "antigravity", "sidecar_data", "desktop-context", "context", "logs"
        )
        os.makedirs(old_sidecar_dir, exist_ok=True)
        os.makedirs(old_relay_dir, exist_ok=True)
        os.makedirs(old_logs_dir, exist_ok=True)

        old_index_html = os.path.join(old_sidecar_dir, "index.html")
        legacy_html_content = (
            '<!doctype html><html><body>'
            '<span class="ttm-ui-version">v3.1.4</span>'
            '<select id="emb-provider">'
            '<option value="gemini">gemini</option>'
            '<option value="openai">openai</option>'
            '<option value="siliconflow">siliconflow</option>'
            '<option value="openai_compatible">openai_compatible</option>'
            '</select></body></html>\n'
        )
        with open(old_index_html, "w", encoding="utf-8", newline="\n") as f:
            f.write(legacy_html_content)

        old_endpoint_json = os.path.join(old_relay_dir, "sidecar_endpoint.json")
        old_sidecar_log = os.path.join(old_logs_dir, "sidecar.log")
        old_main_mjs = os.path.join(old_sidecar_dir, "main.mjs")
        legacy_sidecar_js = (
            "import http from 'node:http';\n"
            "import fs from 'node:fs';\n"
            "const htmlPath = process.env.TTM_LEGACY_HTML;\n"
            "const epPath = process.env.TTM_LEGACY_EP;\n"
            "const logPath = process.env.TTM_LEGACY_LOG;\n"
            "const cachedHtml = fs.readFileSync(htmlPath, 'utf8');\n"
            "const server = http.createServer((req, res) => {\n"
            "  const u = String(req.url || '').split('?')[0];\n"
            "  if (req.method === 'POST' && u === '/shutdown-for-upgrade') {\n"
            "    req.resume();\n"
            "    res.writeHead(404, { 'Content-Type': 'application/json' });\n"
            "    res.end('{\"ok\":false,\"error\":\"legacy-not-found\"}');\n"
            "    return;\n"
            "  }\n"
            "  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });\n"
            "  res.end(cachedHtml);\n"
            "});\n"
            "server.listen(0, '127.0.0.1', () => {\n"
            "  const port = server.address().port;\n"
            "  fs.writeFileSync(epPath, JSON.stringify({ pid: process.pid, host: '127.0.0.1', port, token: 'legacy-tok-404' }), 'utf8');\n"
            "  fs.writeFileSync(logPath, `[sidecar] listening on 127.0.0.1:${port}\\n`, 'utf8');\n"
            "});\n"
            "setTimeout(() => process.exit(0), 60000).unref();\n"
        )
        with open(old_main_mjs, "w", encoding="utf-8", newline="\n") as f:
            f.write(legacy_sidecar_js)

        legacy_env = sandbox_env.copy()
        legacy_env["TTM_LEGACY_HTML"] = old_index_html
        legacy_env["TTM_LEGACY_EP"] = old_endpoint_json
        legacy_env["TTM_LEGACY_LOG"] = old_sidecar_log

        legacy_proc = subprocess.Popen(
            [node_exe, old_main_mjs],
            env=legacy_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            deadline = time.monotonic() + 8.0
            legacy_port = 0
            while time.monotonic() < deadline:
                if legacy_proc.poll() is not None:
                    err_txt = legacy_proc.stderr.read() if legacy_proc.stderr else ""
                    raise RuntimeError(f"Mock legacy Sidecar exited early (rc={legacy_proc.returncode}): {err_txt}")
                if os.path.isfile(old_endpoint_json):
                    try:
                        with open(old_endpoint_json, "r", encoding="utf-8") as f:
                            ep_data = json.load(f)
                        if isinstance(ep_data, dict) and int(ep_data.get("port") or 0) > 0:
                            legacy_port = int(ep_data["port"])
                            break
                    except (OSError, ValueError, TypeError):
                        pass
                time.sleep(0.05)
            if legacy_port <= 0:
                raise RuntimeError("Timed out waiting for mock legacy Sidecar to bind loopback port")

            no_proxy_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with no_proxy_opener.open(f"http://127.0.0.1:{legacy_port}/", timeout=5) as resp:
                pre_html = resp.read().decode("utf-8", errors="replace")
            if 'value="ollama"' in pre_html or 'data-emb-preset="ollama"' in pre_html:
                raise RuntimeError("Pre-upgrade mock legacy Sidecar unexpectedly served ollama markers")

            res_live_up = subprocess.run(
                [sys.executable, "-B", install_py, "--home", sandbox_home_upgrade, "--agents", "all", "--yes"],
                env=sandbox_env,
                stdin=subprocess.DEVNULL,
                timeout=45,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res_live_up.returncode != 0:
                raise RuntimeError(
                    f"Live-upgrade install.py failed (rc={res_live_up.returncode}):\n"
                    f"{res_live_up.stdout}\n{res_live_up.stderr}"
                )

            if legacy_proc.poll() is None:
                try:
                    legacy_proc.wait(timeout=1.5)
                except subprocess.TimeoutExpired:
                    pass
            if legacy_proc.poll() is None:
                raise RuntimeError(
                    f"Live-upgrade failed to terminate legacy Sidecar PID {legacy_proc.pid}!\n"
                    f"stdout={res_live_up.stdout}\nstderr={res_live_up.stderr}"
                )
        finally:
            if legacy_proc.poll() is None:
                try:
                    legacy_proc.kill()
                    legacy_proc.wait(timeout=3)
                except (OSError, subprocess.SubprocessError):
                    pass
            if legacy_proc.stderr:
                try:
                    legacy_proc.stderr.close()
                except OSError:
                    pass

        # Assert byte-for-byte SHA-256 identity of upgraded index.html, main.mjs, and all 6 non-Antigravity index.html
        _, _, hub_plugin_root = get_hub_asset_paths(project_root)
        hub_html_sha = _sha256_file(os.path.join(hub_plugin_root, "sidecars", "context", "index.html"))
        hub_main_sha = _sha256_file(os.path.join(hub_plugin_root, "sidecars", "context", "main.mjs"))
        upgraded_ag_html = os.path.join(old_sidecar_dir, "index.html")
        upgraded_ag_main = os.path.join(old_sidecar_dir, "main.mjs")
        if _sha256_file(upgraded_ag_html) != hub_html_sha:
            raise RuntimeError("Upgraded Antigravity index.html SHA-256 mismatch with hub plugins/desktop-context")
        if _sha256_file(upgraded_ag_main) != hub_main_sha:
            raise RuntimeError("Upgraded Antigravity main.mjs SHA-256 mismatch with hub plugins/desktop-context")

        other_six_htmls = [
            os.path.join(sandbox_home_upgrade, ".claude", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home_upgrade, ".codex", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home_upgrade, ".gemini", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home_upgrade, ".cursor", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home_upgrade, ".config", "opencode", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
            os.path.join(sandbox_home_upgrade, ".deepseek-harness", "skills", "three-tier-memory", "plugins", "desktop-context", "sidecars", "context", "index.html"),
        ]
        for other_html in other_six_htmls:
            if not os.path.isfile(other_html) or _sha256_file(other_html) != hub_html_sha:
                raise RuntimeError(f"Upgraded non-Antigravity index.html SHA-256 mismatch: {norm_posix(other_html)}")

        # Live HTTP GET / verification against upgraded memory_dashboard.py serving upgraded index.html
        up_dash_env = sandbox_env.copy()
        up_dash_env.pop("TTM_DASHBOARD_HTML_PATH", None)
        up_dash_env["ANTIGRAVITY_GEMINI_DIR"] = os.path.join(sandbox_home_upgrade, ".gemini")
        up_scripts_dir = os.path.join(
            sandbox_home_upgrade, ".gemini", "config", "skills", "three-tier-memory", "scripts"
        )
        res_http_verify = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "\n".join(
                    [
                        "import sys, threading, urllib.request",
                        "sys.path.insert(0, sys.argv[1])",
                        "import memory_dashboard as md",
                        "srv = md.create_dashboard_server(host='127.0.0.1', port=0, default_workspace=sys.argv[2])",
                        "t = threading.Thread(target=srv.serve_forever, daemon=True)",
                        "t.start()",
                        "port = srv.server_address[1]",
                        "try:",
                        "    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))",
                        "    resp = op.open(f'http://127.0.0.1:{port}/', timeout=5)",
                        "    cc = resp.headers.get('Cache-Control', '')",
                        "    ver = resp.headers.get('X-TTM-UI-Version', '')",
                        "    body = resp.read().decode('utf-8', errors='replace')",
                        "    resp.close()",
                        "    assert 'no-store' in cc.lower(), f'bad Cache-Control: {cc!r}'",
                        "    assert ver == '3.1.5', f'bad X-TTM-UI-Version: {ver!r}'",
                        "    for needle in ('<option value=\"ollama\"', 'data-emb-preset=\"ollama\"', '🚀 本地显卡 Ollama 2560d', 'v3.1.5'):",
                        "        assert needle in body, f'missing {needle!r} in served HTML'",
                        "finally:",
                        "    srv.shutdown()",
                        "    srv.server_close()",
                        "    t.join(timeout=2)",
                    ]
                ),
                up_scripts_dir,
                sandbox_proj,
            ],
            env=up_dash_env,
            stdin=subprocess.DEVNULL,
            timeout=15,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_http_verify.returncode != 0:
            raise RuntimeError(
                f"Upgraded memory_dashboard HTTP GET / smoke failed:\n"
                f"{res_http_verify.stdout}\n{res_http_verify.stderr}"
            )

        # Verify Fail-Closed when payload/plugins/desktop-context is missing from bundle
        broken_bundle_dir = os.path.join(tmp_root, "broken_bundle_no_dc")
        shutil.copytree(bundle_dir, broken_bundle_dir)
        shutil.rmtree(os.path.join(broken_bundle_dir, "payload", "plugins", "desktop-context"))
        failclosed_home = os.path.join(tmp_root, "mock_home_failclosed")
        os.makedirs(failclosed_home, exist_ok=True)
        res_fc = subprocess.run(
            [
                sys.executable,
                "-B",
                os.path.join(broken_bundle_dir, "install.py"),
                "--home",
                failclosed_home,
                "--agents",
                "antigravity",
                "--yes",
            ],
            env=sandbox_env,
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_fc.returncode == 0:
            raise RuntimeError(
                "Fail-Closed check failed: install.py exited 0 despite missing payload/plugins/desktop-context!"
            )

        # 2. PowerShell Launcher Non-Hang & Encoding Verification (install_windows.ps1)
        ps_shells = [sh for sh in ("pwsh", "powershell") if shutil.which(sh)]
        for idx, ps_exe in enumerate(ps_shells):
            ps_home = os.path.join(tmp_root, f"mock_home_ps_{idx}")
            os.makedirs(ps_home, exist_ok=True)
            cmd_ps = [
                ps_exe,
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                install_ps1,
                "--agents",
                "antigravity",
                "--home",
                ps_home,
                "--yes",
            ]
            res_ps = subprocess.run(
                cmd_ps,
                stdin=subprocess.DEVNULL,
                timeout=30,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res_ps.returncode != 0:
                raise RuntimeError(
                    f"{ps_exe} install_windows.ps1 verification failed (rc={res_ps.returncode}):\n"
                    f"{res_ps.stdout}\n{res_ps.stderr}"
                )
            ps_rule = os.path.join(ps_home, ".gemini", "config", "rules", "context-routing.md")
            ps_plugin = os.path.join(ps_home, ".gemini", "config", "plugins", "desktop-context", "plugin.json")
            if not os.path.isfile(ps_rule) or not os.path.isfile(ps_plugin):
                raise RuntimeError(
                    f"{ps_exe} launcher exited 0 but did not create {norm_posix(ps_rule)} and {norm_posix(ps_plugin)}"
                )

    # 3. desktop-context Sidecar Unit Test Suite
    plugin_test_dir = os.path.join(project_root, "plugins", "desktop-context", "tests")
    if os.path.isdir(plugin_test_dir):
        res_ut = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", plugin_test_dir, "-q"],
            cwd=os.path.join(project_root, "plugins", "desktop-context"),
            stdin=subprocess.DEVNULL,
            timeout=30,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res_ut.returncode != 0:
            raise RuntimeError(
                f"desktop-context unit tests failed (rc={res_ut.returncode}):\n"
                f"{res_ut.stdout}\n{res_ut.stderr}"
            )

    shells_label = "/".join(ps_shells) if ps_shells else "skipped-no-ps"
    print(
        f"✅ [--verify] 全链路隔离冒烟测试通过 ({VERSION}): "
        f"7 端全量部署 + desktop-context 三源 SHA-256 全等/运行态旧版热重启覆盖升级至 v3.1.5/缺载荷 Fail-Closed/自动安装/禁用恢复/跳过/卸载 + Web 总控台命中 + dist/README.md 字节一致镜像 + 项目初始化 + MCP 绑定 + {shells_label} 启动器防挂死 + 插件单测 + 隐私清零！"
    )


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=f"Lossless 3-Tier Memory & Context Governance Hub 同步、打包与冒烟校验工具 ({VERSION})"
    )
    p.add_argument(
        "--pull-live",
        action="store_true",
        help="将本机 ~/.gemini/config/{skills,rules,plugins} 拉取同步回母仓",
    )
    p.add_argument(
        "--push-live",
        action="store_true",
        help="将母仓最新修改推送更新到本机 ~/.gemini/config/ 全局目录",
    )
    p.add_argument(
        "--pack",
        dest="pack",
        action="store_true",
        default=True,
        help="重新生成 dist/three-tier-memory-v3.0-universal-bundle.zip（默认开启）",
    )
    p.add_argument(
        "--no-pack",
        dest="pack",
        action="store_false",
        help="跳过重新打包 zip",
    )
    p.add_argument(
        "--verify",
        action="store_true",
        help="在隔离临时沙箱执行 7 端全量安装、install_windows.ps1 防挂死、隐私清零与插件单测校验",
    )
    p.add_argument(
        "--home",
        default=None,
        help="覆盖本机用户主目录路径（默认 os.path.expanduser('~')）",
    )
    return p


def main() -> int:
    args = build_arg_parser().parse_args()
    if args.pull_live and args.push_live:
        sys.stderr.write("❌ --pull-live 与 --push-live 互斥，请勿同时指定。\n")
        return 2

    home_dir = os.path.abspath(os.path.expanduser(args.home)) if args.home else os.path.abspath(os.path.expanduser("~"))
    zip_path = os.path.join(PROJECT_ROOT, "dist", BUNDLE_ZIP_NAME)

    if args.pull_live:
        pull_live_to_hub(PROJECT_ROOT, home_dir)

    if args.push_live:
        push_hub_to_live(PROJECT_ROOT, home_dir)

    if args.pack:
        zip_path = pack_universal_bundle(PROJECT_ROOT)

    if args.verify:
        verify_universal_bundle(PROJECT_ROOT, zip_path, home_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())
