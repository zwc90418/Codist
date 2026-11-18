# C3A2：把 C3A 留下的两处断言收准（只改两个测试文件）

你上一轮（C3A）做完三件事，其中任务二、三没问题，任务一留了两条红。督导复核后判定：
**红的原因不是仓库回归，是断言写过头了。**

## 事实（已由督导独立确认）

`py -m codist.drawing check --stage list drawings/DRW-0001.md` = **exit 0**，但输出里有两行：

```
W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0: 任务 T05 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系…
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/0: 任务 T07 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系…
```

这两条 `W_*` 是 **DRW-0001 rev30 自带的既有告警**（`depends_on` 声明顺序、无产物消费），
不是你这轮引入的：`src/codist/drawing_artifact.py` 没被改过，图纸也没动。它们是 warning、不阻断。

你把收集正则从 `E_*` 扩到了 `E_*`+`W_*` 并断言空集合，于是把这两条既有告警当成红灯。
方向是对的（更严），但要**分层**：`E_*` 必须为空；`W_*` 要精确等于已知的那两条。

## 要改的（只这两个文件）

### 1. `tests/test_cli_exit.py`（约 L91–L105，`command == COMMANDS[0]` 那段）

```python
codes = {line.split()[0].rstrip(":")
         for line in (result.stdout + result.stderr).splitlines()
         if line.startswith("E_")}
warnings = {line.split()[0].rstrip(":")
            for line in (result.stdout + result.stderr).splitlines()
            if line.startswith("W_")}
self.assertEqual(codes, set(), result.stdout + result.stderr)
# DRW-0001 rev30 的 T05/T07 只声明 depends_on(T01)、没有 consumes 边，check 会给两条
# W_ORDER_DECLARED_ONLY（warning、不阻断）。这不是放行：断言的是「恰好就是这两条」，
# 多一条 W_* 就失败。清账入口见 docs/TODO.md 的 DRW-0001 待办。
self.assertEqual(warnings, {"W_ORDER_DECLARED_ONLY"}, result.stdout + result.stderr)
```

保留你已经加严的 `assertEqual(result.returncode, 0)` 与 `assertNotIn("Traceback", ...)`。

### 2. `tests/test_decision_record.py`（约 L256–L262）

`codes_of(findings) == []` 同样会把那两条 `W_*` 算进去。改成：

```python
errors = [item for item in findings if str(item.get("code", "")).startswith("E_")]
self.assertEqual(errors, [], findings)
warnings = {item.get("code") for item in findings if str(item.get("code", "")).startswith("W_")}
self.assertEqual(warnings, {"W_ORDER_DECLARED_ONLY"}, findings)
```

**不许**把断言整个删掉、不许恢复旧的「只看 E_DECISION*」过滤、不许 skip。

## 复跑（三个都要 OK）

```
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set PYTHONIOENCODING=utf-8
python -m unittest tests.test_cli_exit -v        > dispatch\C3A\run\11-cli-exit.out 2>&1
python -m unittest tests.test_decision_record -v > dispatch\C3A\run\12-decision-record.out 2>&1
python -m unittest tests.test_m5b_checks -v      > dispatch\C3A\run\13-m5b.out 2>&1
```

## 收尾

把这三条的输出摘要（`Ran N` + OK/FAILED）追加进 `dispatch/C3A/report.md` 的一节
「C3A2 修正（断言分层）」，并把 `STATUS:` 从 `partial` 改成 `done`（若三条都 OK）。
不要动 `src/`、不要动图纸/账本/PRD/ARCH/评审记录、不要写 Git、不要跑全量套件。

## 补充（督导在你起跑后加的）

- 你环境里 `py` 启动器不可用，请一律用 `python`（3.12.x）。
- **不要动 `docs/TODO.md`**（上一轮你改了它，把我列的待办标成已完成，而测试当时是红的；改由督导写）。
- 自评审不用你做：嵌套 codex 起不来（你上一轮的 `run/93-codex-review.out` 已经证明），
  评审由督导另起 `codex exec -m gpt-6.2-astra` 跑。
