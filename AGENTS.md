# 用户要求记录

1. 将 `B卷_龙华单测三.md` 的实验诊断题目分门别类，合并到 `index.html` 最后章节“第三篇 检体诊断 / 第九章 实验室检查 / 一、单项选择题”，按知识点相近度分组排序并保持题型不变。  
2. 完成后需推送到 GitHub 仓库 `https://github.com/Proton1917/pathology-quiz-gui.git` 的 `main` 分支。  
3. 如有后续分类或分组调整需求，需在本章内继续按知识点微调顺序，而不新增章节。  

## 项目交接信息（pathology-quiz-gui，更新于 2025-12-13）

- 已将 `诊断学基础知识试题11.25 11(1)(1).doc` 解析并合并进 `index.html` 的“第三篇 检体诊断 / 第九章 实验室检查”题库（`LAB_EXTRA_DOC_1125`，共 339 题）。
- 可用脚本 `tools/regenerate_lab_extra_doc_1125.js` 从 doc 重新生成并自动更新 `index.html`：
  - `node tools/regenerate_lab_extra_doc_1125.js`（仅统计题目数量）
  - `node tools/regenerate_lab_extra_doc_1125.js --update`（写回更新 `index.html`）
- 中医骨伤科学刷题页 `gushang.html`（2026-11-27）：独立页面与样式，不复用 `index.html` 的旧界面；题库来自本地 `中医骨伤科学-作业与考试.json`（含个人作答记录与课程链接，**不提交**），用 `conda run -n base python tools/build_gushang_data.py --update` 写回 `<script id="quiz-data">`，只保留题干/选项/参考答案。同名 PDF 是该 JSON 的导出物，第九章只收 2 题，不作数据源。进度存于 localStorage 键 `gushang-quiz:progress:v1`，题目 id 形如 `c2s3q1`（章-节-题），改动题序会影响已存进度。
- 中医妇科学速记页 `fuke.html`（2026-12-02）：用户要求只出两类题——①【病名】+ 病程引导句 + 辨证要点 → 选「证型｜治法｜代表方」；②【病名】+ 证型 → 选「治法｜代表方」。病名始终显示，干扰项优先取同病其他证型，不足再用他病同名证型补。数据源是手工整理的 `tools/fuke_source.py`（引导句只改写纲要定义，不添加原文没有的舌脉），`build_fuke_data.py` 做片段回查 + 同行校验后写回。滑胎没有独立辨证要点，只出第②类；胎漏胎动不安、滑胎、产后身痛原表无治法，选项省略治法。选项顺序随机生成后存入 localStorage（键 `fuke-quiz:progress:v1`），刷新保持不变，“重做本组/错题再练”会重新打乱。
- GitHub 仓库已改名为 `Proton1917/pathology-quiz`（旧地址自动跳转），Pages 由 `main` 根目录发布。
- Codex 沙箱内无法写入 `.git/`（无法 `git add/commit`），提交与推送需在本机终端执行。
