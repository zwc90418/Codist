**fail — P0: 0，P1: 1，P2: 0，P3: 1。** 旧版 RUN10 材料现在必拒；但新版门禁证明的是“文件字节与声明一致”，不是“冷启动确实运行过”。两者不能作为同一个收口结论。

**阻断项**
- **P1｜6b：门禁计数仍是自报。** `src/codist/teaching.py:188` 只检查 `gate_nonzero <= gate_calls` 和 `wall_hits == gate_nonzero`；`src/codist/teaching.py:221` 只校验证据路径和哈希，不要求或解析 `gates.log`。现有通过夹具声明 10 次调用、3 次非零，却只绑定 `gate-exits.txt` 和报告（`tests/fixtures/worker/teaching/dispatch/RUN10/run.json:15`、`tests/fixtures/worker/teaching/dispatch/RUN10/run.json:32`）。按代码，即使日志不变，把 10 改为 11 并更新记录哈希，也没有判据会拒绝。**因此旧形状过不了，自洽的假记录加假日志仍能过。** 最小修法：要求绑定本次 `run_id` 的工具调用流水，按唯一调用 ID 和退出码复算两项计数，排除 `ANNOTATION`；调用来源须由 worker 不能自行改写的 wrapper／会话收据确认，缺失则拒绝。只解析自报日志仍不能证明真跑，见 `docs/DISPATCH-TEMPLATE.md:112`。
- **P3｜根外链接拒绝分支缺直接反例。** `src/codist/teaching.py:119` 有解析后根边界检查；`tests/test_worker_contract.py:3835` 覆盖了 `..`、不存在和目录，但没有“根内合法路径经链接指向根外文件”。最小补测：对该引用断言 `/rerun/record/path` 和 `E_FIELD_OUT_OF_RANGE`。

**逐项核对**
1. **旧形状：必拒（M7 起）。** `src/codist/teaching.py:310` 必取 `record`；`tests/test_worker_contract.py:3825` 删除它后，核对 `/rerun/record`、`E_FIELD_MISSING`，以及夹具收口退出码 `2`。
2. **记录绑定：是。** `src/codist/teaching.py:108` 限定引用键；`src/codist/teaching.py:117` 拒绝绝对路径、盘符、反斜杠、`..`，严格解析后要求根内普通文件；`src/codist/teaching.py:122` 对原始字节算 SHA-256；`src/codist/teaching.py:143` 拒绝坏 UTF-8、坏 JSON 和非对象。文件缺失、哈希不符也拒绝。只读复算的三个夹具哈希均与 `dispatch/RUN10-FIX/receipt.md:27` 起列出的值一致。
3. **记录自洽：是。** `src/codist/teaching.py:151` 起校验 schema、必填字段、顶层及嵌套未知键、`run_id` 一致；`src/codist/teaching.py:160` 要求 `at` 带时区，**传入 `now` 时**不得晚于它；`src/codist/teaching.py:188` 检查计数上下界、首轮码名及求和，`src/codist/teaching.py:209` 将结果限定为 `registered` 或 `blocked`。
4. **产物与评审：是，校验的是记录字段。** `src/codist/teaching.py:230` 要求 `registered` 有 `drawing`，校验 ID、正修订号、64 位小写哈希及七项非负整数；`src/codist/teaching.py:241` 要求 `review`、`rounds >= 1`、`p0 = p1 = 0`。这不是对实际图纸字节或注册事件的核验。
5. **evidence：是。** `src/codist/teaching.py:211` 要求至少两条，按解析后的路径去重，每条复用根内文件和字节哈希校验。`tests/test_worker_contract.py:3864` 覆盖数量、缺文件、错哈希和路径别名；`tests/test_worker_contract.py:3893` 还验证了文件内容改动后被拒。
6. **`wall_hits` 定义：是。** `src/codist/teaching.py:193` 强制等于记录的 `gate_nonzero`；`docs/WORKER.md:140`、`docs/DISPATCH-TEMPLATE.md:29` 均写明是非零门禁调用数。**6b 的来源核验不成立**，见 P1。
7. **旧规则：保留。** `src/codist/teaching.py:257` 对 M7 前直接放行；`src/codist/teaching.py:313` 保留 M7 必须 `baseline=true`、后续必须 `false` 且带 `previous_run` 和 `previous_hits` 的规则。对应测试见 `tests/test_worker_contract.py:3827`、`tests/test_worker_contract.py:3903`。
8. **没有为正式 M7 放宽。** `git diff --exit-code HEAD -- docs/teaching/M7.json dispatch/C10-M7/RUN10.json` 退出 `0`。`dispatch/RUN10-FIX/run/03-real-m7-teaching-gap.out:1` 确实记录了 `teaching:M7 / E_FIELD_MISSING /rerun/record`；`dispatch/RUN10-FIX/report.md:6` 如实区分了实测教学缺口与未执行的完整收口。
9. **测试不是“报错就行”。** `tests/test_worker_contract.py:3821` 比较完整的 `{(路径, 错误码)}` 集合；有合法 `registered`、`blocked` 正例及逐字段反例。`git diff` 显示 `test_c3` 的旧形状断言被新版精确断言替换，上轮对比行为断言仍在。留存输出为 8 项、178 项通过（`dispatch/RUN10-FIX/run/01-teaching.out:11`、`dispatch/RUN10-FIX/run/02-worker-contract.out:260`）；本次未重跑。
10. **范围：完整工作树不是只有六类。** HEAD 为 `565fa81`；`git diff --name-only HEAD` 的五个已跟踪改动均在许可范围，但 `git status --short` 另有 `?? dispatch/C10-A1/`、`?? dispatch/RUN10/` 等越界路径。没有开工前的未跟踪文件清单，不能归责给本轮，也不能签认全工作树范围干净。

本次只读，未改文件、未跑测试套件、未执行写仓库的 `codist` 命令。**P1 修完后复审；P3 记录即可。**