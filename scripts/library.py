#!/usr/bin/env python3
"""library.py — 项目卡片库：建卡 / 改状态 / 重建索引（零依赖）

一张卡 = 一个项目，永久文件，更新时覆盖正文但保留变更记录。
frontmatter 给机器筛，正文 5 小节给人读。

用法：
  # 建卡（Q1 才建）
  python library.py new --root ./repo_watch/library \\
      --name pixelaigc/ComfyUI-MiniMax-H3-pi-H3-Workflow --type comfyui-node \\
      --direction comfyui --relevance 高 --stars 183 --created 2026-11-23 \\
      --pushed 2026-11-23 --license 无 --url https://github.com/... \\
      --summary "H3 首尾帧工作流，2/4 步加速带同步音频" \\
      --evidence "3060 12GB 实测 768P/8s/4步≈404s" \\
      --cost "中；装 pi-H3 节点；不花钱" \\
      --verdict "值得试，先 480P 5 秒验证接续"

  # 改状态（候选/已读/已试/已用/已弃；弃必须给原因）
  python library.py set-status --root ... --name owner/repo --status 已试 \\
      --note "480P 5 秒跑通，接续正常"

  # 重建索引（index.md 给人看 / index.jsonl 给机器读）
  python library.py index --root ...

  # 列出（可按状态/方向筛）
  python library.py list --root ... [--status 候选] [--direction comfyui]

卡片类型（决定"关键事实"要答哪些必答题）：
  comfyui-node  节点/工作流   → 显存、依赖节点、ComfyUI 版本、模型放哪
  video-model   模型/引擎     → 权重大小、显存、单条耗时、首尾帧支持
  doc-tool      文档/标书     → 输入格式、输出格式、要不要联网/付费
  content-tool  内容/电商     → 平台、风控风险、是否纯本地
  library       通用库        → 语言、依赖、许可证、活跃度
"""

import argparse
import datetime
import json
import os
import re
import sys

TYPES = {
    "comfyui-node": ["显存要求", "依赖的节点包", "ComfyUI 版本", "模型放哪个目录"],
    "video-model": ["权重体积", "显存要求", "单条耗时", "首尾帧/一致性"],
    "doc-tool": ["输入格式", "输出格式", "是否联网/付费"],
    "content-tool": ["支持平台", "风控风险", "是否纯本地"],
    "library": ["语言/依赖", "运行环境", "许可证", "最近活跃"],
}
STATUSES = ["候选", "已读", "已试", "已用", "已弃"]


def slug(name):
    return name.replace("/", "__").replace(" ", "_")


def read_fm(path):
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    fm = {}
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip().strip('"')
    return fm, txt


def cmd_new(a):
    os.makedirs(a.root, exist_ok=True)
    path = os.path.join(a.root, slug(a.name) + ".md")
    today = a.date
    must = TYPES.get(a.type, TYPES["library"])
    existing = ""
    if os.path.exists(path):
        _, existing = read_fm(path)
        log = re.search(r"## 变更记录\n(.*)$", existing, re.S)
        existing = log.group(1).strip() if log else ""

    fact_lines = []
    if a.facts:
        for f in a.facts:
            fact_lines.append(f"- {f}")
    if a.evidence:
        fact_lines.append(f"- {a.evidence}")

    body = f"""---
name: {a.name}
url: {a.url}
type: {a.type}
stars: {a.stars}
created: {a.created}
pushed: {a.pushed}
license: {a.license}
direction: [{a.direction}]
relevance: {a.relevance}
status: {a.status}
first_seen: {a.first_seen or today}
last_checked: {today}
sources: [{a.source or ''}]
---

# {a.name.split('/')[-1]}

## 一句话
{a.summary}

## 它解决我什么
{a.why or '（待填：对应投标 / 小视频 / 归档 哪一件）'}

## 关键事实（必须能在原文核对）
{chr(10).join(fact_lines) if fact_lines else '（待填）'}

必答项（{a.type}）：{' / '.join(must)}

## 上手成本
{a.cost or '（待填：低/中/高 + 要装什么 + 花钱点 + 占多少磁盘）'}

## 我的结论
{a.verdict or '（待填）'}

## 变更记录
{existing + chr(10) if existing else ''}- {today} 建卡（{a.source or '手动'}）
"""
    open(path, "w", encoding="utf-8").write(body)
    print(f"[library] 卡片已写：{path}")
    rebuild(a.root)


def cmd_set_status(a):
    path = os.path.join(a.root, slug(a.name) + ".md")
    if not os.path.exists(path):
        raise SystemExit(f"[library] 找不到卡片：{path}")
    fm, txt = read_fm(path)
    if a.status not in STATUSES:
        raise SystemExit(f"[library] 状态只能是：{'/'.join(STATUSES)}")
    if a.status == "已弃" and not a.note:
        raise SystemExit("[library] 标「已弃」必须写原因（--note）")
    txt = re.sub(r"^status: .*$", f"status: {a.status}", txt, count=1, flags=re.M)
    today = a.date
    txt = re.sub(r"^last_checked: .*$", f"last_checked: {today}", txt, count=1, flags=re.M)
    txt = txt.rstrip() + f"\n- {today} {fm.get('status', '?')} → {a.status}：{a.note or ''}\n"
    open(path, "w", encoding="utf-8").write(txt)
    print(f"[library] {a.name}：{fm.get('status')} → {a.status}")
    rebuild(a.root)


def collect(root):
    rows = []
    for fn in sorted(os.listdir(root)):
        if not fn.endswith(".md"):
            continue
        fm, _ = read_fm(os.path.join(root, fn))
        if fm.get("name"):
            fm["_file"] = fn
            rows.append(fm)
    return rows


def rebuild(root):
    rows = collect(root)
    root_dir = os.path.dirname(os.path.normpath(root))
    with open(os.path.join(root_dir, "index.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False) + "\n")
    lines = ["# 项目库索引", "",
             f"> 自动生成，勿手改。共 {len(rows)} 张卡。时间：见文件修改时间。", ""]
    for st in STATUSES:
        sel = [r for r in rows if r.get("status") == st]
        if not sel:
            continue
        lines.append(f"## {st}（{len(sel)}）")
        for r in sorted(sel, key=lambda x: -int(x.get("stars") or 0)):
            lines.append(f"- **{r['name']}**（{r.get('stars','?')}★，{r.get('relevance','?')}）"
                         f"｜{r.get('direction','')}｜[{r['_file']}](library/{r['_file']})")
        lines.append("")
    open(os.path.join(root_dir, "index.md"), "w", encoding="utf-8").write("\n".join(lines))
    print(f"[library] 索引已重建：{len(rows)} 张卡 → index.md / index.jsonl")


def cmd_index(a):
    rebuild(a.root)


def cmd_list(a):
    rows = collect(a.root)
    for r in rows:
        if a.status and r.get("status") != a.status:
            continue
        if a.direction and a.direction not in r.get("direction", ""):
            continue
        print(f"{r.get('status','?'):4s}  {r.get('relevance','?'):1s}  "
              f"{r.get('stars','?'):>6s}  {r['name']}")


def main():
    ap = argparse.ArgumentParser(description="项目卡片库")
    sub = ap.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new")
    n.add_argument("--root", required=True)
    n.add_argument("--name", required=True, help="owner/repo")
    n.add_argument("--type", default="library", choices=list(TYPES))
    n.add_argument("--direction", default="")
    n.add_argument("--relevance", default="高")
    n.add_argument("--stars", default="0")
    n.add_argument("--created", default="")
    n.add_argument("--pushed", default="")
    n.add_argument("--license", default="无")
    n.add_argument("--url", default="")
    n.add_argument("--summary", default="")
    n.add_argument("--why", default="")
    n.add_argument("--evidence", default="")
    n.add_argument("--facts", nargs="*", default=[])
    n.add_argument("--cost", default="")
    n.add_argument("--verdict", default="")
    n.add_argument("--status", default="候选")
    n.add_argument("--source", default="")
    n.add_argument("--first_seen", default="")
    n.add_argument("--date", default=datetime.date.today().isoformat())
    n.set_defaults(func=cmd_new)

    s = sub.add_parser("set-status")
    s.add_argument("--root", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--status", required=True)
    s.add_argument("--note", default="")
    s.add_argument("--date", default=datetime.date.today().isoformat())
    s.set_defaults(func=cmd_set_status)

    i = sub.add_parser("index")
    i.add_argument("--root", required=True)
    i.set_defaults(func=cmd_index)

    l = sub.add_parser("list")
    l.add_argument("--root", required=True)
    l.add_argument("--status", default=None)
    l.add_argument("--direction", default=None)
    l.set_defaults(func=cmd_list)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
