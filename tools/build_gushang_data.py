#!/usr/bin/env python3
"""从《中医骨伤科学-作业与考试.json》生成 gushang.html 内嵌题库。

只取题目、选项和参考答案；作答记录、提交时间、课程链接等字段不进入网页。

用法：
  conda run -n base python tools/build_gushang_data.py            # 仅统计与校验
  conda run -n base python tools/build_gushang_data.py --update   # 写回 gushang.html
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "中医骨伤科学-作业与考试.json"
HTML = ROOT / "gushang.html"
BEGIN = '<script type="application/json" id="quiz-data">'
END = "</script>"


def parse_choice(q, where):
    parts = [p.strip() for p in q["promptAndOptions"].split("\n")]
    idx = [i for i, p in enumerate(parts) if re.fullmatch(r"[A-E]", p)]
    if not idx:
        raise ValueError(f"{where} 未找到选项")
    prompt = " ".join(parts[: idx[0]]).strip()
    options = []
    for k, i in enumerate(idx):
        end = idx[k + 1] if k + 1 < len(idx) else len(parts)
        options.append({"label": parts[i], "text": " ".join(parts[i + 1 : end]).strip()})
    labels = [o["label"] for o in options]
    answer = (q.get("referenceAnswer") or "").strip()
    if labels != list("ABCDE"[: len(labels)]) or len(labels) < 4:
        raise ValueError(f"{where} 选项异常 {labels}")
    if not re.fullmatch(r"[A-E]", answer) or answer not in labels:
        raise ValueError(f"{where} 答案异常 {answer!r}")
    if not prompt or any(not o["text"] for o in options):
        raise ValueError(f"{where} 题干或选项为空")
    return {"prompt": prompt, "options": options, "answer": answer}


# 按“1.” “2.”拆小题：只在句末标点/空白之后拆（不拆“1.5分”或“治疗方案：1.”这类内部编号），
# 另外原文“…如何固定6.患者”缺标点，按“n.患/n.答/n.参考答案/n.简述”补拆
SPLIT_NUM = re.compile(
    r"(?:(?<=[。？?！!）)；;\s])(?=\d{1,2}\.\s*[^\d\s]))"
    r"|(?:(?<![\d.])(?=\d{1,2}\.(?:患|答|参考答案|简述)))"
)


def split_items(text):
    return [s.strip() for s in SPLIT_NUM.split(text) if s.strip()]


def parse_open(q, title):
    body = q["promptAndOptions"]
    body = re.sub(r"^题目名称：.*\n?", "", body)
    body = re.sub(r"^题目内容：", "", body).strip()
    head_re = re.escape(title) + r"(（[^）]*）)?"
    body = re.sub(rf"^{head_re}", "", body).strip()
    answer = (q.get("referenceAnswer") or q.get("explanation") or "").strip()
    note = re.match(rf"^{head_re}", answer)
    answer = re.sub(rf"^{head_re}", "", answer).strip()
    return {
        "kind": "open",
        "note": note.group(1)[1:-1] if note and note.group(1) else "",
        "parts": split_items(body),
        "answerParts": split_items(answer),
    }


def build():
    src = json.loads(SRC.read_text(encoding="utf-8"))
    chapters = []
    by_name = {}
    for paper in src["papers"]:
        name = paper["chapter"]
        if name not in by_name:
            by_name[name] = {"title": name, "sections": []}
            chapters.append(by_name[name])
        ch = by_name[name]
        ci = chapters.index(ch) + 1
        is_open = paper["category"] == "考试"
        sec_title = paper["title"] if is_open else paper["section"]
        sec_id = f"c{ci}s{len(ch['sections']) + 1}"
        sec = {"id": sec_id, "title": sec_title, "questions": []}
        for qi, q in enumerate(paper["questions"], 1):
            where = f"{name} / {sec_title} 第{qi}题"
            item = parse_open(q, sec_title) if q["type"] == "主观题" else parse_choice(q, where)
            item["id"] = f"{sec_id}q{qi}"
            sec["questions"].append(item)
        ch["sections"].append(sec)
    for ch in chapters:
        if all(q.get("kind") == "open" for s in ch["sections"] for q in s["questions"]):
            ch["title"] += "（主观题）"
    return {"course": src["course"], "chapters": chapters}


def main():
    data = build()
    choice = opened = 0
    for ch in data["chapters"]:
        for s in ch["sections"]:
            n_open = sum(q.get("kind") == "open" for q in s["questions"])
            opened += n_open
            choice += len(s["questions"]) - n_open
            print(f"{len(s['questions']):>3}  {ch['title']} / {s['title']}")
    print(f"选择题 {choice} 道，主观题 {opened} 道")
    if "--update" in sys.argv:
        html = HTML.read_text(encoding="utf-8")
        start = html.index(BEGIN) + len(BEGIN)
        end = html.index(END, start)
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        HTML.write_text(html[:start] + payload + html[end:], encoding="utf-8")
        print(f"已更新 {HTML.name}")


if __name__ == "__main__":
    main()
