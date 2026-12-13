#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
scaffold_memory.py (v3.0) - 三级记忆滑动窗口 + 仿生神经路由双核一键脚手架
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库）。
在目标项目中一键初始化完整 v3.0 体系：
1. 第一级热记忆滑动窗口中枢：PROJECT_HANDOVER.md (<= 340 行 & <= 44 KB)
2. 第 1.5 级全量铁律单行雷达索引：docs/RULES_RADAR_INDEX.md (0 丢失总表)
3. 第二级字节受控冷归档：docs/CRITICAL_RULES_ARCHIVE.md, docs/CHANGELOG_ARCHIVE.md
   (单档 <= 44~45 KB) 及分卷目录 docs/rules/, docs/changelogs/
4. 有向突触神经元拓扑图谱：docs/PROJECT_NEURONS.json (v3.0 含 synaptic_edges)
5. 仿生神经路由与双核物理门禁套件 (tools/)：
   - tools/memory_audit.py       (滑动窗口 + 45KB 字节墙 + 单源/悬空规则对账)
   - tools/neuron_audit.py       (全域真实词法/缩进作用域解析 + 状态机注释剥离)
   - tools/neural_indexer.py     (海马体 SQLite FTS5 + 符号行号区间 + 冷库 byte_offset 切片)
   - tools/neural_router.py      (丘脑有向突触扩散唤醒 CLI / API + 胼胝体右脑按需融合)
   - tools/neural_mcp_server.py  (零依赖 Stdio MCP Server: 左脑 3 工具 + 右脑 3 工具)
   - tools/right_brain.py        (右脑文稿 AST 章节树 + 跨会话情景/语义记忆 + 跨部门联邦共享 + 多源向量)
   - tools/githooks/pre-commit   (纯 LF 暂存区双门禁钩子) + .gitattributes + .gitignore
6. L0 脑干常驻规则：.agents/rules/neural-memory-router.md (免疫 256k 上下文压缩)
   及可选跨 AI 编程工具规则桥接 (--ide all|antigravity|claude|codex|opencode|deepseek|gemini|cursor|windsurf|kiro|copilot)
==============================================================================
"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def get_script_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def get_templates_dir():
    curr = get_script_dir()
    for candidate in (os.path.join(curr, "..", "templates"), os.path.join(curr, "templates")):
        if os.path.isdir(candidate):
            return os.path.abspath(candidate)
    return None


IDE_RULE_BODY_V3 = """# 三级记忆滑动窗口与仿生神经路由契约 (3-Tier Memory & Neural Router v3.0)

本项目严格启用【工业级三级记忆滑动窗口底盘 + 海马体/丘脑神经路由 + 长上下文防压缩与 Git 双核物理门禁】：

1. **前置丘脑突触唤醒（禁盲扫巨石文件）**：分析或修改复杂源码前，优先调用 MCP 工具 `neural_wakeup`（或运行 `python tools/neural_router.py wakeup -i "<意图>" -t "<文件:行号或函数名>"`，macOS/Linux 可用 `python3`）获取靶标函数精确 `StartLine..EndLine` 区间与 `< 6 KB` 外科手术铁律胶囊；按需调用 `locate_symbols` 与 `slice_rules`。
2. **长上下文防压缩与子沙箱隔离纪律**：
   - **长 SOP 强制子智能体分包 + 主窗禁深读 + 算术行号硬预算 + `PARTIAL_HANDOVER` 熔断**：凡涉及 `>= 3` 个步骤/模块或需多轮调试的复杂任务，主对话窗口仅负责“总控拆解与阶段验收”，**主窗口自身对业务源码读取严禁超 `4 次 / 600 行`**（即使处于 `Orchestrator` 的 `plan_execute_protocol` / `exit_plan_mode` 规划态，也严禁在主窗口通读数千行源码，须靠 `neural_wakeup` / `locate_symbols` 取行号后委派只读子代理探路并立即 `exit_plan_mode` 分阶段派施工子沙箱执行；单只读代理派单必读总和 `<= 1,600 行`、沙箱累计读取 `<= 2,500 行 / <= 12 次`，禁顺藤摸瓜爬全表；严禁子代理递归套娃）。主脑编写施工子代理 Prompt 前**必须将所有 `StartLine..EndLine` 行数相加**：单施工子代理派单必读总和须 **`<= 1,200 行`、不连续区块 `<= 6 处`、预计编辑 `<= 10 处`**（严禁将十余处修改冠以“1 个大特性”强塞单代理），超出须硬拆为 `Stage 1A -> Stage 1B -> Stage 1C` 接力，阶段交接必先运行 `python tools/neural_indexer.py -q` 重刷零漂移行号；子代理执行中若累计读取逼近 `2,400 行`（`16 次`）或编辑达 `12 次` 未收尾，须确保当前已改代码语法闭合后立即以 `PARTIAL_HANDOVER` 分段交卷供新沙箱接力；完成后仅向主窗口汇报 `<= 1k Tokens` 精炼摘要；
   - **禁大文件盲读、全量重吐与自检重读**：对 `> 500` 行源码或冷分卷严禁整段盲扫或手写临时扫行脚本，按精确行号区间读取；修改既有源码一律用局部增量编辑（`edit_file` / `Edit` / `apply_patch`），严禁用全量覆写（`write_file` / `Write`）重吐全文件；自检优先用语法检查与 `git diff --stat`，严禁大段重读已改函数；
   - **终端输出静默截流与防挂死**：运行测试、构建、审计命令时严禁向 stdout 倾倒长篇正常日志（优先加 `-q` / `--quiet` 或仅截取报错与摘要行）；脚本调用子进程必关 `stdin`（`DEVNULL`）并设 `timeout`。
3. **滑动窗口热中枢与 45KB 冷归档红线**：`PROJECT_HANDOVER.md` 维持低水位（`<= 340 行 & <= 44 KB`，活跃窗口 30~45 条进一退一），全量单行雷达沉淀于 `docs/RULES_RADAR_INDEX.md`；活跃冷主档体积严禁突破 **45.0 KB (46,080 Bytes)**。
4. **提交前双门禁与「同步记忆系统」五步原子闭环**：平时调试不擅自篡改版本号；当用户要求“**同步记忆系统 / 封版归档**”或准备正式提交时，按序闭环：① 同步三级文档、单源版本号/Rule 锚点与第五节唤醒词（超 `42 KB` 即分卷）；② 主动评估并按需补充 `docs/PROJECT_NEURONS.json` 的 `anchor_symbols`、`code_guards` 与 `synaptic_edges`；③ 跑绿 `python tools/neuron_audit.py --preflight` 与 `python tools/memory_audit.py`；④ 运行 `python tools/neural_indexer.py -q`（分卷后带 `--force`）刷新 `hippocampus.db`；⑤ 汇报同步版本号、Rule 编号、图谱增改明细与索引统计。
"""


def write_antigravity_l0_rule(target_dir: str, templates_dir, force: bool = False):
    rule_dest = os.path.join(target_dir, ".agents", "rules", "neural-memory-router.md")
    if not force and os.path.isfile(rule_dest):
        return
    os.makedirs(os.path.dirname(rule_dest), exist_ok=True)
    tmpl = os.path.join(templates_dir, "neural-memory-router.rule.template.md") if templates_dir else None
    if tmpl and os.path.isfile(tmpl):
        body = open(tmpl, "r", encoding="utf-8").read()
    else:
        body = (
            "---\n"
            "description: L0 脑干常驻神经记忆路由契约 (v3.0)\n"
            "trigger: always_on\n"
            "---\n\n" + IDE_RULE_BODY_V3
        )
    with open(rule_dest, "w", encoding="utf-8") as f:
        f.write(body)
    print("✅ 已部署 L0 脑干常驻规则: .agents/rules/neural-memory-router.md (trigger: always_on)")


def _inject_root_markdown_bridge(target_dir: str, rel_path: str, harness_name: str):
    p = os.path.join(target_dir, rel_path)
    if os.path.dirname(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
    existing = open(p, "r", encoding="utf-8", errors="ignore").read() if os.path.isfile(p) else ""
    if "3-Tier Memory & Neural Router v3.0" not in existing:
        with open(p, "a", encoding="utf-8") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            if existing:
                f.write("\n")
            f.write(IDE_RULE_BODY_V3)
        print(f"✅ 已注入 {harness_name} 规范引导: {rel_path}")


def write_ide_bridges(target_dir: str, ide_choice: str, templates_dir=None, force: bool = False):
    if not ide_choice or ide_choice == "none":
        return
    targets = (
        {"antigravity", "claude", "codex", "gemini", "cursor", "windsurf", "kiro", "copilot"}
        if ide_choice == "all"
        else {x.strip().lower() for x in ide_choice.split(",") if x.strip()}
    )

    if "antigravity" in targets:
        write_antigravity_l0_rule(target_dir, templates_dir, force=force)

    if "cursor" in targets:
        p = os.path.join(target_dir, ".cursor", "rules", "three-tier-memory.mdc")
        if force or not os.path.isfile(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            mdc = "---\ndescription: 三级记忆滑动窗口与仿生神经路由契约 v3.0\nglobs:\nalwaysApply: true\n---\n\n" + IDE_RULE_BODY_V3
            with open(p, "w", encoding="utf-8") as f:
                f.write(mdc)
            print("✅ 已生成 Cursor 规则桥接: .cursor/rules/three-tier-memory.mdc")

    if "windsurf" in targets:
        p = os.path.join(target_dir, ".windsurf", "rules", "three-tier-memory.md")
        if force or not os.path.isfile(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(IDE_RULE_BODY_V3)
            print("✅ 已生成 Windsurf 规则桥接: .windsurf/rules/three-tier-memory.md")

    if "kiro" in targets:
        p = os.path.join(target_dir, ".kiro", "steering", "three-tier-memory.md")
        if force or not os.path.isfile(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            steering = "---\ninclusion: always\n---\n\n" + IDE_RULE_BODY_V3
            with open(p, "w", encoding="utf-8") as f:
                f.write(steering)
            print("✅ 已生成 Kiro Steering 桥接: .kiro/steering/three-tier-memory.md")

    if "claude" in targets:
        _inject_root_markdown_bridge(target_dir, "CLAUDE.md", "Claude Code")

    if targets & {"codex", "opencode", "deepseek", "agents"}:
        _inject_root_markdown_bridge(target_dir, "AGENTS.md", "Codex / OpenCode / DeepSeek (AGENTS.md)")

    if "gemini" in targets:
        _inject_root_markdown_bridge(target_dir, "GEMINI.md", "Gemini CLI")

    if "copilot" in targets:
        _inject_root_markdown_bridge(target_dir, ".github/copilot-instructions.md", "GitHub Copilot")


def ensure_gitignore_entry(target_dir: str, entry: str = ".memory_cache/"):
    gi_path = os.path.join(target_dir, ".gitignore")
    existing = open(gi_path, "r", encoding="utf-8", errors="ignore").read() if os.path.isfile(gi_path) else ""
    lines_to_add = []
    if ".memory_cache" not in existing:
        lines_to_add.append("# Hippocampus SQLite FTS5 compiled memory index\n.memory_cache/")
    if "__pycache__" not in existing:
        lines_to_add.append("__pycache__/\n*.py[cod]")
    if lines_to_add:
        with open(gi_path, "a", encoding="utf-8", newline="\n") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write("\n".join(lines_to_add) + "\n")
        print(f"✅ 已写入 .gitignore 缓存忽略规则: {entry}, __pycache__/")


def scaffold(
    target_dir: str,
    project_name: str,
    version: str,
    tech_stack: str,
    with_neurons: bool = True,
    ide: str = "antigravity",
    force: bool = False,
):
    target_dir = os.path.abspath(target_dir)
    script_dir = get_script_dir()
    templates_dir = get_templates_dir()
    today_str = datetime.now().strftime("%Y-%m-%d")
    ver_norm = version if version.startswith("v") else f"v{version}"

    print(f"🚀 开始为项目【{project_name}】初始化三级记忆滑动窗口 + 仿生神经路由体系 (v3.0)...")
    print(f"📁 目标目录: {target_dir} | 版本: {ver_norm} | 技术栈: {tech_stack}")

    docs_dir = os.path.join(target_dir, "docs")
    os.makedirs(os.path.join(docs_dir, "rules"), exist_ok=True)
    os.makedirs(os.path.join(docs_dir, "changelogs"), exist_ok=True)
    print("✅ 创建纪元分卷目录: docs/rules/, docs/changelogs/")

    # 1. PROJECT_HANDOVER.md (v3.0 Sliding Window)
    handover_file = os.path.join(target_dir, "PROJECT_HANDOVER.md")
    if force or not os.path.isfile(handover_file):
        tmpl = os.path.join(templates_dir, "PROJECT_HANDOVER.template.md") if templates_dir else None
        if tmpl and os.path.isfile(tmpl):
            txt = (
                open(tmpl, "r", encoding="utf-8")
                .read()
                .replace("[项目名称]", project_name)
                .replace("v1.0.0", ver_norm)
                .replace("[请填写项目一句话核心使命与解决痛点]", f"{project_name} 核心业务与高可靠工程架构体系")
                .replace("[请填写编程语言、运行时环境、核心框架/依赖版本]", tech_stack)
            )
        else:
            txt = f"# {project_name} - 项目工程交接全景备忘录 ({ver_norm})\n"
        with open(handover_file, "w", encoding="utf-8") as f:
            f.write(txt)
        print("✅ 已生成第一级滑动窗口热记忆: PROJECT_HANDOVER.md")
    else:
        print("ℹ️  保留已有 PROJECT_HANDOVER.md (传 --force 可覆盖)")

    # 1.5 docs/RULES_RADAR_INDEX.md
    radar_file = os.path.join(docs_dir, "RULES_RADAR_INDEX.md")
    if force or not os.path.isfile(radar_file):
        tmpl = os.path.join(templates_dir, "RULES_RADAR_INDEX.template.md") if templates_dir else None
        if tmpl and os.path.isfile(tmpl):
            txt = (
                open(tmpl, "r", encoding="utf-8")
                .read()
                .replace("[项目名称]", project_name)
                .replace("v1.0.0", ver_norm)
            )
        else:
            txt = f"# {project_name} - 全量底层工程铁律单行雷达总表 ({ver_norm} · Rule 1 ~ Rule 1)\n"
        with open(radar_file, "w", encoding="utf-8") as f:
            f.write(txt)
        print("✅ 已生成 Tier-1.5 全量单行雷达表: docs/RULES_RADAR_INDEX.md")

    # 2. docs/CRITICAL_RULES_ARCHIVE.md
    rules_file = os.path.join(docs_dir, "CRITICAL_RULES_ARCHIVE.md")
    if force or not os.path.isfile(rules_file):
        tmpl = os.path.join(templates_dir, "CRITICAL_RULES_ARCHIVE.template.md") if templates_dir else None
        if tmpl and os.path.isfile(tmpl):
            txt = (
                open(tmpl, "r", encoding="utf-8")
                .read()
                .replace("[项目名称]", project_name)
                .replace("v1.0.0", ver_norm)
            )
        else:
            txt = f"# {project_name} - 底层工程铁律全量详案归档 (Rule 1 ~ Rule 1)\n\n### Rule 1: 基础架构防御 ({ver_norm})\n"
        with open(rules_file, "w", encoding="utf-8") as f:
            f.write(txt)
        print("✅ 已生成第二级冷记忆·铁律主档: docs/CRITICAL_RULES_ARCHIVE.md")

    # 3. docs/CHANGELOG_ARCHIVE.md
    cl_file = os.path.join(docs_dir, "CHANGELOG_ARCHIVE.md")
    if force or not os.path.isfile(cl_file):
        tmpl = os.path.join(templates_dir, "CHANGELOG_ARCHIVE.template.md") if templates_dir else None
        if tmpl and os.path.isfile(tmpl):
            txt = (
                open(tmpl, "r", encoding="utf-8")
                .read()
                .replace("[项目名称]", project_name)
                .replace("v1.0.0", ver_norm)
                .replace("2026-XX-XX", today_str)
            )
        else:
            txt = f"# {project_name} - 历史版本演进归档库 ({ver_norm} ~ {ver_norm})\n\n### [{ver_norm}] - {today_str}\n- 初始化 v3.0 记忆与神经路由体系。\n"
        with open(cl_file, "w", encoding="utf-8") as f:
            f.write(txt)
        print("✅ 已生成第二级冷记忆·日志主档: docs/CHANGELOG_ARCHIVE.md")

    # 4. Deploy v3.0 Audit + Neural Router Tools & Versioned Git Hook
    tools_dir = os.path.join(target_dir, "tools")
    hooks_dir = os.path.join(tools_dir, "githooks")
    os.makedirs(hooks_dir, exist_ok=True)

    mem_src = os.path.join(script_dir, "verify_memory_health.py")
    if os.path.isfile(mem_src):
        shutil.copyfile(mem_src, os.path.join(tools_dir, "memory_audit.py"))
        print("✅ 已部署记忆滑动窗口与单源守卫: tools/memory_audit.py")

    seal_src = os.path.join(script_dir, "seal_memory.py")
    if os.path.isfile(seal_src):
        shutil.copyfile(seal_src, os.path.join(tools_dir, "memory_seal.py"))
        print("✅ 已部署单卡原子结单分账引擎: tools/memory_seal.py")

    if with_neurons:
        for tool_script in (
            "neuron_audit.py",
            "neural_indexer.py",
            "neural_router.py",
            "neural_mcp_server.py",
            "right_brain.py",
            "memory_dashboard.py",
        ):
            src_p = os.path.join(script_dir, tool_script)
            if os.path.isfile(src_p):
                shutil.copyfile(src_p, os.path.join(tools_dir, tool_script))
                print(f"✅ 已部署仿生神经引擎组件: tools/{tool_script}")

        neu_json = os.path.join(docs_dir, "PROJECT_NEURONS.json")
        if force or not os.path.isfile(neu_json):
            ntmpl = os.path.join(templates_dir, "PROJECT_NEURONS.template.json") if templates_dir else None
            if ntmpl and os.path.isfile(ntmpl):
                ntxt = (
                    open(ntmpl, "r", encoding="utf-8")
                    .read()
                    .replace("[项目名称]", project_name)
                    .replace("2026-11-01", today_str)
                )
                with open(neu_json, "w", encoding="utf-8") as f:
                    f.write(ntxt)
                print("✅ 已初始化有向突触神经元拓扑图谱: docs/PROJECT_NEURONS.json (v3.0)")

        ensure_gitignore_entry(target_dir, ".memory_cache/")

    hook_tmpl = os.path.join(templates_dir, "pre-commit.template") if templates_dir else None
    hook_dest = os.path.join(hooks_dir, "pre-commit")
    if hook_tmpl and os.path.isfile(hook_tmpl):
        hook_bytes = open(hook_tmpl, "r", encoding="utf-8").read().replace("\r\n", "\n").encode("utf-8")
        with open(hook_dest, "wb") as f:
            f.write(hook_bytes)
        try:
            os.chmod(hook_dest, 0o755)
        except Exception:
            pass
        print("✅ 已生成版本化纯 LF 双核门禁钩子: tools/githooks/pre-commit")

    gitattr_path = os.path.join(target_dir, ".gitattributes")
    gitattr_rule = "tools/githooks/* text eol=lf"
    existing_attr = open(gitattr_path, "r", encoding="utf-8", errors="ignore").read() if os.path.isfile(gitattr_path) else ""
    if gitattr_rule not in existing_attr:
        with open(gitattr_path, "a", encoding="utf-8", newline="\n") as f:
            if existing_attr and not existing_attr.endswith("\n"):
                f.write("\n")
            f.write(f"# Enforce Unix LF on Git hook scripts\n{gitattr_rule}\n")
        print("✅ 已写入 .gitattributes LF 行尾保护规则")

    if os.path.isdir(os.path.join(target_dir, ".git")):
        try:
            res = subprocess.run(
                ["git", "config", "core.hooksPath", "tools/githooks"],
                cwd=target_dir,
                stdin=subprocess.DEVNULL,
                timeout=15,
            )
            if res.returncode == 0:
                print("✅ 已自动绑定 Git 仓库钩子路径: core.hooksPath -> tools/githooks")
        except (OSError, subprocess.TimeoutExpired):
            pass

    # 5. L0 Brainstem Rule + Optional Cross-IDE Rule Bridges
    if with_neurons and ide == "none":
        write_antigravity_l0_rule(target_dir, templates_dir, force=force)
    else:
        write_ide_bridges(target_dir, ide, templates_dir=templates_dir, force=force)

    # 6. Pre-compile Hippocampus SQLite FTS5 Index
    indexer_dest = os.path.join(tools_dir, "neural_indexer.py")
    if with_neurons and os.path.isfile(indexer_dest):
        subprocess.run(
            [sys.executable, indexer_dest, "--project-root", target_dir, "--force"],
            stdin=subprocess.DEVNULL,
            timeout=30,
            check=False,
        )

    mcp_script_norm = os.path.join(tools_dir, "neural_mcp_server.py").replace("\\", "/")
    root_norm = target_dir.replace("\\", "/")
    print("\n🎉 三级记忆滑动窗口底盘 + 仿生神经路由体系 (v3.0) 初始化完成！")
    print("💡 双核巡检: python tools/memory_audit.py && python tools/neuron_audit.py --validate")
    print("💡 突触唤醒: python tools/neural_router.py wakeup -i \"架构与铁律总览\" -t \"Rule 1\"")
    print("💡 可视化总控台: python tools/memory_dashboard.py serve --open")
    print(f"💡 MCP 挂载: python \"{mcp_script_norm}\" --project-root \"{root_norm}\"")


def main():
    parser = argparse.ArgumentParser(description="工业级三级记忆滑动窗口 + 仿生神经路由一键脚手架 v3.0")
    parser.add_argument("--target-dir", "-d", default=".", help="目标项目根目录 (默认当前目录)")
    parser.add_argument("--project-name", "-n", default="MyProject", help="项目名称")
    parser.add_argument("--version", "-v", default="v1.0.0", help="初始版本号 (默认: v1.0.0)")
    parser.add_argument("--tech-stack", "-s", default="Python, Git", help="核心技术栈")
    parser.add_argument("--no-neurons", action="store_true", help="仅初始化三级记忆文档，不部署神经元与路由套件")
    parser.add_argument(
        "--ide",
        default="antigravity",
        help="生成跨 AI 工具规则桥接: antigravity (默认) | all | claude | codex | opencode | deepseek | gemini | cursor | windsurf | kiro | copilot | none (支持逗号分隔)",
    )
    parser.add_argument("--force", action="store_true", help="强制覆盖已存在的模板文档")
    args = parser.parse_args()

    scaffold(
        args.target_dir,
        args.project_name,
        args.version,
        args.tech_stack,
        with_neurons=not args.no_neurons,
        ide=args.ide,
        force=args.force,
    )


if __name__ == "__main__":
    main()
