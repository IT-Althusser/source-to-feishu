#!/usr/bin/env python3
"""Check structural invariants for source-learning Markdown deliverables."""

from __future__ import annotations

import argparse
from pathlib import Path


PLACEHOLDERS = ("...", "…", "TODO", "待补", "@@BT@@")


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
        if "主问" not in text:
            errors.append(f"子文档缺少主问：{path}")
        if "追问" not in text:
            errors.append(f"子文档缺少追问：{path}")
        if "源码证据" not in text:
            errors.append(f"子文档缺少源码证据：{path}")

    if role == "tradeoff":
        required_groups = {
            "链路产出": ("产出什么", "链路位置", "输入与输出"),
            "候选方案": ("候选方案", "备选方案"),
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

    if args.children and len(args.tradeoffs) < len(args.children):
        errors.append(
            "3 号文档数量少于亮点子文档数量："
            f"{len(args.tradeoffs)} < {len(args.children)}；"
            "默认要求每个亮点至少一份技术取舍文档"
        )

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
