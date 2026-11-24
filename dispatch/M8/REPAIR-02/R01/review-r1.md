**结论：pass。P0：0，P1：0，P2：1。** ARCH 投影与账本一致；PRD rev37 的豁免没有放宽默认签名要求。唯一问题是豁免文档对历史版本的表述过宽。此次评审只读，未运行测试或门禁，未修改文件。

**逐项核查结果**

① **ARCH 投影：通过。** `git diff -- arch/REGISTRY.json` 只有一个尾部插入块：`+69/-0`，记录数从 26 变为 29，原有 26 条无文本改动。题述的 `ledger/events.jsonl` 不存在；`ledger/HEAD.json:1` 指定的实际账本是 `ledger/current.jsonl`。以下每行均比对了完整的 `arch_hash`、`prd.hash`、`prd.rev`、`confirmation` 对象、`seq`、`snapshot.path` 和 `snapshot.sha256`，不是只比哈希前缀。

| 新增投影 | 对应 `arch.registered` 事件 | 结果 |
|---|---|---|
| rev29 · `arch/REGISTRY.json:594` | `ledger/current.jsonl:326` | 7/7 相等 |
| rev30 · `arch/REGISTRY.json:617` | `ledger/current.jsonl:394` | 7/7 相等 |
| rev31 · `arch/REGISTRY.json:640` | `ledger/current.jsonl:409` | 7/7 相等 |

② **签名断言：通过。** `git diff -- tests/test_artifact_review.py` 为 `+10/-0`。`tests/test_artifact_review.py:238` 和 `tests/test_artifact_review.py:264` 分别为账本和当前 PRD 单列了 rev37 的 `elif`，没有改动 `(35, 36)`。两处分支都用 `.is_file()` 检查指定豁免文件，并分别要求 `confirmed_by == "agent"`、`confirmation.by == "agent"`；两个 `else` 仍严格要求 `"operator"`。

③ **授权事实：通过。** `ledger/current.jsonl:325` 记载 `revision=37`、`confirmed_by=agent`、`confirmed_at=2026-11-23T02:33:17+08:00`，与 `prd/PRD-0001.md:101`、`prd/PRD-0001.md:5609` 及 `dispatch/M8/waivers/operator-signature-rev37.md:5` 一致。账本和 PRD 的 `authorization` 与 `dispatch/M8/REPAIR-01/F05/order.json:6`、`dispatch/M8/REPAIR-02/R01/order.json:6` 的 `capability_ref` 逐字相同：`operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`。文档区分了授权者和实际签署者，没有把代签写成 operator 本人首签。

④ **范围与证据：通过。** `git diff --name-only` 仅列出 `arch/REGISTRY.json`、`tests/test_artifact_review.py`；暂存区无差异，`docs/PROGRESS.md` 和所有禁写路径均无跟踪文件改动。rev37 豁免是允许新增的文件。任务目录另有被 Git 忽略的空文件 `report.md.log`，名称符合 `dispatch/M8/tools/run_worker.py:122` 的默认运行日志规则，不是跟踪文件改动。`dispatch/M8/REPAIR-02/R01/evidence.log:2` 起的 **4/4** 条命令均记为 `EXIT=0`，其中定向测试记录为 14 项 `OK`；从 `dispatch/M8/REPAIR-02/R01/evidence.log:40` 起的 **12/12** 道门禁均记为 `exit=0`。ARCH 有预算未校准警告，但退出码为 0。

**问题清单**
- **P2（文案，不阻塞）：** `dispatch/M8/waivers/operator-signature-rev37.md:17` 写“其它版本仍必须是 operator”，与账本测试保留的 rev29、rev32、rev35、rev36 历史例外不符。建议改为：“本次仅新增 rev37 例外；既有历史豁免不变，rev38 起仍须 operator 首签。”