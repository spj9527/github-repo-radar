#!/usr/bin/env python3
"""repo_radar.py — GitHub 项目雷达的机械部分（纯标准库，无第三方依赖）

为什么要有它：雷达里最容易出错、也最不该靠模型记忆的两件事是
  1) 星数/建库日/最后提交日 必须实时是真的（不许估、不许编）
  2) 去重必须可靠（seen.json 只能由脚本追加，模型不亲手改）
把这两件事从"提示词"里拿出来放进脚本，技能才能换个人、换个兴趣方向照样跑。

用法（四个子命令，都可管道串起来）：

  # 1. 发现：按 GitHub 搜索语法找新库（created:> 卡时间窗）
  python repo_radar.py discover --query "comfyui created:>2026-11-18" --min-stars 20 --limit 8

  # 2. 核数：把候选 repo 的真实元数据打出来（TSV，便于模型直接读）
  python repo_radar.py meta owner/repo1 owner/repo2 ...
  cat candidates.txt | python repo_radar.py meta --stdin

  # 3. 去重：过滤掉已经推过的
  cat candidates.txt | python repo_radar.py filter --state ./seen.json

  # 4. 记账：把本期推送的写回 state（同时更新 last_run）
  cat pushed.txt | python repo_radar.py commit --state ./seen.json --date 2026-12-08

环境变量：
  GITHUB_TOKEN  可选。设了走 5000 次/小时，不设只有 60 次/小时（匿名）。
                另一个智能体如果频繁跑，务必让它带上 token。
  REPO_RADAR_API  可选。GitHub Enterprise 或镜像站地址，默认 https://api.github.com

退出码：0 正常；2 参数/网络错误（错误信息打到 stderr，不静默返回空）。
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("REPO_RADAR_API", "https://api.github.com").rstrip("/")


def _read_env_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() in ("GITHUB_TOKEN", "GH_TOKEN"):
                    return v.strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def load_token():
    """取 GitHub token：环境变量 → HERMES_HOME/.env → ~/.hermes/.env。
    顺序很重要：.env 里的值算"用户已配"，但环境变量优先级更高（临时覆盖用）。"""
    for k in ("GITHUB_TOKEN", "GH_TOKEN"):
        v = os.environ.get(k, "").strip()
        if v:
            return v, f"环境变量 {k}"
    cands = []
    hh = os.environ.get("HERMES_HOME", "")
    if hh:
        cands.append(os.path.join(hh, ".env"))
    cands.append(os.path.expanduser("~/.hermes/.env"))
    for p in cands:
        v = _read_env_file(p)
        if v:
            return v, f"配置文件 {p}"
    return "", "未配置"


TOKEN, TOKEN_FROM = load_token()


def _get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "repo-radar-skill",
        **({"Authorization": "Bearer " + TOKEN} if TOKEN else {}),
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:200]
            if e.code in (403, 429) and attempt < 2:
                # 限流：退避重试一次，仍不行就明确报错，不要假装搜到 0 条
                wait = int(e.headers.get("X-RateLimit-Reset", "0")) - int(time.time())
                time.sleep(min(max(wait, 5), 30))
                continue
            if e.code == 404:
                return {"__error": "404 not found"}
            raise SystemExit(f"[repo_radar] HTTP {e.code} {url}\n{body}")
        except urllib.error.URLError as e:
            if attempt < 2:
                time.sleep(3)
                continue
            raise SystemExit(f"[repo_radar] 网络错误 {url}: {e.reason}")
    return {}


def cmd_discover(a):
    q = urllib.parse.quote(a.query)
    url = (f"{API}/search/repositories?q={q}&sort=stars&order=desc"
           f"&per_page={min(a.limit * 3, 50)}")
    d = _get(url)
    if "items" not in d:
        raise SystemExit(f"[repo_radar] 搜索失败: {str(d)[:200]}")
    rows = [i for i in d["items"] if i["stargazers_count"] >= a.min_stars][: a.limit]
    for i in rows:
        print("{}\t{}\t{}\t{}\t{}".format(
            i["full_name"], i["stargazers_count"],
            i["created_at"][:10], i["pushed_at"][:10],
            (i.get("description") or "").replace("\t", " ")[:100]))
    if not rows:
        print(f"[repo_radar] 这个查询没有结果: {a.query}", file=sys.stderr)
    print(f"[repo_radar] 查询结果 {d.get('total_count', '?')} 条，输出 {len(rows)} 条",
          file=sys.stderr)


def cmd_meta(a):
    repos = list(a.repos)
    if a.stdin or not repos:
        repos += [l.strip() for l in sys.stdin if l.strip() and not l.startswith("#")]
    if not repos:
        raise SystemExit("[repo_radar] 没有候选仓库（参数或 stdin 都空）")
    for r in repos:
        r = r.replace("https://github.com/", "").strip("/")
        d = _get(f"{API}/repos/{r}")
        if d.get("__error"):
            print(f"{r}\tERR\t{d['__error']}")
            continue
        lic = (d.get("license") or {}).get("spdx_id") or "无"
        print("{}\t{}\t{}\t{}\t{}\t{}".format(
            d["full_name"], d["stargazers_count"],
            d["created_at"][:10], d["pushed_at"][:10], lic,
            (d.get("description") or "").replace("\t", " ")[:100]))


def _load_state(p):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {"_note": "已推送过的仓库，去重用；格式 owner/repo", "last_run": None, "repos": []}


def _name(line):
    """从一行输入里取出 owner/repo（兼容 TSV 行、URL、纯名字）。"""
    line = line.strip().replace("https://github.com/", "").strip("/")
    return line.split("\t")[0].strip()


def cmd_filter(a):
    st = _load_state(a.state)
    seen = {x.lower() for x in st.get("repos", [])}
    fresh = []
    for l in sys.stdin:
        if not l.strip() or l.startswith("#"):
            continue
        if _name(l).lower() in seen:
            continue
        fresh.append(l.rstrip("\n"))
    for r in fresh:
        print(r)
    print(f"[repo_radar] 候选 {len(fresh)} 条待推（state 里已有 {len(seen)} 条）", file=sys.stderr)


def cmd_commit(a):
    st = _load_state(a.state)
    seen = {x.lower() for x in st.get("repos", [])}
    added = 0
    for l in sys.stdin:
        if not l.strip() or l.startswith("#"):
            continue
        r = _name(l)
        if not r or r.lower() in seen:
            continue
        st["repos"].append(r)
        seen.add(r.lower())
        added += 1
    st["last_run"] = a.date
    os.makedirs(os.path.dirname(os.path.abspath(a.state)), exist_ok=True)
    with open(a.state, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    print(f"[repo_radar] 新增 {added} 条，state 共 {len(st['repos'])} 条，last_run={a.date}",
          file=sys.stderr)


def cmd_limits(a):
    d = _get(f"{API}/rate_limit")
    core = (d.get("resources") or {}).get("core") or {}
    search = (d.get("resources") or {}).get("search") or {}
    if TOKEN:
        print(f"Token：已配置（{TOKEN_FROM}）→ 额度上限 5000 次/小时")
    else:
        print("Token：未配置 → 默认 60 次/小时（未采集到 token 信息）")
        print("   提醒：一期要 6 方向 × 2 条查询，还要逐个核数，60 次不够用；")
        print("        配一个只读 token 就变 5000 次/小时，配法见 references/USAGE.md「Token 与额度」")
    print(f"当前剩余：{core.get('remaining')}/{core.get('limit')}（核心）　"
          f"搜索 {search.get('remaining')}/{search.get('limit')} 次/分钟")


def main():
    p = argparse.ArgumentParser(description="GitHub 项目雷达的核数/去重工具")
    sub = p.add_subparsers(dest="cmd", required=True)

    d0 = sub.add_parser("limits", help="看 token 是否配置、还剩多少额度")
    d0.set_defaults(func=cmd_limits)

    d1 = sub.add_parser("discover", help="按搜索语法发现新库")
    d1.add_argument("--query", required=True, help='GitHub 搜索语法，如 comfyui created:>2026-11-18')
    d1.add_argument("--min-stars", type=int, default=0)
    d1.add_argument("--limit", type=int, default=8)
    d1.set_defaults(func=cmd_discover)

    d2 = sub.add_parser("meta", help="查真实星数/建库日/最后提交/许可证")
    d2.add_argument("repos", nargs="*")
    d2.add_argument("--stdin", action="store_true")
    d2.set_defaults(func=cmd_meta)

    d3 = sub.add_parser("filter", help="过滤掉 state 里已推过的（stdin 进 stdout 出）")
    d3.add_argument("--state", default="./seen.json")
    d3.set_defaults(func=cmd_filter)

    d4 = sub.add_parser("commit", help="把本期推送写回 state（stdin 读）")
    d4.add_argument("--state", default="./seen.json")
    d4.add_argument("--date", required=True, help="本期日期 YYYY-MM-DD")
    d4.set_defaults(func=cmd_commit)

    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
