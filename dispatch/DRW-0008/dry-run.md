# DRW-0008 干跑记录

## 编号缺口

1. 注册门与证据校验的先后顺序
2. CheckContext 覆盖哪些输入

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 注册门与证据校验的先后 | 先证据后写事件，失败不落 registry |
| 2 | CheckContext 输入 | 只给事件/registry/上一版/人工记录，不给 root |

rev1

## DRW-0008 rev2（owners）

rev2 只补 docs/DRAWING-CODES.md 的 owners 条目，把 0002 rev20 释放的路径认领回本图 T03；无新增缺口。
