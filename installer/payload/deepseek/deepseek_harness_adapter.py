#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-dependency DeepSeek API (api.deepseek.com) Function-Calling Adapter for Three-Tier Memory v3.0.

3-Line Quickstart in any custom Python DeepSeek Harness:
    from deepseek_harness_adapter import get_deepseek_tools, dispatch_memory_tool
    resp = client.chat.completions.create(model="deepseek-chat", messages=msgs, tools=get_deepseek_tools())
    out = dispatch_memory_tool(call.function.name, call.function.arguments, project_root="/path/to/repo")
"""

import importlib.util
import json
import os
import sys
from typing import Any, Dict, List, Union

_ADAPTER_DIR = os.path.dirname(os.path.abspath(__file__))
_SCHEMA_FILE = os.path.join(_ADAPTER_DIR, "deepseek_function_tools.json")
_ROUTER_CACHE: Dict[str, Any] = {}
_RIGHT_BRAIN_CACHE: Dict[str, Any] = {}


def get_deepseek_tools() -> List[Dict[str, Any]]:
    """Return OpenAI / DeepSeek Chat Completions `tools` schema list (Left Brain + Right Brain)."""
    with open(_SCHEMA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_script_module(project_root: str, script_filename: str, mod_prefix: str, cache: Dict[str, Any]):
    """Locate and load a Three-Tier Memory engine script from project `tools/` or bundled `skills/`."""
    candidates = [
        os.path.join(project_root, "tools", script_filename),
        os.path.join(_ADAPTER_DIR, "skills", "three-tier-memory", "scripts", script_filename),
        os.path.join(_ADAPTER_DIR, "..", "skills", "three-tier-memory", "scripts", script_filename),
    ]
    script_path = next((os.path.abspath(p) for p in candidates if os.path.isfile(p)), None)
    if not script_path:
        raise FileNotFoundError(
            f"{script_filename} not found in {project_root}/tools/ or adapter skills directory."
        )
    if script_path not in cache:
        script_dir = os.path.dirname(script_path)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        spec = importlib.util.spec_from_file_location(mod_prefix, script_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Failed to create module spec for {script_path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cache[script_path] = mod
    return cache[script_path]


def _load_neural_router(project_root: str):
    """Locate and load `neural_router.py` from project `tools/` or bundled `skills/`."""
    return _load_script_module(project_root, "neural_router.py", "_ttm_neural_router", _ROUTER_CACHE)


def _load_right_brain(project_root: str):
    """Locate and load `right_brain.py` from project `tools/` or bundled `skills/`."""
    return _load_script_module(project_root, "right_brain.py", "_ttm_right_brain", _RIGHT_BRAIN_CACHE)


def dispatch_memory_tool(
    name: str,
    arguments_json: Union[str, Dict[str, Any], None],
    project_root: str = ".",
) -> str:
    """Execute Left-Brain (`neural_wakeup`, `locate_symbols`, `slice_rules`) or Right-Brain
    (`right_brain_memorize`, `right_brain_recall`, `right_brain_federation`) tools in-process."""
    proj_abs = os.path.abspath(project_root)
    try:
        args = json.loads(arguments_json) if isinstance(arguments_json, str) else dict(arguments_json or {})
        if name == "neural_wakeup":
            router = _load_neural_router(proj_abs)
            return router.neural_wakeup(
                intent=str(args.get("intent", "")),
                targets=[str(t) for t in (args.get("targets") or [])],
                max_tokens=int(args.get("max_tokens", 4500)),
                project_root=proj_abs,
            )
        if name == "locate_symbols":
            router = _load_neural_router(proj_abs)
            return router.locate_symbols(
                query=str(args.get("query", "")),
                file_filter=str(args.get("file_filter", "")),
                limit=int(args.get("limit", 15)),
                project_root=proj_abs,
            )
        if name == "slice_rules":
            router = _load_neural_router(proj_abs)
            return router.slice_rules(
                rule_ids=[int(r) for r in (args.get("rule_ids") or [])],
                max_chars_per_rule=int(args.get("max_chars_per_rule", 3600)),
                project_root=proj_abs,
            )
        if name == "right_brain_memorize":
            rb = _load_right_brain(proj_abs)
            title = str(args.get("title") or "").strip()
            summary = str(args.get("summary") or "").strip()
            if not title or not summary:
                raise ValueError("Both 'title' and 'summary' are required for right_brain_memorize.")
            mem_res = rb.memorize_node(
                proj_abs,
                title=title,
                summary=summary,
                tags=[str(t).strip() for t in (args.get("tags") or []) if str(t).strip()],
                dept_id=str(args.get("dept_id") or ""),
                supersedes_ids=[int(x) for x in (args.get("supersedes_ids") or [])],
                related_ids=[int(x) for x in (args.get("related_ids") or [])],
            )
            return json.dumps(mem_res, ensure_ascii=False, indent=2)
        if name == "right_brain_recall":
            rb = _load_right_brain(proj_abs)
            intent_str = str(args.get("intent") or "").strip()
            if not intent_str:
                raise ValueError("'intent' is required for right_brain_recall.")
            if rb.discover_business_documents(proj_abs):
                rb.index_documents(proj_abs, allow_remote_embed=False)
            rec_res = rb.recall_right_brain(
                proj_abs,
                intent=intent_str,
                targets=[str(t) for t in (args.get("targets") or [])],
                max_tokens=int(args.get("max_tokens", 1500)),
                dept_id=str(args.get("dept_id") or ""),
            )
            return (
                str(rec_res.get("formatted") or "")
                or "[RightBrain] 未检索到超过相关性阈值的右脑业务文稿或历史对话记忆（零噪声静默）。"
            )
        if name == "right_brain_federation":
            rb = _load_right_brain(proj_abs)
            action = str(args.get("action") or "status").strip().lower()
            if action == "status":
                fed_res = rb.get_right_brain_status(proj_abs)
            elif action == "bind":
                fed_id = str(args.get("federation_project_id") or "").strip()
                if not fed_id:
                    raise ValueError("'federation_project_id' is required when action='bind'.")
                fed_res = rb.bind_federation(
                    proj_abs,
                    fed_id,
                    dept_id=str(args.get("dept_id") or ""),
                )
            elif action == "unbind":
                fed_res = rb.unbind_federation(proj_abs)
            else:
                raise ValueError(f"Unsupported right_brain_federation action: {action}")
            return json.dumps(fed_res, ensure_ascii=False, indent=2)
        return f"[MemoryRouter Error] Unknown memory tool: {name}"
    except Exception as exc:
        return f"[MemoryRouter Error in {name}] {exc}"
