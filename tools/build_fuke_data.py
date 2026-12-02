#!/usr/bin/env python3
"""校验 fuke_source.py 并写入 fuke.html 内嵌题库。

校验：把证型、辨证要点、治法、代表方、附注按标点切成片段，逐段在 PDF 原文
（去空白后）中查找，找不到的片段会列出供人工核对。

用法：
  conda run -n base python tools/build_fuke_data.py            # 统计 + 校验
  conda run -n base python tools/build_fuke_data.py --update   # 校验通过后写回 fuke.html
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fuke_source import CHAPTERS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "中医妇科学重点复习纲要.pdf"
HTML = ROOT / "fuke.html"
BEGIN = '<script type="application/json" id="quiz-data">'
END = "</script>"

# 允许的已知差异：原文跨行被其他列打断，或整理时做了合并的写法
KNOWN = {
    "虚热用两地汤合二至丸", "实热用保阴煎",  # 原文分两句“虚热用…。实热用…。”
}


def pdf_texts():
    texts = []
    for args in (["-layout"], ["-raw"], []):
        out = subprocess.run(["pdftotext", *args, str(PDF), "-"], capture_output=True, text=True, check=True).stdout
        texts.append(re.sub(r"\s+", "", out))
    return texts


def fragments(s):
    return [f for f in re.split(r"[，。、；（）]", s) if len(f) >= 2]


def row_check():
    """行级校验：layout 文本中须有一行依次含 证型、要点前 4 字、治法前 4 字、方名前 3 字。"""
    layout = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout
    lines = [re.sub(r"\s+", "", ln) for ln in layout.splitlines()]
    problems = []
    for _, diseases in CHAPTERS:
        for d in diseases:
            for zx, yd, zf, fang, _note in d["rows"]:
                keys = [zx] + [s[:n] for s, n in ((yd, 4), (zf, 4), (fang, 3)) if s]
                if d["id"] == "elbj" and zx == "血热":
                    keys[-1] = "虚热用"
                ok = False
                for ln in lines:
                    pos = 0
                    for k in keys:
                        i = ln.find(k, pos)
                        if i < 0:
                            break
                        pos = i + len(k)
                    else:
                        ok = True
                        break
                if not ok:
                    problems.append(f"{d['name']}·{zx}：同一行未找到 {keys}")
    return problems


def validate():
    texts = pdf_texts()
    missing = row_check()
    ids = set()
    for chapter, diseases in CHAPTERS:
        for d in diseases:
            if d["id"] in ids:
                missing.append(f"重复 id {d['id']}")
            ids.add(d["id"])
            names = [r[0] for r in d["rows"]]
            if len(set(names)) != len(names):
                missing.append(f"{d['name']} 证型重名")
            for row in d["rows"]:
                for field in row:
                    if not field:
                        continue
                    for frag in fragments(field):
                        if frag in KNOWN or any(frag in t for t in texts):
                            continue
                        missing.append(f"{d['name']}·{row[0]}：{frag}")
    return missing


def build():
    chapters = []
    for title, diseases in CHAPTERS:
        out = []
        for d in diseases:
            out.append({
                "id": d["id"],
                "name": d["name"],
                "lead": d["lead"],
                "rows": [
                    {"zx": zx, "yd": yd, "zf": zf, "fang": fang, "note": note}
                    for zx, yd, zf, fang, note in d["rows"]
                ],
            })
        chapters.append({"title": title, "diseases": out})
    return {"chapters": chapters}


def main():
    data = build()
    t1 = t2 = 0
    for ch in data["chapters"]:
        for d in ch["diseases"]:
            a = sum(1 for r in d["rows"] if r["yd"])
            t1 += a
            t2 += len(d["rows"])
            print(f"{ch['title']} / {d['name']}: {len(d['rows'])} 证")
    print(f"由症辨证 {t1} 题，由证选方 {t2} 题，共 {t1 + t2} 题")
    missing = validate()
    for m in missing:
        print("[未在原文找到]", m)
    if "--update" in sys.argv:
        if missing:
            sys.exit("校验未通过，未写回")
        html = HTML.read_text(encoding="utf-8")
        start = html.index(BEGIN) + len(BEGIN)
        end = html.index(END, start)
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        HTML.write_text(html[:start] + payload + html[end:], encoding="utf-8")
        print(f"已更新 {HTML.name}")


if __name__ == "__main__":
    main()
