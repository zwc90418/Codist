FAIL

① A1 的判据正确。rev17 及更早 pin 的图会保留，rev18+（当前 DRW-0014～0018）会排除，不会漏掉 rev17 世界应覆盖的图。解析失败、缺 pin 或 pin 非整数的图不会加入 ignore，会被复制进临时根，随后由链路报错；因此是 fail-closed。回调读取文件本身没有当前仓库内的漏图问题；非 UTF-8 文件会使 `copytree` 直接抛异常。

② `REF_TOKEN` 实际接受 `REQ-/AC-/DEC-` 加 2～3 位数字；`fullmatch` 后仍按 scope/decision 集合解析，判据未放宽。`AC-1`、`AC-1234`、`AC-abc` 仍不会成为有效引用；`AC-800` 虽格式合法，但不在 scope，仍判悬空。

③ A3 与代码一致。`full` 执行结构、签名、六个 checker、注册门及提交产物；`run_checks`/checker 只校验声明和命令形状，不执行 evidence 命令。证据执行和逐 case 留痕在 `closure.py` 收口路径。

④ 两个正例在回退修复后都会失败；反例目前不能充分防止“任意长度”退化，因为 `AC-1234` 没加入 scope，即使正则接受，也会因不在 scope 而得到同样的 `E_CHECKLIST_DANGLING`。

Findings:

- **P1** | [src/codist/decision.py:45](F:/codist/src/codist/decision.py:45) | 决策记录仍只接受 `DEC-\d{2}` | A2 让 checklist 接受 2～3 位 DEC，但 `DEC-101` 不能注册为真实 decision，三位 DEC 引用无法真正解析闭环 | 将决策 ID 模式同步为 2～3 位（最好抽成共享常量），并补三位 DEC 的正反例。

- **P2** | [tests/test_contract_checklist.py:195](F:/codist/tests/test_contract_checklist.py:195) | 反例测试无法挡住 `AC-\d+` 的任意长度退化 | `AC-1234` 未加入 scope；无论正则是否接受，都会因“不在 scope”报悬空 | 将 `AC-1234` 加入 scope 后断言仍悬空，或直接断言 `REF_TOKEN.fullmatch`/manual `AC_ID_PATTERN.fullmatch` 对超长编号返回失败。

未能证明的事项：按要求未运行测试套件；运行时行为均由静态代码、diff 和现有夹具推断。