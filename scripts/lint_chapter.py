#!/usr/bin/env python3
"""
去 AI 味 & 番茄手机端排版自动化质检脚本（Chapter Linter）
用途：在人工精修与审稿前，秒级扫描单章正文中的 AI 高频套话黑名单、
     手机端过长段落、对话占比失衡、结尾强行升华套话与字数区间。

用法：
  python3 scripts/lint_chapter.py 03_volumes/vol01_renyin/drafts/ch001.md
"""

from pathlib import Path
import re
import sys


# AI 高频套话与翻译腔黑名单（正则）
AI_SLOP_PATTERNS: list[tuple[str, str]] = [
    (r"不易察觉的弧度|玩味的笑|嘴角微微上扬|勾起一抹.*笑", "高频AI微表情套话（弧度/玩味/嘴角上扬）"),
    (r"(闪过|掠过)一丝(精光|寒芒|忌惮|复杂|异色|冷意|幽光|杀意)", "高频AI眼神套话（眼中闪过/掠过一丝…）"),
    (r"空气仿佛凝固|死一般的寂静|令人窒息的压迫感", "高频AI氛围套话（空气凝固/死一般寂静）"),
    (r"莫名的情绪涌上心头|掀起了惊涛骇浪|寒意顺着脊椎", "高频AI心理套话（惊涛骇浪/寒意顺着脊椎）"),
    (r"深吸了一口气|缓缓吐出一口浊气|长长吐出一口气", "高频AI过渡动作套话（深吸一口气）"),
    (r"不仅仅是.{1,25}更是|不是.{1,15}而是.{1,20}(不仅|更)", "AI议论文排比句式（不仅仅是…更是…）"),
    (r"时间仿佛静止|仿佛过了一个世纪", "陈旧时间停滞套话"),
    (r"瞳孔猛地一缩|倒吸一口凉气", "网文低质惊呼套话（慎用，优先用微动作替代）"),
]

# 结尾强行升华/说教黑名单（仅检测最后 3 段）
ENDING_CLICHE_PATTERNS: list[tuple[str, str]] = [
    (r"真正的(噩梦|考验|游戏|杀局|博弈)才刚刚开始", "典型AI烂俗结尾升华"),
    (r"(他|她)知道[，,].{2,20}(不会这么简单|远没有结束)", "典型AI预告式水尾"),
    (r"人性的(深渊|复杂|贪婪)|历史的(洪流|车轮)", "结尾强行拔高说教"),
]

# 生硬破折号“教科书插注”黑名单（铁律 7：必须用逗号/短句自然融入语流）
DASH_GLOSS_PATTERNS: list[tuple[str, str]] = [
    (r"——\s*(也就是|就是|一种|说白了|即|指|也就是指)", "生硬破折号教科书式插注（请改为逗号或短句自然融入）"),
    (r"——\s*(明代|古代|宫廷|大明).{0,10}(常穿|常用|特有|所指)", "生硬破折号名词解释（请改为自然从句/短句）"),
]

# 出戏“游戏攻略本/系统规则”违禁词黑名单（铁律 3：严禁活史剧场降维成密室游戏）
GAMEY_PATTERNS: list[tuple[str, str]] = [
    (r"系统规则|副本任务|通关条件|通关攻略|系统提示|任务面板|属性面板", "出戏网游/系统攻略术语（违反活史剧场铁律）"),
    (r"(?<![a-zA-Z])(NPC|BOSS|Bug)(?![a-zA-Z])", "正文出现英文游戏黑话（请改为真实语境中文表达）"),
]


def count_cjk(text: str) -> int:
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


def lint_file(path: Path) -> int:
    if not path.exists():
        print(f"[ERROR] 文件不存在: {path}", file=sys.stderr)
        return 2

    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    paragraphs = [
        (idx + 1, ln.strip())
        for idx, ln in enumerate(lines)
        if ln.strip() and not ln.strip().startswith("#")
    ]

    total_cjk = sum(count_cjk(p) for _, p in paragraphs)
    dialogue_cjk = 0
    for _, p in paragraphs:
        for m in re.finditer(r"“[^”]*”", p):
            dialogue_cjk += count_cjk(m.group(0))

    dialogue_ratio = (dialogue_cjk / total_cjk * 100) if total_cjk > 0 else 0.0

    issues = 0
    print(f"================ 章节自动化质检报告：{path.name} ================")
    print(f"净中文字数：{total_cjk:,} 字（建议番茄单章区间：2,000 ~ 2,800 字）")
    print(f"对话字数占比：{dialogue_ratio:.1f}%（建议悬疑智斗区间：30% ~ 60%）")
    print(f"有效段落数：{len(paragraphs)} 段")
    print("------------------------------------------------------------------")

    # 1. 字数检查
    if total_cjk < 1800:
        print(f"[WARN] 字数偏短（{total_cjk} 字），建议扩充细节博弈至 2,200 字以上。")
        issues += 1
    elif total_cjk > 3200:
        print(f"[WARN] 单章偏长（{total_cjk} 字），手机端节奏可能拖沓，建议拆章或精简。")
        issues += 1

    # 2. 对话占比检查
    if dialogue_ratio < 22.0:
        print(f"[WARN] 对话占比偏低（{dialogue_ratio:.1f}%），注意排查是否有大段枯燥旁白。")
        issues += 1
    elif dialogue_ratio > 72.0:
        print(f"[WARN] 对话占比过高（{dialogue_ratio:.1f}%），注意补充动作、器物与环境白描。")
        issues += 1

    # 3. 手机端过长段落检查
    long_paras = [(ln_no, count_cjk(p), p[:28]) for ln_no, p in paragraphs if count_cjk(p) > 125]
    if long_paras:
        print(f"\n[FAIL] 发现 {len(long_paras)} 处手机端过长段落（>125字，建议拆分换行）：")
        for ln_no, cnt, preview in long_paras:
            print(f"  - 第 {ln_no} 行（{cnt} 字）：{preview}...")
        issues += len(long_paras)
    else:
        print("[PASS] 手机端段落长度检查通过（无超过 125 字的文字墙）。")

    # 4. AI 套话黑名单扫描
    slop_hits = []
    for ln_no, p in paragraphs:
        for pat, desc in AI_SLOP_PATTERNS:
            for m in re.finditer(pat, p):
                slop_hits.append((ln_no, desc, m.group(0)))

    if slop_hits:
        print(f"\n[FAIL] 命中 {len(slop_hits)} 处 AI 高频套话黑名单（请全部替换为白描/微动作）：")
        for ln_no, desc, snippet in slop_hits:
            print(f"  - 第 {ln_no} 行 | {desc} | 命中：「{snippet}」")
        issues += len(slop_hits)
    else:
        print("[PASS] AI 高频套话黑名单扫描 0 命中！")

    # 5. 结尾升华检查
    tail_paras = paragraphs[-3:] if len(paragraphs) >= 3 else paragraphs
    tail_hits = []
    for ln_no, p in tail_paras:
        for pat, desc in ENDING_CLICHE_PATTERNS:
            for m in re.finditer(pat, p):
                tail_hits.append((ln_no, desc, m.group(0)))

    if tail_hits:
        print(f"\n[FAIL] 章节末尾命中 {len(tail_hits)} 处 AI 烂俗升华/水尾（应改为刀锋断章）：")
        for ln_no, desc, snippet in tail_hits:
            print(f"  - 第 {ln_no} 行 | {desc} | 命中：「{snippet}」")
        issues += len(tail_hits)
    else:
        print("[PASS] 章节末尾无烂俗升华/说教套话。")

    # 6. 破折号生硬插注与破折号过载扫描（铁律 7）
    dash_gloss_hits = []
    total_dashes = 0
    for ln_no, p in paragraphs:
        total_dashes += len(re.findall(r"——", p))
        for pat, desc in DASH_GLOSS_PATTERNS:
            for m in re.finditer(pat, p):
                dash_gloss_hits.append((ln_no, desc, m.group(0)))

    if dash_gloss_hits:
        print(f"\n[FAIL] 命中 {len(dash_gloss_hits)} 处生硬破折号插注（铁律 7 违规）：")
        for ln_no, desc, snippet in dash_gloss_hits:
            print(f"  - 第 {ln_no} 行 | {desc} | 命中：「{snippet}」")
        issues += len(dash_gloss_hits)
    else:
        print("[PASS] 破折号生硬插注扫描 0 命中。")

    if total_dashes > 8:
        print(f"[WARN] 全章破折号偏多（共 {total_dashes} 处，建议 <= 8 处），请排查是否有过度停顿或碎片化解释。")
        issues += 1

    # 7. 出戏游戏攻略词扫描（铁律 3）
    gamey_hits = []
    for ln_no, p in paragraphs:
        for pat, desc in GAMEY_PATTERNS:
            for m in re.finditer(pat, p):
                gamey_hits.append((ln_no, desc, m.group(0)))

    if gamey_hits:
        print(f"\n[FAIL] 命中 {len(gamey_hits)} 处出戏游戏攻略术语（铁律 3 违规）：")
        for ln_no, desc, snippet in gamey_hits:
            print(f"  - 第 {ln_no} 行 | {desc} | 命中：「{snippet}」")
        issues += len(gamey_hits)
    else:
        print("[PASS] 活史沉浸感检查通过（无出戏游戏攻略术语）。")

    print("==================================================================")
    if issues == 0:
        print("质检结论：PASSED（可进入人工精修与 03_editor_qa.md 逻辑审稿）")
        return 0
    print(f"质检结论：发现 {issues} 项待优化问题，请先清理后再定稿。")
    return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python3 scripts/lint_chapter.py <章节markdown路径>", file=sys.stderr)
        sys.exit(2)
    sys.exit(lint_file(Path(sys.argv[1])))
