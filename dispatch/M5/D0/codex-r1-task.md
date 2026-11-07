# 任务：盲抽取需求条目（只读）

你面前只有一份需求讨论记录 `coldstart-gaps.md`。**只能读这个文件，不得读取本目录之外的任何文件，也不得凭猜测补入项目里已有的 PRD 或代码事实。**

请按文中 11 个 `##` 小节（锚点 #01–#11）逐节判断：该节是否提出了一条**可验收的需求**（出现「必须 / 不得 / 唯一入口 / 要做」等规范语句）。

- 有规范的，抽成一条需求条目：`anchor` 用完整锚点 id（见下）、`title` 用小节标题、`text` 用你自己的话把该节的需求写成 1–2 句（忠于原文，不扩写）。
- 该节若只是背景、问题清单、明确不做、或只是重复既有范围而没有新的可验收要求，就不要编造；可以省略，也可在 `notes` 里说明。
- 不要输出 PRD 里可能存在的编号（如 REQ-xxx），你并不知道它们。

锚点 id 必须逐字使用下列字符串（共 11 个）：

```
codist/2026-11-07-coldstart-gaps#01
codist/2026-11-07-coldstart-gaps#02
codist/2026-11-07-coldstart-gaps#03
codist/2026-11-07-coldstart-gaps#04
codist/2026-11-07-coldstart-gaps#05
codist/2026-11-07-coldstart-gaps#06
codist/2026-11-07-coldstart-gaps#07
codist/2026-11-07-coldstart-gaps#08
codist/2026-11-07-coldstart-gaps#09
codist/2026-11-07-coldstart-gaps#10
codist/2026-11-07-coldstart-gaps#11
```

## 输出

只输出一个 JSON 对象，不要围栏、不要解释：

```json
{
  "extractor": "codex",
  "source": "coldstart-gaps.md",
  "requirements": [
    {"anchor": "codist/2026-11-07-coldstart-gaps#01", "title": "<小节标题>", "text": "<你抽到的需求，1-2 句>"}
  ],
  "notes": [
    {"anchor": "codist/2026-11-07-coldstart-gaps#08", "reason": "为什么这一节没有抽出需求"}
  ]
}
```
