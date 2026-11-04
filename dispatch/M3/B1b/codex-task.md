# codex 只读复核（round4）：B1b DRW-0012 两条 P1 的关闭

仓库 `<仓库根>`。只读，不修改文件、不写账本、不写 Git。对象是 **候选图纸**，不是实现；`src/` 未实现是 B4 的预期状态，不作为 finding。

## 只复核 round3 的两条 P1

1. W-15 与 W-20 曾用同一条 `check --stage full ...bad-state...` 却要求不同退出码。现在 W-15 改用独立夹具 `tests/fixtures/skip-resume/bad-fold/drawings/DRW-9007.md`，W-15 的 negative 与 W-20 不再同命令同/异退出码冲突；请核对 wiring 的 negative 是否不再自相矛盾。
2. W-09 曾以 `bad-out-of-scope` 验证 `drawing_codes#DRAWING_CODES`，不能证明码表接通。现在 T01 的 authority 与 W-09 的 `to` 都改为 `drawing_codes#drawing_finding`；W-09 的 negative 用 `bad-out-of-scope` 触发 `E_AMEND_OUT_OF_SCOPE`，由 `drawing_finding` 产生 severity/fix；码表内容仍由 T01 的 `tests.test_drawing_codes_have_fix` 收据锁住。请核对这两条判据是否各自成立。

## 已核事实

- 候选 `check --stage list` pass；`audit` 0；`--stage full` 仅 `E_CONFIRMATION_MISSING`（留给督导）。
- `resolution_by` 是整条可达链属主（`entry_authority.ordered_owners`），不是直接 `wiring.to`；round1 P0-1 已由代码与 check 结果驳回。
- 五个新码在 T01 一次登记；`scope_change` 为顶层可选对象，T02 同时交付 schema 与 ledger payload 契约；T05 补了 skip 授权字段与 `task.resumed` 事件闭集；T04 补了 `--of` 与提交故障注入；夹具/测试/收据均作为交付物登记。
- close/reopen 为纯消费 ref，不声明本图 authority；EP-02 指向真实候选路径。

## 输出

第一行 `P0=n / P1=n / P2=n`；只列仍阻断的图纸级问题。最后写“未发现未处置 P0/P1”或“两条 P1 已关闭”。不要把实现未落地写成 finding，不要重复已驳回的 `resolution_by` P0。
