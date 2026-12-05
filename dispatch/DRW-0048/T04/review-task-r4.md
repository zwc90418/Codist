# DRW-0048/T04 终审 r4（gpt-6.2-astra）——只核 r3 的四条 + 夹具是否被削弱

`dispatch/DRW-0048/T04/astra-r3.md` 判 **P0=1 / P1=3 / fail**。run5 改了四条，run6 只补了 `tests/test_channel_adapter.py` 的两个夹具（图纸已升 rev6，该文件已进 T04 写集）。
本轮**不重开新议题**，只判：四条是否真修、夹具是否被削弱、有没有新的假绿。**不跑测试、不改文件、不写 Git。**

## 事实

- 图纸 **rev6**；T04 交付物 D-01..D-06；写集 = `doctor.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`tests/test_m10_preflight.py`、`tests/test_channel_adapter.py`。
- 候选：`dispatch/DRW-0048/T04/code.diff`（7 绑定，`diff_hash f488ff1a…`）+ `code-bundle.json`。
- 督导实测：`tests.test_channel_adapter` **11/11 OK**、`tests.test_m10_preflight` **26/26 OK**、`tests.test_worker_entry` **27/27 OK**、`drawing check` 退出 0。
- 实仓预检仍退出 2，唯一红项 `write-set-margin` 的 detail 现在形如：`src/codist/doctor.py: 1371 / allowance 1065 / remaining −306`、`channel_adapter.py 450/400`、`worker.py 441/400`；两个测试文件显示「不受 arch 棘轮治理：实测 N 行，未参与判定」。这批源文件红是 rev52 基线落后，由督导随后升 ARCH rev53 冻结到实测清掉。

## 必答问题

1. **[P0-ref]** 松散 ref 现在是否解析到合法 OID（40/64 位十六进制）、空值/坏值/非十六进制是否红、符号 ref 链是否检测环？用例是否覆盖「空 ref 文件红」「环引用红」「可解析 OID 绿」「detached 绿」四条？
2. **[P1-runner-env]** live probe 遇到不支持 `env` 的 runner 是否**在启动前**拒绝（不是丢 env 还报成功）？未传 `env` 的旧调用是否仍兼容？
3. **[P1-快照]** 是否在**任何 I/O 之前**把 `env` 复制成私有 dict、校验副本、只把副本交给 runner？有没有用例证明「校验后改原映射」不会把未校验值送进 spawn？
4. **[P1-治理范围]** `write-set-margin` 是否只对 `src/codist/<module>.py`（棘轮治理口径）判行限，其余路径如实报「不受治理」且不判失败？有没有用例同时放超限 src 与超限 tests，证明只红 src 那条？**这是不是把门禁放宽成"什么都能过"？**（请判：它仍能挡住 src 越线，且 detail 不掩盖。）
5. **[夹具]** `tests/test_channel_adapter.py` 的改动是否**只**给假 runner 补 `env=None` 签名？有没有删用例、`skip`、把「应成功」改成「应失败」、或放宽错误码断言？用 `git diff` 对 `tests/test_channel_adapter.py` 判定。
6. **新假绿**：这轮有没有把某条判据变成「拿不到就绿」？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 六问裁定
1. ref：
2. runner-env：
3. env 快照：
4. 治理范围：
5. 夹具：
6. 新假绿：

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```
