# 施工：DRW-0059 / T01「宿主确定性生成受审清单」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0059 rev1 已注册**（`drawing_hash 6294d0b6…`），本任务已激活（`task.activated` seq 1627）。

## 要做的事（一句话）

新建 `src/codist/supervisor_bundle.py`（service，硬顶 400）：在 worker 自评审请求通过身份/轮次/重放准入之后、调用评审之前，由宿主从**本轮基线与真实变更**确定性生成受审清单（`task.diff` + `code-bundle.json`）并原子发布回读；同一请求重放逐字节相同，材料变更后旧清单/旧报告判 stale，缺清单硬拒。只在 `supervisor_wake.py` 的启动执行边界**薄挂接**（净增 ≤0）。

## 先读（只读）

1. `drawings/DRW-0059.md` 的 **T01** 块：`D-01…D-03`、3 个 step（C-01…C-03）与 `must_not`、`done_when`。
2. 散文 `dispatch/DRW-0059/DRW-0059.rev1.md` §T01。
3. `prd/PRD-0001.md` 的 `REQ-203` 与 `AC-229` 原文（逐字）。
4. 现状：`src/codist/code_bundle.py`（168 行，**不改**）、`src/codist/supervisor_wake.py`（400 行，净增 ≤0）、`src/codist/worker.py`（不改）、`tests/test_code_bundle.py`。

## 关键约束（违反就退工）

1. **清单只来自真实变更**：`changed` 只能来自本轮基线与真实改动；**严禁**用图纸 `writes`/`declared` 冒充；未声明改动必须保留在 `changed` 与 `code_facts["undeclared"]`。
2. **纯确定性**：时间用请求绑定的带时区时间戳（不取墙钟），文件集与 diff 排序稳定；同请求重放两次逐字节相同。
3. **原子发布 + 回读**：临时文件 + `fsync` + 原子替换，随后调用既有 `code_bundle.verify_bundle` 回读；发布边界拒绝链接/越界。
4. **stale 与缺清单**：材料或 diff 变更后 `E_REVIEW_RECORD_STALE`；缺清单 `E_FIELD_MISSING` 且不得退回裸文件（`E_FIELD_OUT_OF_RANGE`）。
5. **不改并行写集**：`code_bundle.py`、`src/codist/review*.py`（DRW-0056）、`src/codist/closure*.py` / `drawing*.py`（DRW-0058）、`worker.py` 一字不改。
6. **行数**：`supervisor_wake.py` 400→≤400（净增 0，超了停手报数）；`supervisor_bundle.py` ≤400。不新增事件类型、不写账本、不写 `arch/**`/`prd/**`/`drawings/**`/`reviews/**`/`dispatch/**`。

## 要新建的测试

`tests/test_supervisor_bundle.py`，类 `BundleProducer`，三个方法名逐字：

- `test_bundle_is_built_from_real_changes`
- `test_same_request_replays_identical_bytes`
- `test_changed_material_invalidates_old_bundle`

离线、临时根、注入时钟与 runner 接缝；真实调用 `code_bundle.build_bundle`/`verify_bundle`，不 mock 判定本身。

## 写集

`src/codist/supervisor_bundle.py`（新）、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle.py`（新）、`dispatch/DRW-0059/T01/**`。

## 必须自证（命令 + 退出码 + 输出贴进 report）

```
py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_bundle_is_built_from_real_changes     # C-01 -> 0
py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_same_request_replays_identical_bytes    # C-02 -> 0
py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_changed_material_invalidates_old_bundle # C-03 -> 0
py -X utf8 -m unittest tests.test_code_bundle                                                                  # 回归 -> 0
py -X utf8 -m unittest tests.test_supervisor_wake                                                              # 回归 -> 0
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .                                                     # -> 0
(Get-Content src/codist/supervisor_wake.py).Count; (Get-Content src/codist/supervisor_bundle.py).Count
git diff --check
```

## 停止线

- 写集外文件 → 停手。
- `supervisor_wake.py` 压不回 400 → 停手报数。
- 需要改 `code_bundle.py` 或 `worker.py` 才能绿 → 停手（属主不在本图）。

## 评审与回执

- 自评审（只读、不跑测试套件）：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0059/T01/review-task-r1.md --out dispatch/DRW-0059/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `dispatch/DRW-0059/T01/blocked.md`（首行 `STATUS: blocked`）。
- 回执 `dispatch/DRW-0059/T01/report.md`：首行 `STATUS: done`；①结论 ②`changed` 只来自真实变更的证据 ③C-01…C-03 与回归退出码 ④两文件实测行数 ⑤剩余风险。
- 不要写账本、不要改图纸、不要 git commit。
