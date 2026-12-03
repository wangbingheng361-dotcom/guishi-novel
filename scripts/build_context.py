#!/usr/bin/env python3
"""
无状态上下文组装器（Stateless Context Assembler）
用途：将分散在磁盘上的世界观、角色档案、动态状态机(YAML)、伏笔账本、滚动摘要、
     上一章正文与本章细纲，按固定低噪结构打包为单章精准写作上下文，彻底规避
     长对话 1M 上下文漂移与自动压缩导致的吃书/忘设定问题。

用法：
  python3 scripts/build_context.py --vol vol01_renyin --ch 1
  python3 scripts/build_context.py --vol vol01_renyin --ch 5 --prev-chapters 1
"""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent


def read_if_exists(path: Path, required: bool = False) -> str:
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    if required:
        print(f"[ERROR] 缺少必需文件: {path}", file=sys.stderr)
        sys.exit(1)
    return ""


def estimate_tokens(text: str) -> int:
    # 中英文混合场景的保守估算：汉字约 0.8~1.2 token，英文约 0.25 token/char
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return int(cjk * 1.0 + other * 0.35)


def main() -> None:
    parser = argparse.ArgumentParser(description="组装单章无状态精准写作上下文包")
    parser.add_argument("--vol", required=True, help="卷目录名，例如 vol01_renyin")
    parser.add_argument("--ch", required=True, type=int, help="目标章节号，例如 1")
    parser.add_argument(
        "--prev-chapters",
        type=int,
        default=1,
        help="附带前几章的完整正文用于文风与场景无缝衔接（默认 1，不建议超过 2）",
    )
    parser.add_argument(
        "--include-truth",
        action="store_true",
        help="是否注入本卷上帝视角真相（默认不注入，防主笔写手意外剧透！仅在编剧阶段开启）",
    )
    args = parser.parse_args()

    vol_dir = ROOT / "03_volumes" / args.vol
    if not vol_dir.exists():
        print(f"[ERROR] 卷目录不存在: {vol_dir}", file=sys.stderr)
        sys.exit(1)

    vol_prefix = args.vol.split("_")[0]  # e.g. vol01
    ch_tag = f"ch{args.ch:03d}"

    sections: list[tuple[str, str]] = []

    # Layer 1: Immutable World Rules & Relics & Foreshadowing
    sections.append(
        ("一、世界观铁律", read_if_exists(ROOT / "01_bible" / "world_rules.md", required=True))
    )
    sections.append(
        ("二、典故遗物登记册", read_if_exists(ROOT / "01_bible" / "relics_registry.md", required=True))
    )
    sections.append(
        ("三、全书伏笔账本", read_if_exists(ROOT / "01_bible" / "foreshadowing_ledger.md", required=True))
    )

    # Optional: Master Truth (off by default for writer to enforce strict info asymmetry)
    if args.include_truth:
        truth = read_if_exists(vol_dir / f"{vol_prefix}_master_truth.md")
        if truth:
            sections.append(("【编剧专用】本卷底层真相", truth))

    # Layer 2: Character Static Profiles
    protagonist = read_if_exists(ROOT / "02_characters" / "profiles" / "li_chenyan.md", required=True)
    cast = read_if_exists(ROOT / "02_characters" / "profiles" / f"{vol_prefix}_cast.md")
    sections.append(("四、主角与本卷群像静态档案", f"{protagonist}\n\n---\n\n{cast}".strip()))

    # Layer 3: Dynamic State Snapshot (SSOT for wounds/items/information asymmetry)
    state_yaml = read_if_exists(
        ROOT / "02_characters" / "state_snapshots" / f"{vol_prefix}_state.yaml",
        required=True,
    )
    sections.append(
        ("五、当前动态状态机（严格遵守 knows 与 does_not_know 信息差！）", f"```yaml\n{state_yaml}\n```")
    )

    # Layer 4: Rolling Summaries & Previous Chapter(s)
    summaries = read_if_exists(vol_dir / "summaries" / "chapter_summaries.md")
    if summaries:
        sections.append(("六、本卷已发生剧情硬事实摘要", summaries))

    if args.ch > 1 and args.prev_chapters > 0:
        prev_blocks = []
        start_ch = max(1, args.ch - args.prev_chapters)
        for p_ch in range(start_ch, args.ch):
            p_path = vol_dir / "drafts" / f"ch{p_ch:03d}.md"
            p_text = read_if_exists(p_path)
            if p_text:
                prev_blocks.append(f"### 上文衔接：第 {p_ch:03d} 章正文\n\n{p_text}")
            else:
                print(f"[WARN] 未找到上一章正文用于衔接: {p_path}")
        if prev_blocks:
            sections.append(("七、紧邻上文正文（保持文风与动作无缝连贯）", "\n\n---\n\n".join(prev_blocks)))

    # Layer 5: Current Chapter Beat Sheet
    beat_path = vol_dir / "outlines" / f"{ch_tag}_beat.md"
    beat_text = read_if_exists(beat_path, required=True)
    sections.append((f"八、本章分镜细纲（{ch_tag}，请严格按此执行）", beat_text))

    # Assemble final context packet
    output_lines = [
        f"# 单章写作精准上下文包 | 卷：{args.vol} | 章节：{ch_tag}",
        "",
        "> 使用说明：请在新开的 Gemini 对话中将 `prompts/01_writer_system.md` 设为 System Instruction，然后将本文件内容完整发送，直接产出本章初稿。",
        "",
    ]
    for title, body in sections:
        if body:
            output_lines.append(f"## {title}")
            output_lines.append("")
            output_lines.append(body)
            output_lines.append("")
            output_lines.append("---")
            output_lines.append("")

    final_text = "\n".join(output_lines).strip() + "\n"

    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    out_path = build_dir / f"{args.vol}_{ch_tag}_context.md"
    out_path.write_text(final_text, encoding="utf-8")

    est_tokens = estimate_tokens(final_text)
    print(f"[OK] 上下文包生成成功: {out_path}")
    print(f"     总字符数: {len(final_text):,} | 预估 Token: ~{est_tokens:,}")
    if est_tokens > 20000:
        print(
            "[WARN] 上下文超过 20,000 Token！建议归档早期章节摘要或拆分非活跃配角档案，以维持模型最高推理精度。"
        )
    else:
        print("[OK] 上下文体积处于 Gemini 黄金高精度区间（< 20k Token）。")


if __name__ == "__main__":
    main()
