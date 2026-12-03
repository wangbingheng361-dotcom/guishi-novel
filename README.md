# 《诡史鉴伪》长篇工程化写作工作流（Gemini 长期主义架构）

> **核心设计理念**：不依赖单对话的 1M 上下文窗口或阈值自动压缩。将全书所有事实、状态、信息差、伏笔外置为磁盘上的**单一事实源（Single Source of Truth）**；每写一章，通过脚本组装一份 **8k~15k Token 的零噪音精准上下文包**，在全新会话中让 Gemini 以最高精度产出，写完立刻质检并回写状态机。

---

## 一、 工程目录结构

```text
guishi-novel/
├── README.md                          # 本手册（总控SOP）
├── 01_bible/                          # 【不可变/低频变更层】全书底盘与总轨道
│   ├── quality_constitution.md        # 大精品防幻觉与逻辑工程宪章（9大复盘 + 8条一票否决铁律）
│   ├── series_master_plan.md          # 全书总控蓝图（核心真相/世界观0-100%披露/6卷规划/大结局）
│   ├── novel_bible.md                 # 全书核心设定圣经与受众铁律
│   ├── world_rules.md                 # 世界观铁律（活史剧场 × 伪史错位）
│   ├── relics_registry.md             # 【典故遗物】全书登记册（效果/代价/归属）
│   └── foreshadowing_ledger.md        # 全书伏笔账本（编号/埋点/预期回收/状态）
├── 02_characters/                     # 【人物与动态状态层】防吃书核心
│   ├── profiles/                      # 静态深度档案（性格/口癖/微动作/底线）
│   │   ├── li_chenyan.md
│   │   └── vol01_cast.md
│   └── state_snapshots/               # 动态状态机（每章结束更新！）
│       └── vol01_state.yaml           # 伤势/体力/持物/诅咒冷却/【信息差矩阵】/猜忌值
├── 03_volumes/                        # 【分卷与章节生产层】
│   └── vol01_renyin/
│       ├── vol01_master_truth.md      # 本卷底层真相、完整规则表与跨卷桥接点
│       ├── vol01_arc_plan.md          # 本卷24章逐章导演轨道表（防AI脱轨核心！）
│       ├── outlines/                  # 单章细纲（导演分镜级）
│       │   └── ch001_beat.md
│       ├── summaries/                 # 滚动硬事实摘要（每章<=180字）
│       │   └── chapter_summaries.md
│       └── drafts/                    # 正文稿件（ch001.md, ch002.md...）
├── prompts/                           # 【四角色专属 System Prompt】
│   ├── 01_writer_system.md            # 主笔写手（文风规范 + 极严防AI味禁令）
│   ├── 02_beat_architect.md           # 编剧导演（细纲拆解 + 史料考据 + 信息差校验）
│   ├── 03_editor_qa.md                # 毒舌主编（逻辑漏洞/降智审查/爽点节奏质检）
│   └── 04_archivist.md                # 档案管理员（正文->硬摘要 + YAML状态机更新）
└── scripts/                           # 【自动化工程脚本】
    ├── build_context.py               # 无状态上下文组装器（生成单章精准Prompt包）
    └── lint_chapter.py                # 去AI味正则扫描 + 番茄手机端排版质检工具
```

---

## 二、 单章工业化生产 SOP（四步闭环）

每写一章（2,200~2,600 字），严格按以下 4 步执行，**每一步均可在全新窗口中运行，彻底免疫上下文压缩失真**：

### Step 1：导演定拍 & 史料校验（用 `prompts/02_beat_architect.md`）
* 输入：`vol01_master_truth.md` + `vol01_state.yaml` + 上章摘要 + 你的本章思路。
* 输出：生成 `outlines/chXXX_beat.md`（拆解为 3~5 场戏，标明**本场史料硬细节、各角色信息差边界、潜台词博弈、章末钩子**）。
* **人工把关**：确认爽点、节奏与逻辑无硬伤再进下一步。

### Step 2：无状态装配 & 正文起草（用 `scripts/build_context.py` + `prompts/01_writer_system.md`）
* 运行命令生成精准上下文包：
  ```bash
  python3 scripts/build_context.py --vol vol01_renyin --ch 1
  ```
* 脚本会自动将**世界铁律 + 活跃人物档案 + 当前动态状态YAML + 伏笔账本 + 滚动摘要 + 上一章正文（如有） + 本章细纲**打包输出为 `build/ch001_context.md`。
* 将 `prompts/01_writer_system.md` 作为 System Instruction，将 `ch001_context.md` 发给 Gemini 生成初稿，保存至 `drafts/ch001.md`。

### Step 3：自动化脚本质检 + 毒舌主编审稿（用 `scripts/lint_chapter.py` + `prompts/03_editor_qa.md`）
* 先跑自动化扫描：
  ```bash
  python3 scripts/lint_chapter.py 03_volumes/vol01_renyin/drafts/ch001.md
  ```
  自动揪出：**AI 高频套话黑名单、超长手机段落、对话占比失衡、标点与字数异常**。
* 再把正文 + `vol01_state.yaml` 丢给 `prompts/03_editor_qa.md`，专项审查：**是否出现全知视角泄密（信息差穿帮）、配角是否降智、史料是否穿越、章末钩子够不够狠**。
* **人工精修定稿**（注入灵魂、润色极具网感的对话与情绪张力）。

### Step 4：状态机归档（用 `prompts/04_archivist.md`）
* 将定稿正文丢给档案管理员 Prompt，产出三段结构化更新：
  1. 追加一条 `<=180字` 的硬事实摘要到 `summaries/chapter_summaries.md`；
  2. 更新 `state_snapshots/vol01_state.yaml`（伤势、消耗、新获得信息、角色间猜忌度变化）；
  3. 更新 `01_bible/foreshadowing_ledger.md`（登记新埋伏笔，标记已回收伏笔）。
* `git commit -m "vol01 ch001 finalized"`，进入下一章！
