# DRW-0016/T12 只读评审 r5（复核 r4 的 1 P1 + 1 P2）

**只读**，不要运行测试套件，不要改文件。工作区 `F:\codist`。
历史：`codex-r1.md` … `codex-r4.md`。本轮只改 r4 的两条。

## r4 P1（scope 坏项被静默过滤）

`review_checks._check_claimed_binding` 不再手写 `{field: [str(item) ...]}`：

```python
scope_view, scope_problems = _scope_view(artifact.get("scope"))
if scope_problems:
    findings.extend(scope_problems)
    return
if scope_view is None or not any(scope_view.values()):
    findings.append(_gate_finding("E_FIELD_MISSING", "/artifact/scope", ...))
    return
_check_coverage(scope_view, _coverage_view(report.get("coverage")), findings)
```

`_scope_view` 是报告输入绑定已有的复核器：非字符串/空项 → `E_TYPE_MISMATCH`
（不再静默丢弃），缺 scope → 拒，四项全空 → 拒。
测试：`ReviewGates.test_c10` 新增 `scope={"anchors":[123]}` 负例，断言注册失败且
finding 路径是 `/scope/anchors`。

## r4 P2（正式证据/收据仍是旧数字）

已由 `py dispatch/DRW-0016/T12/run_gates.py` 重跑 16 条命令，追加新 `run/gates.log`
（旧的 r1–r4 日志保留为 `run/gates-r1-r4.log`）：

- `run/90-unittest-all.out`：**2847** tests, OK（exit 0）；
- `run/02-review-gates.out`：12 tests，含 c10–c12；
- `run/01-gates-probe.out`：期望 exit 1；
- 其余 10 条命令 exit 0；
- 收据里的数字已改为 2847 / 103 条未决拆分（rev29=41、rev31=44 说明保留）。

## 请核

- `_scope_view` 的返回形状与调用方式是否正确；坏项是否真的不进入 coverage 核对；
- artifact 七字段、identity、盘上字节、材料、必需 pin、scope 的失败路径是否都返回
  拒绝（而不是只在测试里）；
- `run/gates.log` 最新 16 行与 `run/*.out` 的 sha256 是否一致；收据数字是否与新输出一致；
- 除上述外，r1–r4 已关闭项是否被本轮改动破坏。

## 输出

```
P0: ...
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
