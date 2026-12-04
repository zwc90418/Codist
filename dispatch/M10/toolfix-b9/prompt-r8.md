# b9-r8：判定时点取 max(调用方声明, 锁内时点)，入账一律锁内时点

r7 的主判据（62 例）已过，但它与 `tests/test_registration_r4.py` 的 4 例冲突。**不是那 4 例过时，是 r7 把方向走反了。**
本轮只改时钟这一处，把两套断言同时满足。

## 冲突是什么

| 来源 | 要求 |
|---|---|
| `tests/test_audit_impact_grant_gate.py` / `test_audit_impact_channel.py`（HEAD 既有） | 不给 `--now` → 退 2 报 `E_MS_ARCH_HOLD` + `未注入时钟`；`--now` 非带偏移 ISO → 退 2 + `不是带时区的 ISO-8601`；给了合法 `--now` → 退 0 |
| `tests/test_registration_r4.py`（b9 新增，G7 等 4 例） | `--now BEFORE` 而锁内是 `AFTER` 时，**判门与入账都用 `AFTER`**：收据门按 AFTER 要求收据、代签授权按 AFTER 判过期/撤销、事件 `at` 也是 AFTER |
| r7 新增那一条 | 事件 `at` 逐字等于注入的 `--now` |

三者不能同时成立。**正确形态是：入账与判门都不允许被 `--now` 往回拨，但"没有声明时钟就拒"这条契约要原样保住。**

## 修法（只有这一处）

`src/codist/milestones.py` 的 confirm，取锁后：

```python
now_arg = args.now or None          # 空 → None，原样交给门
gate_now = now_arg
if now_arg is not None:
    try:
        claimed = datetime.fromisoformat(now_arg)
    except ValueError:
        pass                        # 非 ISO：原样交给门去拒
    else:
        if claimed.utcoffset() is not None:
            gate_now = max(claimed, tx.moment).isoformat()   # 只许往后，不许回拨
```
然后把 `gate_now` 传给影响面门（`now=gate_now`）。

- 事件 `at`：**用 `tx.moment`**（锁内时点）。把 r7 加进 `registration_transaction.begin` 的 `moment` 参数**删掉**（`begin` 恢复成不收 moment；r7 前它就是那样的）。
- 收据门/生效点判定继续用 `tx.moment`（r6 已经是这样，别动）。
- 删掉 r7 在 CLI 里那套「解析成功就传 moment」的逻辑，也**不要**恢复 r6 那种无条件 `now=tx.moment.isoformat()`——那会让「没声明时钟」不再被拒。

## 这样为什么三套都过

| 场景 | 结果 |
|---|---|
| 不给 `--now` | `gate_now=None` → 门自己报 `未注入时钟`（`E_MS_ARCH_HOLD`）✔ |
| `--now` = `"不是时间"` 或 naive | 原样交给门 → 门报 `不是带时区的 ISO-8601` ✔ |
| `--now BEFORE`，锁内 `AFTER` | 门收到 `AFTER`（只许往后），收据门/授权都按 AFTER 判 → G7 三例拒、`at` 仍是 AFTER ✔ |
| `--now` 合法且与锁内同刻 | 门收到该值，行为不变 ✔ |

## 新增/改写的测试（替换 r7 写的那一条）

在 `tests/test_milestones_confirm.py` 里删掉 r7 的「`at` 逐字等于注入时钟」，换成两条：

1. **回拨无效**：给 `--now` 一个早于锁内时点的合法值，且该早时点上授权仍有效、锁内时点已过期 → 必须退 2（`E_MS_ARCH_HOLD`），账本零写入。这证明 `--now` 不能把判定窗口往回拨。
2. **入账不晚于锁内时点**：正常确认后，`milestones.confirmed.at` 等于锁内时点（用可注入时钟或断言它与注入的 `--now` 同刻），**不等于**被拒场景里的那个早值。

## 判据（全绿才算完）

```powershell
python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm tests.test_milestones
python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_document_registration_cutover
python -X utf8 -m unittest tests.test_arch_v4_gates tests.test_arch_confirmation tests.test_arch_selection
python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .   # 0
python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .  # pass
git diff --check   # 0
```

变异证据两条：
- 把 `gate_now` 改回恒等于 `now_arg`（取消 max）→ G7 的「`--now` 早于切点」用例必须变红；
- 把 `now_arg` 为空时改成传 `tx.moment` → `test_missing_clock_still_fails_closed_with_a_grant` 必须变红。

## 交回

报告写 `dispatch/M10/toolfix-b9/report-r8.md`（不要写 `-o` 那个路径）。结尾 `STATUS: done | blocked`。
注意：`tests/test_registration_r4.py` 与 `tests/test_audit_impact_*` **一个字都不许改**——它们就是判据。
