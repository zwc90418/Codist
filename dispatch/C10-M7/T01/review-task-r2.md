# C10-M7 · DRW-0020/T01 r2 独立复审

## 0. 背景

T01 已由 codex worker 实施并通过定向测试；r1 曾因 doctor 兼容阻塞，r2 已修。请只读审查 T01 的实现是否兑现 `DRW-0020` 的 T01 / REQ-140 / REQ-147 / AC-165 / AC-172，以及 r2 的兼容修复是否靠放宽判据过关。

## 1. 要读

- `drawings/DRW-0020.md` §3 T01、§4、§5.2 第 1/5 行、§6
- `prd/PRD-0001.md` REQ-140 / REQ-147、AC-165 / AC-172
- `src/codist/worker_config.py`
- `tests/test_worker_contract.py` 的 `Types` / `PromptDocs` 类
- `src/codist/doctor.py` 的 `skill_drift` 接线
- `src/codist/ledger_shapes.py` 的 `dispatch.requested` 可选键
- `worker/requirements.md`、`worker/arch.md`、`worker/management.md`、`worker/code.md`
- `tests/worker_config/type_map/probe.py`、`tests/fixtures/worker/config/`
- `dispatch/C10-M7/T01/receipt.md`、`run/06-r2-*.out`、`run/07-r2-*.out`

## 2. 重点问题

1. 四类闭集与写权映射是否唯一、不可扩；未知类型/类型与制品不匹配是否真拒。
2. `load_type_md` 是否“有则全文内联 + 字节 sha256；无则 None”且不读时钟；改一行不追溯是否真的按旧 payload 字节验证。
3. `dispatch.requested` 新字段是否只加可选键，旧两事件形状是否仍严格解析；`worker_md` 形状是否 `{sha256}` / `null`。
4. `skill_drift` 是否只在“映射表 / `worker/` / PRD skill 描述三者可比”时判漂移；r2 的“缺目录/缺 skill 返回空”是否把真实漂移放走了？三种漂移反例是否仍被抓住。
5. doctor 接线是否走 `check_skills` 的真实检查面，而不是私有函数；旧 `tests.test_skills_inventory` / `tests.test_m6_review` 是否确实 129 条绿。
6. 测试是否只测 mock/私有函数；`Types.test_c4` 是否真调用 `doctor --skills`/`check_skills`；红探针是否仍在“未实现基线”为红而不是被改绿。
7. 是否有未授权文件、改注册图纸/账本/Git、或把硬约束交给类型 md。

## 3. 边界

- 只读；不跑测试套件；不改文件。
- `arch check` 目前因新模块未进 ARCH 与行数棘轮而红，这是督导下一轮 ARCH rev24 的容量/模块登记，不在本次 T01 评审范围；不要因此判 T01 不合格。
- 结论落 `dispatch/C10-M7/T01/codex-review-r2.md`；先 P0/P1/P2，最后 `REVIEW: pass|block`。
