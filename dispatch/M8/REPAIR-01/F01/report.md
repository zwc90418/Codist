**F01 回执：修补通过定向测试和只读复审，暂不收口。** 组合回归唯一失败是 `GateLiveness.test_c5`；未修改的 HEAD 快照也缺少完全相同的 34 个错误码分类。修复分类表不在 F01 写集内，提请督导另行授权。

**红 → 绿**
- 用 `git show HEAD:src/codist/drawing_relations.py` 加载修前模块，对「有缺口 → `## P1（必须改）` → 编号 1、2」执行 `_gaps`，输出 `[]`。修后用下列探针输出 `[1, 2]`，两次探针退出码均为 `0`。
```powershell
py -X utf8 -c "import sys;sys.path.insert(0,'src');from codist import drawing_relations as r;print(r._gaps('# 干跑结论：有缺口\n\n## P1（必须改）\n\n1. a\n2. b\n'))"
```
- `py -X utf8 -m unittest tests.test_drawing_relations` → `0`，44 项通过。
- `py -X utf8 -m unittest tests.test_m5b_checks tests.test_artifact_closure tests.test_alignment_flow tests.test_gate_liveness` → `1`，135 项仅 C5 失败；在 HEAD 快照单跑 `tests.test_gate_liveness.GateLiveness.test_c5` 同样退出 `1`。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → `0`，无阻塞错误。

**改动与实测行数**
- `src/codist/drawing_relations.py:277`：397 → **341**（−56）。新稿只认当前 hash 前 8 位或全串，不区分大小写；已注册重放仍豁免新鲜度，但不豁免处置检查。
- `src/codist/dry_run.py:21`：293 → **400**（+107）。缺口、处置和矛盾结论解析统一落在此处，按 LF 分行，保留原 `_OPEN_WORDS` 和重复编号判定。`src/codist/drawing_audit.py:1` 为 **280** 行，与 HEAD 一致；未引入依赖环。
- `tests/test_drawing_relations.py:47`：431 → 550（+119）；`tests/change_support.py:118`：559 → 558（−1）；`tests/test_artifact_closure.py:513`：603 → 604（+1）。

**六条指定用例**
- `tests/test_drawing_relations.py:435`：`## P1` 下的缺口 1、2 各报无有效处置，不再被算成零。
- `tests/test_drawing_relations.py:418`：仅有 `rev1`、无 hash，报 `E_DRY_RUN_OPEN`。
- `tests/test_drawing_relations.py:447`：上一稿的 hash 前缀报 `E_DRY_RUN_OPEN`。
- `tests/test_drawing_relations.py:456`：正确 hash 加无缺口结论，零项不报错。
- `tests/test_drawing_relations.py:475`：「待定」「未处置」不是有效处置。
- `tests/test_drawing_relations.py:492`：完整 hash 加 runner 标准零缺口记录，无 `E_DRY_RUN_*`。
- 另验证了真实生产者的 U+2028 元数据不会被当成结论或处置；有缺口却无可解析清单仍报错。见 `tests/test_drawing_relations.py:500`、`tests/test_drawing_relations.py:525`。

**既有用例迁移**  
`tests/test_drawing_relations.py:47`、`tests/change_support.py:118`、`tests/test_artifact_closure.py:513` 补当前 hash，不放宽业务断言。`tests/test_drawing_relations.py:346`、`tests/test_drawing_relations.py:369`、`tests/test_drawing_relations.py:392`、`tests/test_drawing_relations.py:404` 保留原始无 hash 输入，继续验拒绝或重放边界。`tests/test_drawing_relations.py:358` 的成功依据换成当前稿大写 hash 前缀；原 L417 固化的「仅 `rev1` 即放行」在 `tests/test_drawing_relations.py:418` 反转为明确拒绝。

**真仓影响**  
在真仓数据快照执行 `py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage full`，退出 **2**：`E_DRY_RUN_OPEN` ×8，定位到 `dispatch/DRW-0024/dry-run.md:1`，编号重复且缺口 1–7 无有效处置；另有 `W_ARTIFACT_UNUSED_EXEMPT`、`W_ORDER_DECLARED_ONLY`。HEAD 同一快照退出 **0**，确认是既有记录不合规被新门禁揭出，由督导补记录。`py -X utf8 -m codist.drawing check drawings/DRW-0023.md --stage full` 退出 **0**，无 `E_*`；仅 `W_ARTIFACT_UNUSED_EXEMPT`、`W_ORDER_DECLARED_ONLY`、`W_WIRING_NEGATIVE_REUSED`。

**复审与待办**  
第 6–10 轮发现的结论解析问题均补了回归；第 11 轮评审命令退出 `0`，`dispatch/M8/REPAIR-01/F01/review-r11.json:1` 为 `pass`，P0/P1/P2 均为 0。未改真仓干跑记录、图纸、账本或棘轮，未暂存或提交。下一步请督导补齐 C5 的 34 个码分类，再重跑组合回归；不跳过也不放宽 C5。

STATUS: propose