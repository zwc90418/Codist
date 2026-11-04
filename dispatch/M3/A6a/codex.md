P0=0 / P1=2 / P2=2

[P1] `src/codist/drawing_selfproof.py:1208-1247`：未强制命令必须是 `{python} -m <module>`，任意首 token 都可能被当作 CLI 模块并误报 → 仅接受明确的 `{python} -m` 形式，并补非 `-m` 回归测试。

[P1] `dispatch/M3/A6a-fix/prompt.md:1`：`git status` 出现越界未跟踪目录 `dispatch/M3/A6a-fix/`，不符合本轮允许变更面 → 清理或移出本轮工作区。

[P2] `src/codist/drawing_selfproof.py:1317-1344`：仅凭 handover 模块名或任意 `from=entrypoint:<id>` wiring 即豁免，非法 handover/wiring 也可能压制 relabel finding → 豁免前确认接线与移交记录有效，并增加坏形态测试。

[P2] `dispatch/M3/A6a/report.md:94-95`：报告写 `P1=0`，但同目录 `codex.md:1` 记录 `P1=1` 且有阻断项 → 同步报告与最终评审结论。

1. 宽度：模块键精确相等，`codist.demo` 与 `codist.demo_extra` 不会误判；`--help`/`--stdout` 仅由声明、handover、wiring 豁免，符合契约。
2. `_module_names` 覆盖目录、单文件及子模块；同图、ref、声明模块、handover、wiring 均有对应路径。坏形态豁免见上述 P2。
3. 孪生按图号、revision、入口 ID、invoke 排序，确定性成立；finding 包含家族模块、命中图/入口及签名差异。
4. 38 个测试均有实质断言；旧测试改名并改为新契约下的拒绝断言，不是假绿。`run_checks` 确实调用同一检查器。
5. 静态核对确认 9 张图清单及 `DRW-0004/EP-05`、`DRW-0005/EP-01` 形态与报告一致；但动态审计无法完成。
6. 未发现 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**` 或账本改动；但存在上述越界 `A6a-fix` 目录。

`py -m unittest tests.test_entry_relabel` 及 9 条 `audit` 均因环境返回 “No installed Python found”，未实际执行。

P1 阻断项见上面两条；尚不能写“未发现未处置 P0/P1”。