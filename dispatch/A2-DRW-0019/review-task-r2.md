# 独立只读评审 r2：DRW-0019 rev5（修 r1 的 3 条 finding）

你是独立评审者，**只读**。不要跑测试套件、不要改文件、不要写账本。
仓库根：`<repo>`。

## 本轮只核对 r1 的 3 条 finding 是否真修，以及有没有新引入的问题

上一轮结论在 `dispatch/A2-DRW-0019/codex-r1.md`（P0 0 / P1 1 / P2 2）：

1. **P1** `tests/test_review_channel.py:519`：两轮都用 `_reports(root)[-1]` 取报告，
   文件名按内容哈希排序，可能两轮比较同一份报告（假绿）。
2. **P2** `drawings/DRW-0019.md`：修 finding 时把 T02 的 3 条既有 `must_not` 删了，
   违反冻结面。
3. **P2** `dispatch/DRW-0019/dry-run.md:155`：汇总写“red 4 / green 28”，实际逐行是
   9 条 red exit 1、23 条 green exit 0、1 条 green exit 2。

## 本轮改动

- `tests/test_review_channel.py::Reuse.test_c3_code_review_via_unified_entry` 改为
  记录调用前后的报告文件集合，只认**本轮新增**的那一份；断言新增恰好 1 份、文件头
  `- type: code|drawing` 与轮次一致、两份报告路径不同，再比较三份摘要。
- T02/T03 的 `must_not` **逐字恢复** rev4 的 5 条；F1/F2/F3/F5 的新增语义改放
  `done_when.fail` 与 `expected`（X-05…X-09、X-15），图纸 §8.1 写明 `must_not`
  上限 5 条、原约束不挤占。
- 干跑汇总改为“9 red exit 1 / 23 green exit 0 / 1 green exit 2（C-07 仓库状态）”，
  并写明 red 通过只表示红合同成立、不表示能力已实现。

## 必查

1. 上述 3 条是否真修；特别是报告取法是否还会自比较（看测试代码，不要跑）。
2. `must_not` 是否与 `git show HEAD:drawings/DRW-0019.md` 的 rev4 逐字相同；
   若不同，指出具体是哪条。
3. 干跑汇总是否与逐行记录一致（9/23/1），并核 `rev5` 与
   `drawing_hash` 前 8 位 `9deb2cf7`（全值
   `9deb2cf71b5fceed452bc1ea7c5e9a0d28b15dcb32cca132517376aae1bccebf`）。
4. 顺带复核 rev5 的 pin / confirmation / F1–F5 没有被这轮改动弄坏。
5. 是否仍有 P0/P1/P2/P3；没有就 pass。

## 输出格式

```
VERDICT: pass|changes-requested
P0=… P1=… P2=… P3=…

## Findings
（没有就写 none）

## r1 三条复核
1. …
2. …
3. …
```
