# 示例：项目卡（`repo_watch/library/<作者>__<项目名>.md`）

> ⚠️ 项目名与数字均为示例数据，不对应真实仓库。

```markdown
---
name: example-org/h3-firstlast-workflow
url: https://github.com/example-org/h3-firstlast-workflow
type: video-model
stars: 96
created: 2026-11-29
pushed: 2026-12-05
license: 无
direction: [video-gen]
relevance: 高
status: 已试
first_seen: 2026-12-17
last_checked: 2026-12-20
sources: [周报_2026-12-17]
---

# h3-firstlast-workflow

## 一句话
首尾帧接续工作流，2/4 步加速，自带同步音频。

## 它解决我什么
多条镜头之间接不上、画面偶尔发灰；本机已有对应权重，几乎零下载就能试。

## 关键事实（必须能在原文核对）
- README 实测：3060 12GB / 768P / 8 秒 / 4 步 ≈ 404 秒
- 依赖一个适配节点（需装进 ComfyUI），不额外占磁盘
- 必答项（video-model）：权重体积 / 显存要求 / 单条耗时 / 首尾帧支持 ✅

## 上手成本
中｜要装一个节点（动 ComfyUI，装前先出影响评估）｜不花钱｜不占额外磁盘

## 我的结论
值得用。480P 5 秒验证接缝正常，已接进日常流程。

## 变更记录
- 2026-12-17 建卡（周报_2026-12-17）
- 2026-12-20 候选 → 已试：480P 5 秒跑通，接缝正常
```

## 为什么这么记

| 设计 | 原因 |
|---|---|
| frontmatter 结构化 | 机器能筛「status=已试 且 direction=video-gen」，能统计、能复盘 |
| 固定五小节 | 人和 AI 都能 30 秒判断值不值得点开 |
| 「关键事实」要求可核对 | 防止半年后自己都不信当时的判断 |
| 「变更记录」只追加 | 状态变化是历史，改写等于抹掉证据 |
| 「已弃」必须写原因 | 半年后最想知道的就是"当初为什么不继续" |
