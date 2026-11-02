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
