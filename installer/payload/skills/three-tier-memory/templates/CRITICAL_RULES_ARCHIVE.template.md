# [项目名称] - 底层工程血泪规则全量详案归档 (Rule 1 ~ Rule 1)

> **归档与字节水位红线 (v3.0)**：本文件为项目底层工程铁律的**当前活跃纪元冷归档主档**。
> - 严格执行 **行数 (`<= 800 行`) + UTF-8 字节 (`<= 44.0 KB` / 硬上限 `45.0 KB = 46,080 B`)** 双控守护，确保 100% 适配 AI 单次 `read_file` 窗口零截断；
> - 当活跃主档逼近 `42 KB` 或突破半纪元（每 25~50 条）时，将历史详案切分封存至 `docs/rules/RULES_XXX_YYY.md`，并运行 `python tools/neural_indexer.py` 刷新海马体 `byte_offset` 切片坐标。

---

## 铁律全景索引与纪元分卷指引

- **全量单行雷达总表 (Rule 1 ~ Current)**：详见 [RULES_RADAR_INDEX.md](RULES_RADAR_INDEX.md)
- **历史固化分卷目录**：`docs/rules/`（当规则规模扩大后按半纪元/百条纪元切分封存）
- **当前活跃纪元 (Rule 1 ~ Rule 1)**：详见下文实时记录

---

## 当前活跃纪元详案 (Active Critical Engineering Rules)

### Rule 1: 基础架构与记忆中枢闭环守护 (CRITICAL·v1.0.0)
- **踩坑血泪**：
  1. **异常现象**：长周期多会话迭代中，热记忆无限膨胀触发写侧死锁，或单卷冷归档突破 `46,080 Bytes` 导致单次文件读取被截断漏读；
  2. **严重后果**：AI 丢失关键架构不变量，盲扫数万行巨石文件浪费上下文并引发历史缺陷回归；
- **底层防线与工业级规范**：
  1. **滑动窗口热中枢**：`PROJECT_HANDOVER.md` 恒定维持低水位（`<= 340 行 & <= 44 KB`），新增铁律执行“进一退一”，全量单行摘要同步落盘 `docs/RULES_RADAR_INDEX.md`；
  2. **丘脑-海马体前置唤醒**：修改复杂模块前先调 `neural_wakeup` 获取靶标函数精确 `StartLine..EndLine` 与 `< 6 KB` 铁律微胶囊；
  3. **Git 提交前双核门禁**：`tools/githooks/pre-commit` 自动针对暂存区快照联检 `neuron_audit.py --preflight --staged` 与 `memory_audit.py --staged`。
