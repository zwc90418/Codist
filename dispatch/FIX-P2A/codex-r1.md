P0=0 P1=1 P2=1 P3=1

[P1] src/codist/review.py:1032 `review check` 未接入 `@2` 校验：它忽略 `run` 生成的 `*.report.md`，因此报告缺少 mode/stage/coverage/pins 仍可返回 0；c2 在 tests/test_worker_contract.py:160 写入的是 `review-record@1`，未覆盖此缺口。修法：读取实际 `@2` 报告并调用统一校验器；五类合法报告均经 CLI 验证，逐项删除必填字段后断言 exit 2。

[P2] src/codist/review.py:1497 `waive --type code` 已被解析器放行，但 `WAIVE_KINDS` 没有 code，其他参数合法时会抛出未捕获的 `KeyError`。修法：在能力边界明确拒绝尚无豁免语义的 code，返回登记错误码及 exit 2，补回归测试；同步修改 skill:299 的示例，其授权字符串也缺少合同要求的冒号。

[P3] docs/M6-REVIEW-REQUIREMENTS.md:125 三轴表仍将 code 与 custom 一起列为“预留”，与已实现的五类闭集矛盾。修法：将 code 列为合法类型，custom 单独注明运行时拒绝。

证据核对：日志列出的输出 SHA256 全部匹配；scan 的 historical 含指定六图，findings/gaps/stale_drawings 均为空；全量记录为 2952 tests，仅指定已知失败，无 errors；当前 report.md 不存在。未运行测试、未修改文件、未执行 Git；缺少施工前逐文件快照，无法独立证明禁改目录及旧断言完全未变。