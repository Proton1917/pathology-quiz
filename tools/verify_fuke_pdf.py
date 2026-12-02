#!/usr/bin/env python3
"""按 PDF 坐标切出妇科纲要每张证型表的单元格，与 fuke_source.py 逐字比对。

与 build_fuke_data.py 的片段回查互补：这里能发现漏行、漏字、串行。
比对时先去掉标点比内容，标点差异单独列出。

用法：conda run -n base python tools/verify_fuke_pdf.py
"""

import html
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fuke_source import CHAPTERS  # noqa: E402

PDF = Path(__file__).resolve().parent.parent / "中医妇科学重点复习纲要.pdf"
PUNCT = re.compile(r"[\s，。、；：·（）()《》“”\"'.,;:]")


def words():
    out = subprocess.run(["pdftotext", "-bbox-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout
    result = []
    for page_no, page in enumerate(re.split(r"<page ", out)[1:], 1):
        for line in re.findall(r"<line[^>]*>(.*?)</line>", page, re.S):
            ws = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', line)
            if ws:
                result.append([(page_no, float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in ws])
    return result


def group_rows(lines):
    """把 bbox 的 line 按 (页, y) 合并成视觉行。"""
    rows = {}
    for ln in lines:
        for w in ln:
            key = (w[0], round(w[2]))
            rows.setdefault(key, []).append(w)
    return [sorted(v, key=lambda w: w[1]) for _, v in sorted(rows.items())]


def find_tables(vrows):
    tables = []
    for idx, row in enumerate(vrows):
        texts = [w[5] for w in row]
        if not texts or texts[0] not in ("证型", "病证", "虚实"):
            continue
        if not any(t.startswith("代表方") or t == "滑胎" for t in texts):
            continue
        cols = [(w[1], w[5]) for w in row]
        body = []
        prev_y = row[0][2]
        page = row[0][0]
        for r in vrows[idx + 1:]:
            y = r[0][2]
            if r[0][0] != page or y - prev_y > 22:
                break
            body.append(r)
            prev_y = y
        tables.append((cols, body))
    return tables


def split_cells(cols, body):
    starts = [x for x, _ in cols]
    records = []
    for r in body:
        cells = [""] * len(cols)
        for w in r:
            ci = max(i for i, s in enumerate(starts) if w[1] >= s - 2)
            cells[ci] += w[5]
        new_row = bool(cells[0]) if cols[0][1] != "虚实" else bool(cells[0] or cells[1])
        if new_row or not records:
            records.append(cells)
        else:
            records[-1] = [a + b for a, b in zip(records[-1], cells)]
    return [dict(zip([c for _, c in cols], rec)) for rec in records]


def norm(s):
    return PUNCT.sub("", s or "")


def main():
    tables = [split_cells(c, b) for c, b in find_tables(group_rows(words()))]
    print(f"PDF 中找到证型表 {len(tables)} 张")
    by_names = []
    for t in tables:
        names = [re.sub(r"^过[多少]·", "", r.get("证型") or r.get("病证")) for r in t]
        by_names.append((names, t))

    problems, punct = [], []
    used = set()
    for _, diseases in CHAPTERS:
        for d in diseases:
            if d["id"] == "yt":
                print("阴挺：原文为正文段落，需人工核对")
                continue
            mine = [r[0] for r in d["rows"]]
            # 带下表分过多/过少；癥瘕表跨页拆成两张
            candidates = []
            for ti, (names, t) in enumerate(by_names):
                if d["id"] in ("dxgd", "dxgs"):
                    pre = "过多·" if d["id"] == "dxgd" else "过少·"
                    rows = [r for r in t if (r.get("病证") or "").startswith(pre)]
                    if rows:
                        candidates = rows
                        used.add(ti)
                elif d["id"] == "zj" and set(names) <= set(mine):
                    candidates += t
                    used.add(ti)
                elif d["id"] == "ht" and names == mine and "滑胎" in t[0]:
                    candidates = t
                    used.add(ti)
                elif names == mine and ti not in used and not candidates:
                    candidates = t
                    used.add(ti)
            got = [re.sub(r"^过[多少]·", "", r.get("证型") or r.get("病证")) for r in candidates]
            if got != mine:
                problems.append(f"{d['name']}：证型行不一致 PDF={got} 整理={mine}")
                continue
            for (zx, yd, zf, fang, note), src in zip(d["rows"], candidates):
                pdf_yd = src.get("辨证要点") or src.get("疼痛特点") or src.get("胎漏、胎动不安的辨证线索") or ""
                if "出血特点与兼症" in src:
                    pdf_yd = src["出血特点与兼症"] + src["舌脉"]
                pdf_zf = src.get("治法", "")
                if d["id"] == "ht":
                    pdf_fang = src["滑胎"]
                elif d["id"] == "tl":
                    pdf_fang = src["胎漏、胎动不安"]
                else:
                    pdf_fang = src.get("代表方") or src.get("代表方与加减") or ""
                mine_fang_options = [fang + (note or ""), note or ""]
                checks = [
                    ("辨证要点", pdf_yd, [yd or ""]),
                    ("治法", pdf_zf, [zf or ""]),
                    ("代表方/加减", pdf_fang, mine_fang_options),
                ]
                for label, pdf_text, mine_opts in checks:
                    if d["id"] == "ht" and label == "辨证要点":
                        continue  # 滑胎不出由症辨证题
                    if not any(norm(pdf_text) == norm(m) for m in mine_opts):
                        problems.append(f"{d['name']}·{zx} {label}\n    PDF ：{pdf_text}\n    整理：{mine_opts[0]}")
                    elif label != "代表方/加减" and pdf_text.strip() != (mine_opts[0] or "").strip():
                        punct.append(f"{d['name']}·{zx} {label}：PDF「{pdf_text}」 整理「{mine_opts[0]}」")
    unused = [by_names[i][0] for i in range(len(by_names)) if i not in used]
    if unused:
        problems.append(f"PDF 中有未对应的证型表：{unused}")

    print(f"\n内容不一致 {len(problems)} 处")
    for p in problems:
        print(" ✗", p)
    print(f"\n仅标点/空格不同 {len(punct)} 处")
    for p in punct:
        print(" ·", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
