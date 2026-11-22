# PRD rev37 独立只读评审（轮次 r11 / 注册前终审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**，字节数 268834，sha256 `43ab5c42682e604a3f534daf86f33a3ecc4d9430d6d3b6a5449cfccc7f9c7ad5`。

## 上一轮（r10）结论为 `pass`，本轮只有一处结构性补充

注册时 `codist.sources check --prd` 报 7 条 `E_SRC_REQ_UNMAPPED`：`codist.sources` 的 REQ↔锚点是**一节一 REQ**（`check_prd` 只用章节级 `target`），而需求文档原来 9 个 prd 章节承载 18 个 REQ 目标，于是 `REQ-159/161/163/165/167/168/169` 无人认领。

改法（**只补粒度、不改语义**）：

1. `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md` 文末追加 7 个补充小节（`#12`…`#18`），每个一行、逐字复述对应 REQ 的已定内容，`#01`…`#11` 正文与编号未动。
2. `coverage.json` 的 `#12`…`#18` 判 `prd` 并分别指向 `REQ-159/161/163/165/167/168/169`；`claims.json` 同步 7 条条款判定。
3. PRD 里这 7 条 REQ 的 `source_refs` **各追加一个**新锚点（原有 refs 保留）。

## 要求

1. 确认这次改法**没有改变任何需求语义**：7 个补充小节与对应 REQ 正文逐句对照；7 条 REQ 的 statement 一字未动（只动 `source_refs`）。
2. 确认 r10 的 `pass` 仍然成立：A 需求覆盖、B 老 REQ/AC 保护（除 6 REQ + 7 AC 外逐字节不变）、C 契约自洽、D 反过度工程。
3. 若确认无 P0/P1，给 `pass`。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"...","message":"...","fix":"..."}
  ]
}
```
