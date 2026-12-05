# 授权特例：DRW-0016 在 rev29 后判 stale（2026-11-09）

## 事实

- PRD rev29 改写了 **REQ-115**（追加 command/manual 边界，新增 AC-141）。
- `DRW-0016` rev1（M6 首图）的 `scope.req_refs` 含 `REQ-115`，钉的是 PRD rev28。
- 按 `codist.prd_revision._stale_findings`，rev28→rev29 的变更命中该图 scope，
  `prd_revision scan` 会报 `E_PRD_HASH_MISMATCH`（1 条）。

## 处置（操作员 2026-11-09 授权）

- **不现在重钉** DRW-0016：M6 的 PRD 与图纸在 review 需求定稿后会整体重建，现在重钉是白做。
- AC-141 的校验实现也随 DRW-0016 重建落在 **M6**（REQ-115 属 M6，M5B 的图不能认领它）。
- `prd_revision scan` 的这 1 条 finding **如实报告**，不隐藏、不放宽判据、不写进「已知通过」。
  除它以外的十道门必须全绿。
- 到期：M6 重建 DRW-0016 时（先评审、后注册），届时该 finding 自然消失。

## 授权来源

`operator@2026-11-09:authorize-M5B-rev29#dispatch/M5B/PLAN.md`

## 不许做的事

- 不许为了让 scan 变绿而把 DRW-0016 的 scope 里的 REQ-115 摘掉（那是改合同，不是修事实）。
- 不许把这条 finding 记成「已豁免即通过」；它是**已知债**，不是通过。

> 2026-11-12 resolved：DRW-0016 rev2（seq230）重钉 PRD rev30 / ARCH rev16，stale 消失。
