#!/usr/bin/env python3
"""Check structural invariants for source-learning Markdown deliverables."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


PLACEHOLDERS = ("...", "…", "TODO", "待补", "@@BT@@")


def fenced_blocks(text: str, language: str) -> list[list[str]]:
    """Return fenced code blocks for one language."""
    blocks: list[list[str]] = []
    current: list[str] | None = None
    opening = f"```{language}"
    for line in text.splitlines():
        if current is None and line.strip() == opening:
            current = []
            continue
        if current is not None and line.strip() == "```":
            blocks.append(current)
            current = None
            continue
        if current is not None:
            current.append(line)
    return blocks



def source_fenced_blocks(text: str) -> list[list[str]]:
    """Return non-Mermaid source-code blocks regardless of language."""
    blocks: list[list[str]] = []
    pattern = re.compile(r"^```([^\n]*)\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
    for match in pattern.finditer(text):
        language = match.group(1).strip().lower()
        if language in {"", "mermaid", "text", "markdown"}:
            continue
        blocks.append(match.group(2).splitlines())
    return blocks

def is_table_separator(line: str) -> bool:
    """Check a standard Markdown table alignment row."""
    if not line.strip().startswith("|") or not line.strip().endswith("|"):
        return False
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return len(cells) >= 2 and all(
        re.fullmatch(r":?-{3,}:?", cell) is not None for cell in cells
    )


def check_file(path: Path, *, role: str) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"文件不存在：{path}"]

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        return [f"不是有效 UTF-8：{path}（{error}）"]

    if not text.strip():
        errors.append(f"文件为空：{path}")
        return errors

    fence_count = sum(1 for line in text.splitlines() if line.startswith("```"))
    if fence_count % 2:
        errors.append(f"代码围栏未闭合：{path}（共 {fence_count} 个）")

    for marker in PLACEHOLDERS:
        if marker in text:
            errors.append(f"存在占位或省略标记 {marker!r}：{path}")

    if not any(line.startswith("# ") for line in text.splitlines()):
        errors.append(f"缺少一级标题：{path}")

    if "```" not in text:
        errors.append(f"没有关键代码块：{path}")

    if role == "child":
        required_groups = {
            "本章怎么读": ("本章怎么读",),
            "概念说明": ("从 0 概念", "必懂名词", "概念"),
            "对应简历点": ("对应简历点", "对应简历原句"),
            "需求与失败场景": ("失败场景", "要解决的需求", "真实需求"),
            "源码链路": ("源码顺序", "代码链路", "链路走读", "入口与"),
            "分支与兜底": ("兜底", "降级", "失败时", "异常"),
            "设计取舍": ("设计取舍", "实现边界"),
            "测试证据": ("测试证据", "验证源码", "测试与验证"),
        }
        for label, alternatives in required_groups.items():
            if not any(marker in text for marker in alternatives):
                errors.append(f"子文档缺少{label}：{path}")

        if "```mermaid" not in text:
            errors.append(f"子文档缺少 Mermaid 链路图：{path}")

        lines = text.splitlines()
        separator_indexes = [
            index for index, line in enumerate(lines) if is_table_separator(line)
        ]
        if not separator_indexes:
            errors.append(f"子文档缺少标准 Markdown 表格：{path}")
        for index in separator_indexes:
            if index == 0 or "**" not in lines[index - 1]:
                errors.append(f"表格表头未使用加粗格式：{path}（第 {index + 1} 行）")

        if "导学注释（非源码）" in text or "导学注释" in text:
            errors.append(f"代码注释仍包含导学注释标签：{path}")

        python_blocks = fenced_blocks(text, "python")
        for index, block in enumerate(python_blocks, start=1):
            chinese_comments = [
                line
                for line in block
                if re.match(r"^\s*#", line)
                and re.search(r"[\u4e00-\u9fff]", line)
            ]
            non_comment_lines = [
                line
                for line in block
                if line.strip() and not re.match(r"^\s*#", line)
            ]
            if len(non_comment_lines) > 1 and len(chinese_comments) < 2:
                errors.append(
                    f"第 {index} 个 Python 代码块缺少详细中文注释：{path}"
                )

        if "主问" not in text:
            errors.append(f"子文档缺少主问：{path}")
        if "追问" not in text:
            errors.append(f"子文档缺少追问：{path}")
        if "源码证据" not in text:
            errors.append(f"子文档缺少源码证据：{path}")

    if role == "tradeoff":
        required_groups = {
            "链路产出": ("产出什么", "链路位置", "输入与输出"),
            "需求与约束": ("遇到的需求", "真实需求", "约束与评价标准"),
            "候选方案": ("候选方案", "备选方案"),
            "替代方案问题": ("会遇到的问题", "替代方案的代价", "为什么不选"),
            "当前选择": ("当前选择", "实际选择", "源码事实"),
            "选择理由": ("为什么选", "为什么在当前约束下选", "选择理由"),
            "未选理由": ("为什么没选", "为什么不选", "暂不选"),
            "已接受代价": ("代价", "牺牲"),
            "补偿机制": ("补偿", "兜底"),
            "换方案条件": ("什么时候换", "换方案条件", "触发换方案"),
            "面试讲法": ("面试讲法", "30 秒", "30秒"),
            "重做方向": ("如果重做", "重新设计"),
            "证据等级": ("证据等级", "直接事实", "工程推导"),
        }
        for label, alternatives in required_groups.items():
            if not any(marker in text for marker in alternatives):
                errors.append(f"3 号文档缺少{label}：{path}")


        source_blocks = source_fenced_blocks(text)
        if not source_blocks:
            errors.append(f"3 号文档缺少真实源码代码块：{path}")
        if len(source_blocks) > 2:
            errors.append(
                f"3 号文档源码代码块过多：{path}（{len(source_blocks)} 个，最多 2 个）"
            )
        source_line_count = sum(
            1
            for block in source_blocks
            for line in block
            if line.strip()
            and not line.lstrip().startswith(("#", "//", "/*", "*"))
        )
        if source_line_count > 40:
            errors.append(
                f"3 号文档源码篇幅过长：{path}（{source_line_count} 行，最多 40 行）"
            )

    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="检查源码导学主文档、亮点子文档和 3 号技术取舍文档。"
    )
    parser.add_argument("--main", required=True, type=Path, help="主文档路径")
    parser.add_argument(
        "--children",
        nargs="*",
        default=[],
        type=Path,
        help="亮点子文档路径",
    )
    parser.add_argument(
        "--tradeoffs",
        nargs="*",
        default=[],
        type=Path,
        help="3 号技术取舍文档路径",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    errors = check_file(args.main, role="main")
    for child in args.children:
        errors.extend(check_file(child, role="child"))
    for tradeoff in args.tradeoffs:
        errors.extend(check_file(tradeoff, role="tradeoff"))

    if errors:
        print("检查失败：")
        for error in errors:
            print(f"- {error}")
        return 1

    files = [args.main, *args.children, *args.tradeoffs]
    print(f"检查通过：{len(files)} 个 Markdown 文件")
    for path in files:
        print(f"- {path.resolve()}（{path.stat().st_size} 字节）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
