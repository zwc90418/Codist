# ARCH rev21 状态：草稿完成，等操作员决定 107 条例外

## 一句话

`arch check` 现在只剩 `E_ARCH_PRD_NOT_LATEST`（ARCH rev20 钉 PRD rev33，而 PRD rev34 已注册）。
ARCH rev21 草稿（纯重钉）已写好并逐字节核对，但**不能注册**：它生效会让 107 条「限期例外」同时到期阻塞。
这批例外是清偿还是顺延，需要你定；我先把授权不成立的那次顺延撤回了。

## 事实

| 项 | 值 |
|---|---|
| PRD | rev34 已注册（`prd.registered` seq285，`190d9c46…`） |
| ARCH | rev20 已注册（`arch_hash=77086050…`），仍钉 PRD rev33 |
| rev21 草稿 | 只改 `revision`、`prd.rev/hash`、`confirmation`；`components/layers/modules/drivers/adrs/technology/target_state` 与 rev20 逐字节相同，机器块外正文逐字节相同（`dispatch/ARCH-REV21/report.md`） |
| 到期例外 | 46 条规模棘轮 + 12 条读钟 + 49 条越层边，期限全部写 rev20（`due: M3` → `M3_BASELINE_REVISION = 20`） |
| astra 复评 | P0=0 / P1=3 / P2=1，`dispatch/ARCH-REV21/review-r1.md` |

## astra 的三条 P1（都已核实）

1. **顺延理由与事实冲突**：我写的"顺延到 22"依据是"M3 尚未收口"，但 M3 在 2026-11-05 就已收口
   （`milestone.closed(M3)` + `docs/closure/M3.json` 都是 closed）。理由不成立，授权来源也就无从谈起。
2. **`due=22` 含 rev22**：三门的判据是 `due < current_rev` 才阻塞，所以 `due=22` 意味着 rev22 仍然放行，
   "rev22 前清偿"这句承诺在配置上落不了地。要就要写 `due=21`（rev22 起阻塞）。
3. **rev21 不能带 `G-ARCH-LAYER-SCAN` 措辞**：`_pin_only_proof` 要求除 `revision`/`confirmation`/`prd`
   外机器块逐字节相同；改了 gap 文本就不再是纯重钉，而 C6 那条修订的 REQ 差集为空，走不了常规范围评审。
   所以 C6 的措辞更新必须等一个**带真实 REQ 增量**的修订（ARCH rev22 或与 PRD 下一次升版一起）。

## 我做的处置

- 把三份清单的 `due` 与 ARCH 草稿**全部还原到 HEAD**（撤销了那次未经授权的顺延）；
- `docs/TODO.md` 里关于此事的段落改写成"等操作员决定"，并写明 M3 已收口这一事实；
- 仓里现在只有这一个待决策项，`arch check` 只剩 `E_ARCH_PRD_NOT_LATEST`。

## 需要你定的

**107 条例外：清偿还是顺延？**

- 选**清偿**（C8）：按模块拆超限文件、12 处读钟改注入、49 条越层边收敛；工作量以周计，期间 `arch check`
  会一直红（或临时把 rev21 挂起）。
- 选**顺延**：请给一句话授权（例如"这 107 条按 M3 收口后的清偿窗口办理，允许顺延一版到 rev22 起阻塞"），
  我把三份清单的 `due` 设成 **21**（rev22 起阻塞，符合"rev22 前清偿或再批"），然后注册 rev21、重钉里程碑、
  重算 PROGRESS，仓回绿。
