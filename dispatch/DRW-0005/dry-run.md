# DRW-0005 干跑记录

## 编号缺口

1. 严格门消费者
2. M2 收口的 deferred 记录

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 严格门消费者 | 出图校验与收口默认带 --strict |
| 2 | deferred 记录 | 写 docs/closure/M2.json 的 deferred/ac_deferred |

rev1

## DRW-0005 rev2（去递归）

rev2 把 EP-01 与 T05 的 e2e 从 closure check M2 改为 --help，避免收口时自调用；无新增缺口。
