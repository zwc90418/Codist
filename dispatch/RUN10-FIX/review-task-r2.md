# 只读复审 r2：教学门计数改为从 gates.log 复算（针对 r1 的 P1/P3）

你是独立只读评审者。r1 结论在 `dispatch/RUN10-FIX/codex-r1.md`：
**P0=0 / P1=1 / P2=0 / P3=1**。本轮只核这两条是否关闭；不重新发散，不改文件、不跑套件。

## 先读

- `dispatch/RUN10-FIX/prompt-r2.md`、`prompt-r3.md`（本轮合同）
- `dispatch/RUN10-FIX/report-r2.md`、`receipt-r2.md`、`report-r3.md`、`receipt-r3.md`
- `dispatch/RUN10-FIX/codex-r1.md`（r1 原文）
- `git diff`（工作树）、`src/codist/teaching.py`、`tests/test_worker_contract.py` 的 `Teaching`
- `tests/fixtures/worker/teaching/dispatch/RUN10/**`
- `docs/WORKER.md` Teaching、`docs/DISPATCH-TEMPLATE.md` “里程碑收口”

## 必答

1. **P1 关闭了吗**：`gate_calls` / `gate_nonzero` 是否从**绑定的** `gates.log` 逐行复算，
   而不是只信任记录里的数字？给出代码行与测试。
2. **绑定同一份字节**：解析用的字节是否就是 `_bound_file` 校验过 sha256 的那一份？
   有没有二次 `open()` 造成 TOCTOU？
3. **过滤规则**：是否只认 `<run_id> | ... | exit=N`；`ANNOTATION`、`RUN9 |`、
   `RUN9_DIAGNOSTIC` 是否都不计；缺 `exit=` 的 `<run_id> |` 行是否拒绝。
3b. **真实行格式**：RUN9/真实冷启动的调用行常在 `exit=N` 后跟 ` | codes=E_...`；
   r3 是否让这种行被计入，而不是误判为畸形行？会不会因此把 `ANNOTATION` 或 `RUN9 |`
   行也混进来？给测试名。
4. **缺日志**：`evidence` 里没有 `gates.log`、或多于一条，是否拒绝？没有匹配调用行是否拒绝？
5. **计数不符**：记录 `gate_calls`/`gate_nonzero` 被改（日志不变）是否必拒？路径是否指到
   `/rerun/record/gate_calls` / `/rerun/record/gate_nonzero`？材料 `wall_hits` 仍须等于复算值吗？
6. **P3**：根内合法路径经符号链接指向 root 外的反例是否真加了；无权限时是否显式 skip
   而不是静默放过整组。
7. **没有删断言**：r1 的旧形状、路径、哈希、schema、evidence 反例是否都还在；有没有为了
   让新夹具过而放宽旧检查。
8. **范围**：`git diff --name-only HEAD` 是否仍只有允许的 5 个已跟踪文件 + `dispatch/RUN10-FIX/**`
   与新夹具；`docs/teaching/M7.json` 与 `dispatch/C10-M7/RUN10.json` 是否仍未改。
9. **边界（请明确回答）**：本轮只把“计数必须与绑定日志一致”做成机器判据；wrapper/会话级
   “日志本身由工具写”属于实验基础设施，不在本门内。这个边界是否足以关闭 r1 的 P1？
   如果仍不够，请给出**最小、可在本门内实现**的替代，不要只要求“加 wrapper”。

## 结论

`P0/P1/P2/P3` 计数 + `pass`/`fail`；每条给 file:line、为什么、最小修法。
P0/P1/P2 修完再复审；P3 记录即可。
