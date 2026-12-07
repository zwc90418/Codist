# DRW-0065 rev1 dry run

drawing_id: DRW-0065
revision: 1
drawing_hash: a71e9c4d67f1d48d842a988d0ca0e4791cb5d335b682a4ced2b8d7af845088dd
at: 2026-12-07T07:14:04.915775+00:00
review: not_applicable

## task_boundaries

- {"depends_on": [], "must_not": ["不修改 check_strict、_strict_targets 或 tests/test_claims_strict.py；strict 行为不变。", "不修改 DRW-0064/T01 在制源码、测试、helper、活动图或验收事实；图级 forbidden 已包含其声明写集全路径，实际写集还须与督导冻结快照逐项核对。", "不修改 ledger/**、prd/**、arch/**、drawings/**、reviews/**、docs/claude/**、.git/**、.codist/**；除官方协议精确路径 dispatch/DRW-0065/T01/review-request-*.json、report.md、blocked.md、run/*.out、run/gates.log、run/workers/<run_id>/gate-results.json、command-output/**、terminal.json 外，不写 dispatch/** 或 run/**。review-result、task_guidance、receipt、code-bundle/task.diff、adjudication/repair 记录与 run 目录 denylist/status/inbox/通道日志只读。", "不改 portability 行为，不改 PRD/ARCH/账本/图纸机器块，不注册或激活本图。", "不写 Git，不删既有断言，不以改判据或加豁免换绿。"], "task_id": "T01", "title": "普通 claims target 归一化与非法形态拒绝"}

## criteria_map

- {"ac_refs": ["AC-238"], "expected": [{"assert": "普通 prd 单元素列表与字符串等价，真实 REQ 被认领。", "id": "X-01", "kind": "machine", "run": "C-04"}, {"assert": "普通 to_prd 单元素列表合法但不计入 claimed。", "id": "X-02", "kind": "machine", "run": "C-05"}, {"assert": "非法 target 形态统一 E_CLAIM_SHAPE，CLI stderr 首行含码与 fix，且不抛 TypeError。 真实 CLI 的缺失/不可解析分支同时满足 W-02。", "id": "X-03", "kind": "machine", "run": "C-06"}, {"assert": "strict 行为与既有测试文件字节不变。", "id": "X-04", "kind": "machine", "run": "C-07"}, {"assert": "claims 注册门、CLI、回填与锚点只读消费者全部通过。", "id": "X-05", "kind": "machine", "run": "C-08"}, {"assert": "普通 prd/to_prd 各自的字符串与单元素列表归一化后形态合法但编号未知时仍报 E_CLAIM_TARGET_UNKNOWN，且 claims CLI 的 stderr 首行保留该拒绝码与 fix。 同方法覆盖 W-02 两种提前拒绝。", "id": "X-06", "kind": "machine", "run": "C-10"}, {"assert": "W-01 永久负例证明普通 check 对非法 target 返回 E_CLAIM_SHAPE。", "id": "X-07", "kind": "machine", "run": "C-16"}, {"assert": "W-02 永久负例证明非法 target、claims 文件缺失及不可解析时真实 CLI 退出 2，stderr 首行含对应码和分类 fix，普通与 --json stdout 保留既有响应。", "id": "X-08", "kind": "machine", "run": "C-17"}, {"assert": "EP-01 整模块按逐字 e2e 命令独立复跑通过。", "id": "X-09", "kind": "machine", "run": "C-15"}], "task_id": "T01"}

## gaps

No gaps reported by the runner.
