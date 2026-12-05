# T01 裁决（第 1 轮评审前）

收据已看。**C-09 的 83 条失败不能靠迁移全部夹具解决**，结论如下。按此继续，不要再自己扩大或缩小范围。

## 决定 1：`@6` 首注册保留为过渡口

- 不把既有测试夹具迁到 `@7`（那要给几百个步骤补 do/intent/expect，等于重写测试，且会掩盖真规则）。
- 保留 `LATEST_SCHEMA = 7`（`@7` 字段可识别）；把 `declarations.register_check` 的“首次注册必须最新版”
  改成“**首次注册必须 ≥ @6**”：`@5` 及以下仍拒，`@6` 与 `@7` 都接受。
- 注释写清：`@6` 是 M6 前的过渡口；M6 开工时把下限改成 `@7` 是一行改动，已记入
  `dispatch/M5B/R2/report.md` 的后续项。**不要**加“只对测试放行”的开关。
- 这条决定的目的：让既有 83 条失败里与 `@7` 强制相关的部分全部消失，而不是改测试来变绿。

## 决定 2：授权扩围（这几个文件可以改）

| 文件 | 允许的改动 |
|---|---|
| `src/codist/arch_register.py`、`src/codist/arch.py` | 把组件 `req_refs` 规则接到真实 ARCH 注册/检查路径：注册态与 PRD requirements 要传进去；`arch check` 的退出码按 `is_blocking` 判，`W_ARCH_REQ_UNCOVERED` 不得让命令退 2 |
| `docs/DRAWING-CODES.md` | 按 `terminal_rows()` 逐字补六个新码与 fix（不得手写与常量不一致的行） |
| `docs/capability-baseline.json` | 六个 `code:E_*` 按 REQ-63 登记认领；同步 `ratchet.total` 与冻结摘要（337 → 343，若实际条数不同以真实为准） |
| `tests/test_declaration_model.py` | 把“版本表恰好到 @6”的断言更新为到 @7，并断言 `schema_version("codist/drawing@7") == 7` |
| `tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py` | 只改与基线条数/冻结摘要相关的写死值，不改判据 |
| `dispatch/M5B/R2/T01/receipt.md` | 把 `__FULL_SUITE_RESULT__` / `__FULL_SUITE_FAILURE_COUNT__` 换成真实数字；追加“督导授权扩围”一节，引用本文件 |

**不许**：批量改其它测试夹具、放宽六条规则的判据、给 `@7` 规则加 skip、把 warning 变 block 或反之来凑绿。

## 决定 3：先跑，再停

改完重跑这四条并把原始输出留在 `dispatch/M5B/R2/T01/`：

```
py -m unittest tests.test_m5b_checks
py -m unittest
py -m codist.drawing check --stage full drawings/DRW-0017.md
py -m codist.arch check arch/ARCH-0001.md
```

全量必须 **0 失败**；若有失败但确实不在你被授权的文件内，写清“对象 + 规则 + 建议”，不要自行再扩围。
完成后停住等 codex 评审（P0/P1/P2 全修），不要 commit。
