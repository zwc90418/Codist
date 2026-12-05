角色：独立只读评审者（第二轮）。对象是 `prd/PRD-0001.md` **rev49**（账本 `prd.registered` seq 1294）、`arch/ARCH-0001.md` **rev50**（seq 1296）、`docs/MILESTONES.draft.md` 的 plan **rev33**（seq 1297）。不运行测试、不改文件、不写代码。

你上一轮报告在 `dispatch/DRW-0048/astra-prd48-r1.md`：`VERDICT: fail`，`P0=0 P1=11 P2=8`，对象是 rev48。本轮已按那 11 条 P1 改稿并升版（只动 15 组：REQ-183/184/185/186/187/188/189/190/191/192/193/194/197/198/201 与对应 AC-209…227；其余 182 REQ / 208 AC 声称逐字节未改）。工作说明在 `dispatch/M10/PRD49/report.md`。

必须逐条回答（是/否 + 行号/字段依据，不要复述报告）：

1. **11 条 P1 是否逐条关闭？** 按上一轮原顺序 1–11 给结论；对每条给出 rev49 里对应的 REQ/AC 字段与关键句。若某条只是"换了个说法"而仍不可执行，直接判未关闭。
2. **REQ-201 / AC-227**：`grant.recorded` 的可选 `scope` 是否写进了 `src/codist/ledger_shapes.py` 的真实形状（七必填 + `object` 键集不变、未知键仍拒）？`grant.revoked.grant_id` 关联、四类 kind 权威清单、到期判据、缺 capability_ref / 非 supervisor 拒绝是否都可判？是否仍有"图禁改形状但要求写 scope"的矛盾？
3. **REQ-186 / AC-212**：`drawing.closed` 可选 `basis` 是否只增不改旧必填？`closure.py` 消费者、`dispatch/M9/historical-close/manifest.json` 的 21 图一次授权/21 条事件核数是否落到可执行判据？窄例外是否仍守住 REQ-73/AC-92？
4. **REQ-190 / AC-216**：8 码口径与 9 码口径是否真的分版本、且能同时读？`flow_model.py` 第 331 行硬判 8、第 376 行每码档 4 案例、`supervisor_judge.py` 任务子集这三处是否有对应交付？W-05 正负例是否已分开（负例验 `E_FIELD_OUT_OF_RANGE`，正例另立）？
5. **REQ-192 / AC-218**：预检是否落在真实派工调用点 `src/codist/worker.py`（选组/探通道之前），子进程仓外 TEMP、不扣次数、`arch.line_limit` 生效行限是否有可判步骤？
6. **REQ-187 / AC-213**：取代切点是否可执行（新规则适用范围、旧快照保留、`review_placeholder` 优先真实 `review.json`、`prd_schema` 里取代关系怎么表达）？是否还存在"至少两条同时有效"的注册规则？
7. **REQ-183 / AC-209**：fastlane 是否保住 Q2 的结构硬门（schema/哈希/覆盖/账本 + 批量注册 + 激活 + 旧里程碑只记复验债）？退役协议是否已避免 `prd → out_of_scope` 降级（`sources.py:128`），`status: retired` 的登记与消费是否点名？督导不写 PRD/ARCH 正文是否写明？
8. **REQ-184 / AC-210**：历史基线固定 400 口径与新分配额度是否已分离（`arch_ratchet.py:241` 不再被新配置追溯判红）？`AC-210.c7` 的下界与存量 grandfather 是否自洽？与 REQ-27 的关系是否说清？
9. **REQ-185 / AC-211**：授权评审与授权豁免是否分成两步？不可豁免清单是否完整？`evidence.waived` 是否同步 `ledger_core.EVENT_TYPES`/角色表/`SHAPES`/消费者？
10. **REQ-188 / AC-214**：gate 来源的 `@2` 形状与 v1 兼容是否二选一并写清、有没有再造 `fid`？不可裁决码清单、待办 owner/到期、`review_wrong` 校准是否齐？
11. **REQ-198 / AC-224**：「M10 首图注册前」时点与四提交事实（`1e07b21f`/`98178e15`/`cb5f55f8`/`9564fd39`）是否可复核？
12. **新增风险**：rev48→rev49 的改动是否引入新的自相矛盾、把已注册历史改坏、或让 `sources`/`claims`/`impact` 口径失真？`prd check` 现在有 8 条新增 `E_AC_UNREACHABLE`（`tests/test_m10_*` 尚未实现）——这是否可接受的计划内 warning，还是伪声明？
13. **现在离"首图注册"还差什么？** 只列真正阻断项（`E_DECISION_MISSING` 的全版独立评审记录、`DRW-0048` rev2 写集、干跑收据时效等），并说明每项由谁完成。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <实际核对范围，含是否逐条核过 201 REQ / 227 AC、是否复核 182/208 未改>`

只读、不执行测试、不修改文件。
