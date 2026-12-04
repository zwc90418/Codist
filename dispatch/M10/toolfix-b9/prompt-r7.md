# b9-r7：把 `milestones confirm` 的时钟收成「一个已校验的调用方时点」

r6 把五项里的四项修好了，第五项（时钟）方向错了，现在只剩这一处。只改这一处。

## 现象（我复跑 `tests.test_audit_impact_grant_gate` 得到）

```
AssertionError: 'E_MS_ARCH_HOLD' not found in "E_FIELD_OUT_OF_RANGE: --now '2026-11-08T21:00:00' 不是带时区的 ISO-8601 时间串"
```

两条：`test_missing_clock_still_fails_closed_with_a_grant`、`test_naive_clock_is_refused_without_crashing`。

## 契约（从测试读出来的，别再自己发明）

`milestones confirm` 的时钟规则是**影响面门 fail-closed**：

| 输入 | 期望 |
|---|---|
| 不给 `--now` | 退 2，文本含 `E_MS_ARCH_HOLD` 与 `未注入时钟` |
| `--now` 不是带偏移的 ISO-8601 | 退 2，文本含 `E_MS_ARCH_HOLD` 与 `不是带时区的 ISO-8601` |
| `--now` 合法（`confirm()` 默认给 `NOW`） | 退 0，`gate=grant` |

所以「时钟错误」这个判定**属于影响面门**，码是 `E_MS_ARCH_HOLD`。r6 在 CLI 参数层用 `validate_append_at` 提前拒绝，码变成 `E_FIELD_OUT_OF_RANGE`，把这条契约改掉了。**把这个提前拒绝删掉。**

## B19 的真实解法

b9 修 B19 时把判门时钟换成 `tx.moment`（锁内墙钟），于是门永远拿到合法时钟 → 缺时钟/坏时钟再也不拒（我最初看到的就是「非法 `--now` 退 0 还写盘」）。但 B19 要求的是「判门时点 == 入账时点」，不是「必须用墙钟」。

正确形态：**调用方注入的那个已校验时点，就是本次事务的唯一时点**——门用它判、事件用它 `at`。这样既不分裂，也不允许「旧时点过门、当前时点入账」。

## 修法

1. `src/codist/registration_transaction.py`：`begin(root, ledger, *, moment: datetime | None = None)`，`_Transaction.__init__` 用 `moment if moment is not None else clock.utc_now()`。其余调用方不传 → 行为不变（默认墙钟）。
2. `src/codist/milestones.py` 的 confirm：
   - `now = args.now or ""`；
   - 只有 `now` 能被解析成**带偏移**的 ISO-8601 时，才把它作为 `moment` 传给 `begin`；否则传 `None`（那时门会拒，根本走不到 append，绝不能拿 naive 时间当 `at`）；
   - 影响面门恢复用调用方时钟：把 r6 之后写成 `now=tx.moment.isoformat()` 的地方改回 `now=now or None`（**这一处就是 `E_MS_ARCH_HOLD` 的来源**，不要写成校验后提前 return）。
3. 删掉 r6 加在 `milestones.py` 的 `validate_append_at(args.now)` 提前拒绝。

## 判据

```powershell
python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm tests.test_milestones
```

必须全绿。另加一条**新测试**（放 `tests/test_milestones_confirm.py`）：注入一个固定的带偏移时钟（如 `2026-11-08T21:00:00-05:00`）确认成功后，账本里 `milestones.confirmed` 的 `at` **逐字等于**该注入时钟——这是 B19 的「单一时点」证据，不许只断言「接近」。

变异证据：
- 把 `now=now or None` 改回 `now=tx.moment.isoformat()` → 上面三条判据里的「缺时钟/坏时钟」必须重新退 0；
- 把传给 `begin` 的 `moment` 改成恒 `None` → 新增的「`at` 逐字等于注入时钟」必须变红。

## 交回

- 报告写 `dispatch/M10/toolfix-b9/report-r7.md`（不要写 `-o` 那个路径）。
- 另跑：`python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4`、`python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`、`git diff --check`。
- 结尾 `STATUS: done | blocked`。
