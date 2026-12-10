# Changelog

## 1.2.0 — 2026-12-10

**设置方式改成纯对话**（去掉本地网页向导，删掉 `scripts/wizard.py`）

- 首次使用改为「先摊开 6 个预设方向 → 一轮问完三个确认 → 复述给你确认」，见 `references/onboarding.md`
- 契约改为双份：`radar.contract.json`（机器读）+ `radar.contract.md`（人读镜像，自动生成）
- 新增 `scripts/contract.py`：`init` 生成默认契约、`show` 中文复述、`mirror` 重建人读镜像

**评分与名额**

- 准入门槛默认降到 **10 星**（原来 30），10–29 星的项目强制标注「低星小众（未验证是否有人用）」
- 名额分配改为「每个启用方向保底 1 条 + 余量按权重抢」，冷门方向不会被热门方向挤死
- 额度策略：开跑前先 `repo_radar.py limits`；未配 token 时先粗筛到 ≤12 个候选再核数，中途限流就明说中断

**产出**

- 周报固定 6 段、每期必写（0 条也写）；`raw/` 原始数据永久保留
- 卡片库入库列为标准步骤（`library.py new/set-status/index`），状态机 `候选→已读→已试→已用/已弃`
- 新增 `references/card-skeletons.md`：五种输出的完整骨架（简报 / 周报 / 项目卡 / 评估卡 / 月度复盘）

**工程**

- 新增 `repo_radar.py limits`：显示 token 来源与剩余额度（已配 5000 次/小时 / 未配 60 次/小时 + 提醒）
- 新增 `scripts/validate_skill.py`：按 Agent Skills 规范零依赖自检
- frontmatter 改为规范兼容写法（不再用 `[a, b]` flow 列表，版本/作者下沉到 metadata）
- 新增 `references/USAGE.md`（完整使用说明，给人看）

## 1.1.0 — 2026-12-10

- 增加本地网页设置页（`wizard.py`）——已于 1.2.0 移除
- 增加卡片库脚本 `library.py`
- SKILL.md 补充「对齐 open standard」章节与跨智能体目录表

## 1.0.0 — 2026-12-10

- 首个版本：契约驱动（方向/画像/门槛/路径）+ 固定 7 步流程 + 三个脚本（发现核数 / 去重记账 / 自检）
