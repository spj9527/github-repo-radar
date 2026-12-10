# github-repo-radar

![CI](https://github.com/spj9527/github-repo-radar/actions/workflows/validate.yml/badge.svg)
![License](https://img.shields.io/github/license/spj9527/github-repo-radar)
![Version](https://img.shields.io/github/v/tag/spj9527/github-repo-radar)

> 一个会自己记笔记的 GitHub 项目雷达：按你关心的几个方向每周扫一遍，去重、核真实星数、打分，把有用的挑出来并沉淀成可检索的卡片库。
>
> A configurable weekly GitHub scout skill for AI agents — one contract file decides *what* to watch, the workflow and scripts stay fixed.

**适合谁**：手上同时在忙几件事、每周想看"这个方向有没有新工具冒出来"、又不想被一堆星标博眼球的项目淹没的人。
**不适合**：只想查某一个具体仓库（直接看网页更快）。

---

## 它解决什么问题

在 GitHub 上找新项目，真实的痛点是这四个：

1. **搜到一堆，但不知道哪个跟你有关** —— 所以按"你在忙哪三件事"打分，不是按星数排
2. **上周推过的这周又推一遍** —— 所以有 `seen.json` 去重，推过的自动跳过
3. **数字不敢信** —— 所以星数/建库日/最后提交一律走 GitHub 官方接口实时查，不许估、不许编
4. **看过就忘** —— 所以每个值得的项目落成一张卡片，带状态机（候选→已读→已试→已用/已弃），"放弃的原因"被强制记录

---

## 特点

- **零依赖**：纯 Python 标准库，不装任何包，不碰你的环境（不需要 GPU、不需要 Docker）
- **对话式配置**：第一次用会说人话把 6 个预设方向报给你，改不改都行；之后"停掉小红书方向""多看点招投标"一句话搞定
- **内核固定 / 外挂可换**：方向、门槛、画像全在 `radar.contract.json`，流程与脚本不动 —— 换行业的人也能直接用
- **人机共读的产出**：简报给人 30 秒扫，卡片给人和 AI 长期查（YAML 头 + 固定五小节）
- **不编造**：搜不到就写"本期没找到"；额度不够就明说"本期中断，下期补"

---

## 快速开始

```bash
git clone https://github.com/spj9527/github-repo-radar.git
# 拷到你的智能体的技能目录
cp -r github-repo-radar ~/.claude/skills/        # Claude Code
cp -r github-repo-radar ~/.agents/skills/        # Codex / Antigravity / Gemini CLI / Copilot
cp -r github-repo-radar <HERMES_HOME>/skills/    # Hermes
```

> Windows 用户：也可以直接下载 [zip](https://github.com/spj9527/github-repo-radar/archive/refs/heads/main.zip) 解压，把整个 `github-repo-radar` 文件夹放进上面的技能目录。

然后对它说一句：

> 帮我弄个项目雷达，每周找点有用的新项目

它会先摊开 6 个预设方向，再问三个确认（你在忙哪三件事/机器配置、库放哪、门槛用不用默认）。**懒得答就回「按推荐」。**

### 建议：配一个只读 Token

不配也能跑，但额度只有 **60 次/小时**，一期（6 个方向 × 2 条查询 + 逐个核数）经常不够。配一个只读 token 就是 **5000 次/小时**。

```bash
# 在 ~/.hermes/.env 或 $HERMES_HOME/.env 里加一行
GITHUB_TOKEN=github_pat_xxxxxxxx
```

生成方法（只勾 Public repositories read-only 就够）：见 [references/USAGE.md](references/USAGE.md) 的「Token 与额度」。随时可以自查：

```bash
python scripts/repo_radar.py limits
```

---

## 首轮对话长这样

```
助手：我先把默认的 6 个方向报给你，不合适可以直接说「第 3 个删掉」「第 5 个换成 XX」。
  1. ComfyUI 节点/工作流  2. 开源视频生成/首尾帧  3. 视频创作自动化
  4. 招投标/方案文档      5. 电商/文创图文       6. 本地记忆/知识库
  如果你的行业不是这些，直接说「我主要做 XX」，我按你的三件事整套换掉。

  另外三件：① 你在忙哪三件事、机器什么配置？② 库放哪、多久跑一次？
  ③ 门槛用默认吗（10 星起 / 14 天窗 / 每期 8 条 / 只给高相关建卡）？答不上来就回「按推荐」。
```

---

## 产出长这样

**简报**（对话里，30 秒扫完）：

```
【本期雷达 · 2026-12-17】扫了 6 个方向，候选 41 个，报 3 高 5 中
高相关
- **example-org/comfyui-tile-upscaler**（183★，11-23 建库）— 分块放大节点，16G 卡可用
  · 解决你什么：产品图放大后直接进激光雕刻
  · 难度：中（要装节点，不花钱）
本期没找到：版画/线稿专用节点
最值得试：先跑 480P 5 秒验证接缝
```

**卡片**（`repo_watch/library/`，人和 AI 都能读，状态可流转）：

```markdown
---
name: example-org/comfyui-tile-upscaler
type: comfyui-node
stars: 183
license: MIT
direction: [comfyui]
relevance: 高
status: 候选
---
## 一句话 / ## 它解决我什么 / ## 关键事实 / ## 上手成本 / ## 我的结论 / ## 变更记录
```

完整示例见 [`examples/`](examples/)。

---

## 目录结构

```
github-repo-radar/
├── SKILL.md                     技能说明书（Agent Skills 标准格式）
├── scripts/
│   ├── repo_radar.py            发现 / 核数 / 去重 / 记账 / 额度检查
│   ├── library.py               建卡 / 改状态 / 重建索引
│   ├── contract.py              生成默认契约 / 中文复述 / 人读镜像
│   └── validate_skill.py        按规范自检本技能（零依赖）
├── references/
│   ├── USAGE.md                 完整使用说明（给人看）
│   ├── onboarding.md            首轮对话话术 + 日常改方向
│   ├── card-skeletons.md        五种输出的骨架（简报/周报/卡片/评估/复盘）
│   └── directions-library.md    方向库：现成搜索语法 + 判定标准
├── assets/radar.contract.example.json   契约模板
└── examples/                    产出示例
```

运行时产物（不提交到 git）：

```
repo_watch/
├── radar.contract.json / radar.contract.md   配置（机器读 / 人读）
├── seen.json                                  去重记录
├── raw/<日期>/                                每期原始数据（证据）
├── library/ + index.md + index.jsonl          卡片与索引
└── 周报_<日期>.md                              每期报告
```

---

## 兼容性

Agent Skills 是跨智能体的开放标准（[agentskills.io](https://agentskills.io)），本仓库遵循该格式：

| 智能体 | 技能目录 |
|---|---|
| Claude Code | `.claude/skills/` · `~/.claude/skills/` |
| Codex / Antigravity | `.agents/skills/` · `~/.agents/skills/` |
| Cursor | `.cursor/skills/` |
| Gemini CLI | `.gemini/skills/` |
| GitHub Copilot | `.github/skills/` |
| Hermes | `$HERMES_HOME/skills/<category>/` |

运行环境：Python 3.8+，能访问 `api.github.com`。不需要 GPU、不需要联网搜索工具（直连接口）。

---

## 设计原则：内核固定，外挂可换

| 层 | 换人时常改吗 | 说明 |
|---|---|---|
| 契约 `radar.contract.json` | **只改这一层** | 方向、画像、门槛、路径；靠对话改，不用手写 |
| 流程（SKILL.md 8 步） | 不改 | 设置→发现→核数→去重→打分→写档→建卡→简报 |
| 脚本 | 不改 | 真实数字、去重、卡片、配置生成 |
| 输出骨架 | 不改 | 质量底线，防止换人后格式飘 |
| 硬规则 | 不改 | 不许估数、不许编、搜不到就说没找到 |

---

## 自检

```bash
python scripts/validate_skill.py .        # 零依赖，按 Agent Skills 规范检查
```

CI 里也会跑（`.github/workflows/validate.yml`），用的是官方参考实现 `skills-ref`。

---

## 状态与许可

- 版本 1.2.0，早期可用；接口和契约字段可能微调
- MIT License，见 [LICENSE](LICENSE)
- 变更记录见 [CHANGELOG.md](CHANGELOG.md)
