# DRW-0025/T01 独立只读评审（r3：r2 两条测试缺口复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。

## 背景

r2 结论 `fail`：P0=0、P1=0、P2=2、P3=0，两条都指向**回归测试缺口**（不是生产实现错误）：

1. `test_check_config_uses_project_root_from_nested_directory` 只写全局配置，项目根没有
   `.codist/agents.json`；即使 `check-config` 错误地解析当前子目录，也会读到同一全局视图。
2. 旧 digest 用例从缺段直接切到非默认 supervisor 段，没有覆盖显式空段
   `{"supervisor": {}}`；若把 `present` 误改成按字典真值判断，空段会被当作缺段。

已修：

- 嵌套目录用例现在先写项目级 supervisor 覆盖（`management=1500`、`code=600`、
  `max_duty_dispatches=5`，全局为 `900` / `3`），再从子目录不带 `--root` 调用
  `check-config --json` 与 `config read`，断言两者都读到项目值、`config_digest` 等于项目根解析值；
  再把项目级改成非法 `on_breaker=halt`，断言 `check-config` 退 2、stdout 为空、stderr 以
  `E_FIELD_OUT_OF_RANGE:` 开头。
- 长用例在缺段旧 digest 之后单独写 `{"supervisor": {}}`，断言 `present=True`、
  `view()` 等于缺省视图、`config_digest !=` 固定旧值；再写回 `{}`，断言 digest 恢复到
  `22b00b7b31865e11df0182b888becf81695c798d65a8b83b56426d2746161313`。

## 本轮重点

1. 上述两条是否**真修**，而不是只改文案；特别是：
   - 若 `check-config` 仍按 cwd 解析，项目覆盖用例会不会红？
   - 若 `present` 改为 `bool(section)`，空段用例会不会红？
2. 新用例是否引入不稳定（临时目录、`os.chdir` 清理、`CODIST_HOME` 隔离、真实 home 访问防护）。
3. 生产实现是否仍满足 T01 合同：`agents_config.py` 400 行整、净增 0；`supervisor_config` 域模型；
   `supervisor` CLI 只有 `check-config` 成功路径；5 个码与文档逐字一致；`test_gate_decoupling`
   只加 `M9_SUPERVISOR_CODES`、未动 `PRE_T1_*`。
4. 只报 P0/P1/P2；P3 可选。没有新问题就 `pass`。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/run/01-c01-red.out`
- `dispatch/DRW-0025/T01/run/02d-c02-green.out`
- `dispatch/DRW-0025/T01/run/03c-c03-green.out`
- `dispatch/DRW-0025/T01/run/04c-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05c-c05-green.out`
- `dispatch/DRW-0025/T01/run/06b-targeted.out`
- `dispatch/DRW-0025/T01/run/07b-arch-check.out`
- `dispatch/DRW-0025/T01/run/gates.log`
- `git diff -- src/codist/agents_config.py src/codist/config.py src/codist/supervisor.py src/codist/supervisor_config.py src/codist/codes.py tests/test_supervisor_budget.py tests/test_gate_decoupling.py docs/DRAWING-CODES.md`

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
- 只报你能用手上文件/只读证据证明的事。
