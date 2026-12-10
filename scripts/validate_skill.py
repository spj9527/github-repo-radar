#!/usr/bin/env python3
"""validate_skill.py — 按 Agent Skills 开放规范（agentskills.io/specification）检查一个技能目录

纯标准库、零依赖、不联网。规范原文要点：
  - 目录名 == frontmatter 的 name；name 只能 1-64 位小写字母/数字/连字符，不能首尾连字符、不能连续连字符
  - description 必有，1-1024 字符
  - SKILL.md 建议 < 500 行 / < 5000 tokens
  - 文件引用用相对技能根的路径，且建议只深一层
  - 可选目录：scripts/ references/ assets/

用法：
  python validate_skill.py <技能目录> [更多技能目录...]
  python validate_skill.py --all <技能根目录>          # 递归检查所有 SKILL.md

退出码：0 全部通过；1 有 ERROR（WARN 不影响退出码）。
"""

import os
import re
import sys

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(([^)#][^)]*)\)")
FENCE_RE = re.compile(r"```")

# 规范白名单：官方 skills-ref 校验器只认这六个字段，多一个就报错
ALLOWED_TOP = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
FLOW_LIST_RE = re.compile(r"^\s*[A-Za-z0-9_.-]+\s*:\s*\[[^\]]*\]\s*$", re.M)


def parse_frontmatter(text):
    if not text.startswith("---"):
        return None, text
    lines = text.split("\n")
    if lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fm = "\n".join(lines[1:i])
            body = "\n".join(lines[i + 1:])
            return fm, body
    return None, text


def fm_field(fm, key):
    """极简 YAML：只取顶层的 `key: value`（够用来查 name/description/license）。"""
    for line in fm.split("\n"):
        m = re.match(r"^" + re.escape(key) + r"\s*:\s*(.*)$", line)
        if m:
            v = m.group(1).strip()
            if v.startswith(('"', "'")) and v.endswith(('"', "'")) and len(v) > 1:
                v = v[1:-1]
            return v
    return None


def check_skill(path):
    errors, warns = [], []
    path = os.path.abspath(path)
    skill_md = os.path.join(path, "SKILL.md")
    if not os.path.isfile(skill_md):
        return [f"缺少 SKILL.md: {path}"], []

    with open(skill_md, encoding="utf-8") as f:
        text = f.read()

    fm, body = parse_frontmatter(text)
    if fm is None:
        return ["SKILL.md 没有 YAML frontmatter（必须以 --- 开头）"], []

    name = fm_field(fm, "name")
    desc = fm_field(fm, "description")
    lic = fm_field(fm, "license")

    # 顶层字段白名单（官方校验器只认 6 个；多出来的会被判 ERROR）
    top_keys = [m.group(1) for m in re.finditer(r"^([A-Za-z][A-Za-z0-9_-]*)\s*:", fm, re.M)]
    extra = sorted({k for k in top_keys if k not in ALLOWED_TOP})
    if extra:
        errors.append("frontmatter 有规范外字段（官方校验器会拒）：" + ", ".join(extra)
                      + " —— 把版本/作者/平台挪进 metadata，或用块状列表")

    # 方括号 flow 列表：官方 yaml 解析器不收 `[a, b]`
    if FLOW_LIST_RE.search(fm):
        bad = FLOW_LIST_RE.search(fm).group(0).strip()
        errors.append(f"列表用了方括号写法，官方解析器会报 YAML 错：{bad}")

    # metadata 的值必须是字符串（嵌套 map 会被压成字符串）
    if "metadata:" in fm:
        md = fm.split("metadata:", 1)[1]
        for ln in md.split("\n"):
            if re.match(r"^\s{4,}[A-Za-z0-9_.-]+\s*:\s*$", ln):
                warns.append("metadata 里有嵌套 map——规范要求值都是字符串，建议拍平成一行")
                break

    # name
    dirname = os.path.basename(path.rstrip(os.sep))
    if not name:
        errors.append("frontmatter 缺 name")
    else:
        if len(name) > 64:
            errors.append(f"name 超 64 字符（{len(name)}）")
        if not NAME_RE.match(name):
            errors.append(f"name 不合规（只能小写字母/数字/连字符，不能首尾或连续连字符）：{name}")
        if name != dirname:
            warns.append(f"name({name}) 与目录名({dirname}) 不一致——规范要求一致")

    # description
    if not desc:
        errors.append("frontmatter 缺 description")
    else:
        if not (1 <= len(desc) <= 1024):
            errors.append(f"description 长度 {len(desc)}，要求 1-1024")
        low = desc.lower()
        if not any(k in low for k in ("use when", "when ", "用于", "要做", "需要")):
            warns.append("description 没写清「什么时候用」——命中率会低")

    # license（可选，但分发时建议有）
    if not lic:
        warns.append("没有 license 字段（对外分发建议写 MIT 等）")

    # 体量
    n_lines = text.count("\n") + 1
    if n_lines > 500:
        warns.append(f"SKILL.md {n_lines} 行，超过规范建议的 500 行——把细节挪到 references/")
    if len(text) > 20000:
        warns.append(f"SKILL.md {len(text)} 字符，偏大（约 >5000 tokens）")

    # 引用检查（先剥掉代码块和行内代码，避免把示例里的 [x](y) 当文件引用）
    scan = re.sub(r"```.*?```", "", body, flags=re.S)
    scan = re.sub(r"`[^`\n]*`", "", scan)
    for m in LINK_RE.finditer(scan):
        target = m.group(1).split(" ")[0]
        if target.startswith(("http://", "https://", "mailto:")) or target.startswith("#"):
            continue
        if "=" in target or "\n" in target:  # 形如 (checkpoint="x.pth") 的函数调用，不是链接
            continue
        full = os.path.normpath(os.path.join(path, target))
        if not os.path.exists(full):
            errors.append(f"引用了不存在的文件：{target}")
        elif target.count("/") > 2:
            warns.append(f"引用层级过深（建议一层）：{target}")

    # 目录约定
    for d in ("scripts", "references", "assets"):
        p = os.path.join(path, d)
        if os.path.isdir(p) and not os.listdir(p):
            warns.append(f"{d}/ 是空的")

    # 代码块必须成对（只数以 ``` 开头的行，避免把正文里提到的 ``` 也算进去）
    fences = sum(1 for ln in text.split("\n") if ln.lstrip().startswith("```"))
    if fences % 2 != 0:
        errors.append(f"代码块围栏行数为奇数（{fences}）——有未闭合的代码块")

    return errors, warns


def iter_skills(root):
    for dirpath, dirnames, filenames in os.walk(root):
        if "SKILL.md" in filenames:
            yield dirpath
            dirnames[:] = []  # 不往下钻子目录


def main():
    args = [a for a in sys.argv[1:] if a != "--all"]
    if not args:
        print(__doc__)
        return 2
    root = args[0]
    targets = list(iter_skills(root)) if "--all" in sys.argv else args

    bad = 0
    for t in targets:
        errors, warns = check_skill(t)
        rel = os.path.basename(os.path.abspath(t))
        if errors:
            bad += 1
            print(f"✗ {rel}")
            for e in errors:
                print(f"   ERROR {e}")
        else:
            print(f"✓ {rel}")
        for w in warns:
            print(f"   WARN  {w}")
    print(f"\n检查 {len(targets)} 个技能，{bad} 个有 ERROR")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
