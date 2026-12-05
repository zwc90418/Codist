# 任务 T-FIX：DRW-0016 rev2 注册后，三条测试的预期要跟着更新（别放宽判据）

仓库 `F:\codist`。`DRW-0016` rev2 已注册（`@7`，pin PRD rev30 / ARCH rev16，ledger seq230），
主图纸 `drawings/DRW-0016.md` 已换成 rev2。这**解掉了 M5B 的一条授权豁免**（
`dispatch/M5B/waivers/DRW-0016-stale.md`：DRW-0016 钉 rev28 的 stale，留到 M6 重建时重钉）。
结果有三条测试现在红，都是「预期写死了旧状态」，不是判据回归：

```
FAIL tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_zero (EP-02)
FAIL tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint
FAIL tests.test_m5b_checks.Legacy.test_latest_registered_drawings_are_not_backscanned
FAIL tests.test_prd_revision.ReadOnlyTest.test_scan_does_not_touch_the_repository_copy
```

（`test_first_line_matches_entrypoint` 是同一个 EP-02 断言带出来的，一起改。）

## 要改的三处

1. **`tests/test_contract_e2e.py` 的 EP-02**：现在 `prd scan` 在真仓库上 exit 0、首行 `pass`。
   把 `self.assertEqual(result.returncode, 2, ...)` 与 `assertIn("E_PRD_HASH_MISMATCH")` /
   `assertIn("DRW-0016")` 改成 exit 0；`test_first_line_matches_entrypoint` 里 EP-02 的首行断言也改成 `pass`。
   注释写清：M5B 的 `DRW-0016-stale` 豁免已由 rev2（seq230）重钉消解，scan 的 stale 判据覆盖仍在
   `tests/test_prd_revision.py` 的单测里，不靠这条 e2e 撑。
2. **`tests/test_m5b_checks.py::Legacy::test_latest_registered_drawings_are_not_backscanned`**：
   它断言「每张最新已注册图都 < @7」；现在 `DRW-0016` 是真正的 @7 图。改成
   「**@7 之前的**最新已注册图不被回溯判」——遇到 `version >= 7` 的图直接 `continue`
   （加一行注释：DRW-0016 rev2 是仓库第一张真实 @7 图，@7 图本来就要被 @7 判据判，不属于“回溯”）。
   不许把断言删掉或改成永远真。
3. **`tests/test_prd_revision.py::ReadOnlyTest::test_scan_does_not_touch_the_repository_copy`**：
   它靠真仓库里 DRW-0016 的 stale 来制造 findings。现在没有 stale 了，这条测试要在**副本里自己造**：
   - 复制完之后，把 `copy_root/drawings/DRW-0017.md`（或任一张图）机器块里 `prd.hash` 改成一个错的
     值（只改副本，不碰真仓库），让 scan 必然报 `E_PRD_HASH_MISMATCH`；
   - 断言：exit 2、输出里有 `E_PRD_HASH_MISMATCH`、**`before == after` 仍然成立**（这才是这条测试的
     主旨：scan 只读）。原来那三条“必须点名 DRW-0016”的断言删掉，换成不点名具体图纸的等价断言。
4. 顺手：在 `dispatch/M5B/waivers/DRW-0016-stale.md` 末尾加一行
   `> 2026-11-12 resolved：DRW-0016 rev2（seq230）重钉 PRD rev30 / ARCH rev16，stale 消失。`
   （只加这一行，不改历史正文。）

## 边界

- 只改上面 4 个文件；不改 `src/`、`drawings/`、`prd/`、`ledger/`、`plan`、其它测试。
- 不许把任何断言改成无条件通过；每条改动都要保留它原本要证明的东西。
- 不 `git commit`；不跑 codex 以外的其它评审通道。

## 证据与交付

```bat
py -m unittest tests.test_contract_e2e tests.test_m5b_checks tests.test_prd_revision
py -m unittest discover -s tests -t .        # 基线：2530 条，结束必须 0 失败
```

- 收据 `dispatch/DRW-0016/rev2/testfix/receipt.md`：结论先行、逐条命令 + 退出码、每条测试改了什么
  以及「原本证明什么、改后仍证明什么」；
- 报告 `dispatch/DRW-0016/rev2/testfix/report.md`：`STATUS: done` 开头，≤1 屏。

## 自评审

codex 只读评审一轮（评审者不许跑测试套件）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/rev2/testfix/codex-r1.md -
```

题目：① 每条改动是否只是「跟着事实更新预期」，有没有顺手把判据放宽；② 第 3 条在副本里造的 stale
是否真的能触发 scan 的 `E_PRD_HASH_MISMATCH`；③ `before == after` 这条只读断言有没有被削弱。
P0/P1/P2 修完复审（`codex-r2.md`），P3 记下。
