VERDICT: pass
COUNTS: P0=0 P1=0 P2=0 P3=0
FINDINGS:
-（无）

COVERAGE: 仅裁决 PRD-0001 rev47 的三条旧 P1；另核对当前图纸草案能否按 rev47 注册。全程只读，未运行测试或门禁，未修改文件。

1. **三条 P1 全部关闭：是。** P1-1：`prd/PRD-0001.md:2246` 已写全请求路径、同目录回执和报告命名。P1-2：`prd/PRD-0001.md:5983` 已区分组/模型的配置来源与固定 rubric。P1-3：从 `reqdiscuss/codist/claims.json:11145` 起的 20 条判定均已绑定原文，逐条复算无差异。
2. **三处路径都是既有 `review run` 的默认行为：否；与它兼容：是。** `dispatch/<TASK>/review-request-<N>.json` 和同目录 `review-result-<N>.json` 是桥接协议。报告须由宿主显式传 `--report`：首轮 `reviews/<dispatch>.json`，后续轮 `reviews/<dispatch>-rN.json`。不传时，`src/codist/review.py:854` 取报告内容哈希前 12 位，`src/codist/review.py:855` 写 `reviews/RV-<type>-<hash>.json`，**不会自动追加 `-rN`**。`src/codist/worker.py:267` 是识别该轮次后缀的消费端，不是命名端。
3. **rubric 归属一致、`ignored_fields` 仍可判：是。** `src/codist/agents_config.py:33` 的组字段不含 `rubric`，未知字段在 `src/codist/agents_config.py:136` 被拒；`src/codist/review.py:30` 取 `review_schema.RUBRIC`，在 `src/codist/review.py:1015` 写入报告。`prd/PRD-0001.md:5983` 明确要求：worker 夹带字段时仍启动评审、不采用其值、回执列入 `ignored_fields`。三项均可观察，worker 字段未变成配置。
4. **20 条符合严格口径：是。** 按原文逐条复核 `anchor`、`kind`、`text`、`digest`、`full_digest`、`section_digest`，全部相符。共 17 条 `bullet`、3 条 `sentence`，无 `heading`，不缺标题专用的绑定。`#02` 的 5 条均为 `prd → REQ-182`；`#01/#03/#04` 分别为 4/3/8 条，均为 `out_of_scope`、有非空理由且无 `target`。判据见 `src/codist/claims_check.py:240`、`src/codist/claims_check.py:265`、`src/codist/claims_check.py:277`。
5. **既有 181 REQ / 207 AC 逐字未改：是。** 以 rev43 为基线，条目内容与顺序均相同；`prd/PRD-0001.md` 的机器块也与 rev47 快照一致。rev46→47 **在 REQ/AC 集合内**只改 `REQ-182.statement`、`AC-208.criterion`；若指整个快照，则还改了版本号、`confirmation.at`、`confirmation.digest` 及派生哈希。
6. **rev47 可作钉版依据：是；当前 DRW-0045 草案可原样注册为 rev47 图纸：否。** rev47 重算 `prd_hash` 为 `71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9`，与 `ledger/current.jsonl:1134` 一致。注册前须把 `dispatch/M9/DRAW-0045/DRW-0045.draft.md:50` 和 `dispatch/M9/DRAW-0045/DRW-0045.draft.md:436` 的图级、任务级 pin 从 rev46 换成 rev47 及该哈希，并同步 `dispatch/M9/DRAW-0045/DRW-0045.draft.md:317` 仍写着“rubric 由 agents.json 决定”的机器断言。这是草案待改项，不是 rev47 的遗留 P1。