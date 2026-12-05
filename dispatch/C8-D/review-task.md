# 评审任务：ARCH-0001 rev21（层图与归层修正 + 钉 PRD rev34）

你是独立评审。只读；可跑单个测试模块；不跑全量。看 `git diff arch/ARCH-0001.md`、`arch/ARCH-0001.rev21.md`、`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json`。

## 本版做了什么（按操作员 2026-11-19 裁定：「真债真修，32+4 改错，46 条规模债豁免……增长仍拒」）

1. `service.depends_on` 补 `io`（§3 早已写明允许 `service → domain / io`，机器块从 rev3 起漏记，导致 32 条正常依赖被判越层）。
2. 6 个模块由 `domain`/`io` 归 `service`：`checklist`、`drawing_relations`、`drawing_task`、`review_model`、`sources_model`、`drawing_arch_pin`。
3. 新增 4 个 `existing` 模块（都 `io`）：`clock`、`drawing_inputs`、`drawing_readers`、`plan_inputs`。
4. 钉 PRD rev34；`arch/layers-allowlist.json` 清空；`clock-allowlist.json` 已空；`ratchet.json` 46 条无 `due`（增长仍拒、新文件超线仍拒）。

## 请攻击

1. **归层是否诚实**：逐个核对这 6 个模块的实际职责（读外部状态再判定 vs 纯函数），有没有「把 domain 违规改个标签了事」；特别是 `drawing_arch_pin`（原 io）与 `review_model`（原 domain），它们是否真的该在 service。反过来说，有没有哪个模块其实该留在 domain、却因为省事被改归 service。
2. **`service.depends_on` 补 `io` 是否过宽**：§3 的允许表是否确实这么写；补了之后有没有哪类「本来该被拦」的依赖现在放行了（例如 service 直接读文件而不经 io 模块）——机器层判不出来，但你可以指出来。
3. **新模块归层**：`clock`（全仓唯一读钟点，字节封印）、`drawing_inputs`/`drawing_readers`（装载/读取）、`plan_inputs`（读盘入口）是否都在 io；它们内部有没有 finding 判定（io 层不做业务判定）；`plan_model` 是否仍是 domain 且无读盘。
4. **例外清零是否留了后门**：`layers-allowlist.json` 变空后，任何越层导入都会直接报 `E_ARCH_LAYER_IMPORT`——确认源码里现在确实没有越层导入（`arch check` 为 0 error 只是必要条件）；`clock-allowlist.json` 为空时 8 条旧债是否真的都还了（源码里不应再有 `date.today()`/`datetime.now(`/`time.time()` 出现在 `clock.py` 之外）。
5. **变更说明是否与事实一致**：rev21 那段里的数字（32/17/49 条、103 个 existing、4 个新模块、46 条无 due）与实测是否一致；有没有把「没做的事」写成「已做」。
6. **文档自洽**：§2.1 表被改的 4 行、§3 新增的 rev21 注记，与机器块是否一致；`§2.1` 编号表停在 67 行这件事是否被如实标注（而不是假装完整）。

## 输出

`## P0|P1|P2|P3-N` + 证据（文件:行 / 复现）+ 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
