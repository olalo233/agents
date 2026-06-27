#!/usr/bin/env python3
"""按角色给 wshobson/agents 的 agent 重调 model + effort。仅改 frontmatter。"""
import glob, os, re, sys

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRY = "--apply" not in sys.argv

EFFORT = {"opus": "high", "sonnet": "medium", "haiku": "low"}

def classify(role, cur_model):
    # role = 文件名基础角色（无插件前缀），避免插件名关键字泄漏
    n = role.lower()
    # 1) 作者已判定为 haiku 的轻量活，保留
    if cur_model == "haiku":
        return "haiku", "author-haiku"
    # 2) docs / tutorial 文档类 -> sonnet（即便名字里有 architect）
    if any(k in n for k in ("docs", "tutorial", "documenter", "documentation")):
        return "sonnet", "docs"
    # 3) 高价值推理 -> opus
    if "security" in n:
        return "opus", "security"
    if "review" in n:
        return "opus", "review"
    if "architect" in n:
        return "opus", "architecture"
    if any(k in n for k in ("orchestrat", "team-lead")):
        return "opus", "orchestration"
    # 4) 其余实现类 -> sonnet
    return "sonnet", "impl"

def split_fm(text):
    if not text.startswith("---"):
        return None
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return None
    return m.group(1), m.group(2)

rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "plugins/*/agents/*.md"))):
    plugin = f.split("/plugins/")[1].split("/")[0]
    text = open(f, encoding="utf-8").read()
    parts = split_fm(text)
    if not parts:
        rows.append((plugin, f, "?", "NO-FRONTMATTER", "", "skip"))
        continue
    fm, body = parts
    name_m = re.search(r"^name:\s*(.+)$", fm, re.M)
    model_m = re.search(r"^model:\s*(.+)$", fm, re.M)
    name = name_m.group(1).strip() if name_m else os.path.basename(f)[:-3]
    cur = model_m.group(1).strip() if model_m else "inherit"
    role = os.path.basename(f)[:-3]
    new_model, reason = classify(role, cur)
    new_effort = EFFORT[new_model]

    # 改写 frontmatter：model 行替换；effort 行替换或在 model 后插入
    lines = fm.split("\n")
    out, has_model, has_effort = [], False, False
    for ln in lines:
        if re.match(r"^model:\s*", ln):
            out.append(f"model: {new_model}")
            has_model = True
            if not any(re.match(r"^effort:\s*", x) for x in lines):
                out.append(f"effort: {new_effort}")
                has_effort = True
        elif re.match(r"^effort:\s*", ln):
            out.append(f"effort: {new_effort}")
            has_effort = True
        else:
            out.append(ln)
    if not has_model:
        out.append(f"model: {new_model}")
        if not has_effort:
            out.append(f"effort: {new_effort}")
    new_fm = "\n".join(out)
    new_text = f"---\n{new_fm}\n---\n{body}"

    rows.append((plugin, f, cur, new_model, new_effort, reason))
    if not DRY and new_text != text:
        open(f, "w", encoding="utf-8").write(new_text)

# 报告
from collections import Counter
dist_new = Counter(r[3] for r in rows)
trans = Counter((r[2], r[3]) for r in rows)
print(f"模式: {'DRY-RUN(未写)' if DRY else 'APPLIED(已写)'}  共 {len(rows)} 个 agent")
print("\n新 model 分布:")
for k, v in dist_new.most_common():
    print(f"  {k:10} {v}")
print("\n迁移 (旧 -> 新):")
for (a, b), v in sorted(trans.items(), key=lambda x: -x[1]):
    if a != b:
        print(f"  {a:8} -> {b:8} {v}")
print("\n保持不变:")
for (a, b), v in sorted(trans.items(), key=lambda x: -x[1]):
    if a == b:
        print(f"  {a:8} == {b:8} {v}")

# 写映射表供 review
mp = "/private/tmp/claude-501/-Users-tmars-space-note-anything-other/e57b9a6e-f88c-420b-8f93-2cb4b4a5968f/scratchpad/retune_mapping.tsv"
with open(mp, "w", encoding="utf-8") as w:
    w.write("plugin\tname\told_model\tnew_model\tnew_effort\treason\tfile\n")
    for plugin, f, cur, nm, ne, reason in rows:
        name = os.path.basename(f)[:-3]
        w.write(f"{plugin}\t{name}\t{cur}\t{nm}\t{ne}\t{reason}\t{f}\n")
print(f"\n映射表: {mp}")
