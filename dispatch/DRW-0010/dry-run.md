# DRW-0010 干跑记录

## 编号缺口

1. CAS 判据在锁外算、锁内比对
2. 收口 digest 与 head 的绑定

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | CAS 锁外判据 | 读 head 快照，锁内重验，不一致即拒 |
| 2 | digest 绑 head | digest 输入含 head 序号，旧证据不可复用 |

rev1


## DRW-0010 rev2（handover-only）

只加 handover[]；无新增编号缺口。

## DRW-0010 rev3 缺口（升 `codist/drawing@5`，第 9 轮）

3. 六个交付物都没有 `req_refs`，任务 traces 里的 REQ-86/87/88 没有交付物回指（`@2` 的字段代差）
4. T04 认领 AC-105/106/107，但步骤没有执行它们的验收命令
5. EP-01 的 `e2e.cmd` 与 `invoke` 不是同一签名：invoke 带可选段 `[--dry-run]`，e2e 是裸 `--dry-run`
6. T04 的 C-02 是未登记的 `--dry-run` 命令，解析不到入口 invoke
7. EP-01 的调用链穿过 T02/T03 两个外部属主，`@4` 只能表达一个 `resolution_by`

## DRW-0010 rev3 处置

| # | 缺口 | 处置 |
|---|---|---|
| 3 | 交付物不回指 REQ | T01/T02/T03 的交付物分别补 `req_refs:["REQ-86"]/["REQ-87"]/["REQ-88"]`；T04 的 D-01 补三条 REQ，并新增 D-02 `entry_authority.py` / D-03 `drawing_schema.py` 回指 REQ-90 |
| 4 | AC 没被执行 | T04 追加 C-03/C-04/C-05 原样执行 AC-105/106/107 的 `verify.cmd` |
| 5 | e2e 与 invoke 签名不一致 | `invoke` 收敛为 `{python} -m codist.arch_cli rebuild --root . --dry-run`，e2e 与它逐字一致 |
| 6 | 步骤命令解析不到 | 同上：C-02 与 EP-01 的 invoke 逐字一致，不再是未登记命令 |
| 7 | 多属主链无法声明 | EP-01 加有序 `resolution_by:["T02","T03"]`（链上首次触达顺序）；REQ-90/AC-109 进 scope，T04 的 C-06 执行 `tests.test_resolution_chain` |

rev3 钉 PRD-0001 rev17；未删任何既有 AC/REQ，只新增 REQ-90/AC-109 的认领；wiring 的 from/to 与负例未改。

