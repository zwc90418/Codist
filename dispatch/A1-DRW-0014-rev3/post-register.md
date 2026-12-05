# rev3 注册后复跑收据（真实根 `plan --check`）

本收据补的是 R07 里唯一被标为「未验（注册后复跑）」的那一项：`T03/C-04`、`T08/C-05` 在**真实根**的绿灯。
签发时（注册前）它按顺序事实必然是红的：rev3 已起草未注册，派生进度里 M4 不再列已注册的 rev2。
注册后由督导复跑，结果如下。

## 注册事实

| 项 | 值 |
|---|---|
| 账本事件 | **seq278** `drawing.validated`，`object={kind:drawing, id:DRW-0014, rev:3}`，`milestone=M4` |
| `drawing_hash` | `9621d1583306a42dc6062844d7d2441494642538d8868c8c6aa8e0efa0b0b3d6` |
| `json_hash` | `a2268e2739b992e6b97b7d3b559dc28a171879e3552191fd11c7cc21f34d9966` |
| 评审记录 | `reviews/DRW-0014.rev3.review.json`（`pass-with-notes`，0 findings，exits 记 r1 fail / r2 pass） |
| 注册前 md | `drawings/DRW-0014.md` sha256 `8eaee14e7eb74aa99ac5428b7f1a70a8b7aa2da236591fecb7c0620bb16dfd52`，130335 字节 |

## 注册前（签发时的真实根，exit 2）

```
$ python -m codist.plan --check
E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成
[exit 2]
```

差异恰好两行（`run/plan-baseline.json`，逐字节比对通过）：

```
-| M4 | 设计链闭环与评审占位 | DRW-0014 rev2 | 12 / 152 | 17 / 178 | 已注册 |
+| M4 | 设计链闭环与评审占位 | 无 | 12 / 152 | 17 / 178 | 未出图 |
-| DRW-0014 | M4 | rev2 | 已注册（账本 seq 274） | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |
+| DRW-0014 | M4 | rev3 | 未注册 | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |
```

## 注册后（本收据，exit 0）

```
$ python -m codist.plan --write
已写入 docs\PROGRESS.md
[exit 0]

$ python -m codist.plan --check
docs\PROGRESS.md 与派生结果一致
[exit 0]
```

同一位置现在读作：

```
| M4 | 设计链闭环与评审占位 | DRW-0014 rev3 | 12 / 152 | 17 / 178 | 已注册 |      # docs/PROGRESS.md:17
| DRW-0014 | M4 | rev3 | 已注册（账本 seq 278） | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |   # :201
```

## 边界

- 这里只证明**真实根 plan 的注册后一致**；`T08/C-11` 的评审后复跑见 `run/06-post-review-check.out`（`pass`）。
- `arch/REGISTRY.json` 的陈旧投影（实存 2 条 / 账本 17 条）**不在本轮修复范围**，rev3 只主张「可重建」，
  重建登记为 C3E 单独一轮，见 `docs/TODO.md`。
- `claims check --strict` 在真实根仍是 exit 2（REQ-140–152 的既有漂移），rev3 的判据是「码集合精确等于基线」，
  不主张 strict 通过；基线见 `run/claims-baseline.json`。
