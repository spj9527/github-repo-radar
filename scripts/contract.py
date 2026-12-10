#!/usr/bin/env python3
"""contract.py — 契约的生成 / 人读镜像 / 中文复述（零依赖）

契约有两份，永远成对：
  radar.contract.json   机器读（脚本用它跑）
  radar.contract.md     人读（自动生成，不手改）

用法：
  python contract.py init   --state-dir <目录>          # 生成 1.2 默认契约（6 个预设方向）
  python contract.py show   --contract <json>           # 用中文把当前配置整段复述出来（首轮/改完给你核对）
  python contract.py mirror --contract <json>           # 由 json 重新生成 md 镜像（每次改完都跑一次）

为什么留 md 镜像：你和我都不该去读 JSON。改只改 json（或让我改），md 每次自动重生成。
"""

import argparse
import datetime
import json
import os

PRESET_DIRECTIONS = [
    {
        "id": "comfyui",
        "name": "ComfyUI 节点 / 工作流",
        "want": "能在本机显卡上跑通的节点：视频接续、版画/线稿转绘、批量出图",
        "avoid": "需要超大显存、要 Mac、核心功能要付费云 API",
        "keywords": ["comfyui"],
        "queries": ["comfyui created:>{since}", "comfyui pushed:>{since7} stars:>50"],
        "min_stars": 10,
        "weight": 1,
        "status": "on",
        "note": "小视频与出图线的落点",
    },
    {
        "id": "video-gen",
        "name": "开源视频生成 / 首尾帧 / 一致性",
        "want": "画面稳、能接首尾帧、显存友好的视频模型或推理框架",
        "avoid": "需要多卡 / 80G 显存才跑得动",
        "keywords": ["video generation"],
        "queries": ["video generation created:>{since}",
                    "first last frame video created:>{since}"],
        "min_stars": 10,
        "weight": 1,
        "status": "on",
        "note": "小视频的模型底座",
    },
    {
        "id": "video-auto",
        "name": "视频创作自动化（分镜 / 字幕 / 配音 / 剪辑）",
        "want": "从文案到成片的自动化：分镜、字幕、本地配音、自动剪辑",
        "avoid": "全靠云端付费配音",
        "keywords": ["storyboard", "分镜"],
        "queries": ["分镜 created:>{since}", "storyboard created:>{since}"],
        "min_stars": 10,
        "weight": 0.6,
        "status": "on",
        "note": "最缺编剧/分镜这一环",
    },
    {
        "id": "tender",
        "name": "招投标 / 技术方案文档",
        "want": "找标、读标、按评分点写技术标、Word 出件、废标检查",
        "avoid": "只做标讯聚合却号称全能（找标和写标要分开看）",
        "keywords": ["投标", "标书"],
        "queries": ["投标 created:>{since}", "标书 created:>{since}"],
        "min_stars": 10,
        "weight": 1,
        "status": "on",
        "note": "现金流业务，星数普遍偏低",
    },
    {
        "id": "ecom-wenchuang",
        "name": "电商 / 文创图文与上架",
        "want": "产品图批量处理、详情页生成、平台内容发布自动化",
        "avoid": "强依赖付费图像 API、踩平台风控的批量操作",
        "keywords": ["小红书", "ecommerce image"],
        "queries": ["小红书 created:>{since7}", "ecommerce image created:>{since}"],
        "min_stars": 10,
        "weight": 0.6,
        "status": "on",
        "note": "上架图与内容运营",
    },
    {
        "id": "local-rag",
        "name": "本地记忆 / 知识库 / RAG",
        "want": "纯本地、能离线、比自己现在这套更省事的记忆或检索方案",
        "avoid": "必须 Docker + 大数据库才有价值的重方案",
        "keywords": ["agent memory", "local rag"],
        "queries": ["agent memory created:>{since}", "local rag created:>{since}"],
        "min_stars": 10,
        "weight": 0.3,
        "status": "on",
        "note": "只在明显更省事时才推",
    },
]

DEFAULT = {
    "version": "1.2",
    "state_dir": "./repo_watch",
    "language": "zh",
    "window_days": 14,
    "max_items": 8,
    "min_relevance": "medium",
    "card_policy": "high_only",
    "admission": {"min_stars": 10, "min_score": 8},
    "quota": {"per_direction_floor": 1, "by_weight": True},
    "time_gate": {"enabled": False,
                  "rule": "工作日 09:00-11:59 / 14:00-17:59 只回 [SILENT] 并结束"},
    "audience": {"who": "", "hardware": "", "jobs": [], "already_have": [], "avoid": []},
    "directions": PRESET_DIRECTIONS,
    "scoring": {"high": ">=8", "medium": "5-7", "drop": "<5"},
    "low_star_flag": {"enabled": True, "min": 10, "max": 29,
                      "label": "低星小众（未验证是否有人用）"},
    "output": {"archive": "<state_dir>/周报_<YYYY-MM-DD>.md",
               "mirror": "<state_dir>/radar.contract.md"},
}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cmd_init(a):
    root = os.path.abspath(a.state_dir)
    os.makedirs(root, exist_ok=True)
    c = json.loads(json.dumps(DEFAULT, ensure_ascii=False))
    c["state_dir"] = root.replace("\\", "/")
    p = os.path.join(root, "radar.contract.json")
    if os.path.exists(p) and not a.force:
        print(f"[contract] 已存在，未覆盖：{p}（要覆盖加 --force）")
    else:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
        print(f"[contract] 已生成：{p}")
    write_mirror(p, c)


def write_mirror(p, c):
    d = os.path.dirname(os.path.abspath(p))
    out = os.path.join(d, "radar.contract.md")
    L = []
    L.append("# 项目雷达 · 配置（人读版）\n")
    L.append("> 本文件由 `contract.py mirror` 自动生成，**不要手改**；改配置请改 `radar.contract.json`"
             "（或直接跟我说一句，我改完自动重生成这一份）。\n")
    L.append(f"生成时间：{datetime.datetime.now():%Y-%m-%d %H:%M}\n")
    L.append("## 基本设置\n")
    L.append(f"- 库目录：`{c.get('state_dir')}`")
    L.append(f"- 时间窗：最近 {c.get('window_days')} 天　｜　每期最多 {c.get('max_items')} 条")
    L.append(f"- 建卡门槛：{'只有高相关建卡' if c.get('card_policy') == 'high_only' else '每条都建卡'}")
    ad = c.get("admission", {})
    L.append(f"- 准入线：最低 {ad.get('min_stars')} 星；相关性通过分 {ad.get('min_score')}/12")
    q = c.get("quota", {})
    L.append(f"- 名额分配：按权重抢，每个启用方向保底 {q.get('per_direction_floor', 1)} 条")
    tg = c.get("time_gate", {})
    L.append(f"- 成本守卫：{'开' if tg.get('enabled') else '关'}"
             + (f"（{tg.get('rule')}）" if tg.get("enabled") else ""))
    ls = c.get("low_star_flag", {})
    if ls.get("enabled"):
        L.append(f"- 低星标注：{ls.get('min')}–{ls.get('max')} 星的项目会标「{ls.get('label')}」")
    au = c.get("audience", {})
    L.append("\n## 给谁用\n")
    L.append(f"- 画像：{au.get('who') or '（未填）'}")
    L.append(f"- 硬件：{au.get('hardware') or '（未填）'}")
    if au.get("jobs"):
        L.append("- 正在忙的事：")
        for j in au["jobs"]:
            L.append(f"  - {j}")
    L.append("\n## 兴趣方向\n")
    L.append("| # | 方向 | 状态 | 权重 | 看什么 | 不要什么 |")
    L.append("|---|---|---|---|---|---|")
    for i, d_ in enumerate(c.get("directions", []), 1):
        L.append(f"| {i} | {d_.get('name')} | {'启用' if d_.get('status', 'on') == 'on' else '暂停'} "
                 f"| {d_.get('weight', 1)} | {d_.get('want', '')} | {d_.get('avoid', '') or '—'} |")
    L.append("\n## 搜索语法（机器用，一般不用看）\n")
    for d_ in c.get("directions", []):
        L.append(f"- **{d_.get('id')}**：`{'` / `'.join(d_.get('queries', []))}`")
    L.append("\n## 输出\n")
    L.append(f"- 周报：`{c.get('output', {}).get('archive')}`")
    L.append(f"- 卡片库：`{os.path.join(c.get('state_dir', ''), 'library')}`")
    L.append("- 原始数据：`<state_dir>/raw/<日期>/`（永久保留）")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"[contract] 人读镜像已更新：{out}")


def cmd_mirror(a):
    write_mirror(a.contract, load(a.contract))


def cmd_show(a):
    c = load(a.contract)
    au = c.get("audience", {})
    ad = c.get("admission", {})
    print("【当前配置】")
    print(f"库目录：{c.get('state_dir')}")
    print(f"时间窗 {c.get('window_days')} 天，每期最多 {c.get('max_items')} 条，"
          f"{'只给高相关建卡' if c.get('card_policy') == 'high_only' else '每条都建卡'}")
    print(f"准入：最低 {ad.get('min_stars')} 星，通过分 {ad.get('min_score')}/12")
    print(f"画像：{au.get('who') or '（未填）'}｜硬件：{au.get('hardware') or '（未填）'}")
    if au.get("jobs"):
        print("在忙：" + "；".join(au["jobs"]))
    print("方向：")
    for i, d_ in enumerate(c.get("directions", []), 1):
        st = "启用" if d_.get("status", "on") == "on" else "暂停"
        print(f"  {i}. {d_.get('name')}〔{st}，权重 {d_.get('weight', 1)}〕— {d_.get('want', '')}")
    ls = c.get("low_star_flag", {})
    if ls.get("enabled"):
        print(f"低星标注：{ls.get('min')}–{ls.get('max')} 星会被标出来")


def main():
    ap = argparse.ArgumentParser(description="项目雷达契约工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init", help="生成 1.2 默认契约")
    i.add_argument("--state-dir", required=True)
    i.add_argument("--force", action="store_true")
    i.set_defaults(func=cmd_init)

    s = sub.add_parser("show", help="中文复述当前配置")
    s.add_argument("--contract", required=True)
    s.set_defaults(func=cmd_show)

    m = sub.add_parser("mirror", help="重建 md 人读镜像")
    m.add_argument("--contract", required=True)
    m.set_defaults(func=cmd_mirror)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
