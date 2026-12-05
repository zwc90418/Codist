结论：**fail**  
P0: **0** / P1: **4** / P2: **2** / P3: **0**

本次只读审查，未修改文件、未运行测试套件。逐项核对结果：

| 项目 | 判断 |
|---|---|
| 1. 规则文件选择 | 四候选齐全；零候选、多候选无块均阻塞注入，不默认创建 AGENTS.md；读取异常处理有 P1 |
| 2. 重复注入 | 替换分支保持一份，重复块拒绝；`test_c7` 比较的是文本，见 P2 |
| 3. 过期四态 | 版本、digest、正文完整性依次检查；STALE 退出 2；四态使用不同输入 |
| 4. 进度报告 | `plan.py:83` 比较 bytes；BOM/围栏先拒；StaleReport 确实追加账本事实；不写 PROGRESS，但既有账本锁可能创建锁文件 |
| 5. skill 漂移 | `arch check`、`milestones confirm` 有静态补全；未枚举模块会拒绝；命令解析及开关归属存在两个 P1 |
| 6. skill 形状 | 行数为 43/70/125/54/58/36，均达标且声明一次一片；出图片仍含契约正文，P2 |
| 7. 人工 AC | `manual.jsonl:1` 起四条均 open，签署字段为空；收据明确待判；report.md 尚不存在 |
| 8. 能力表 | 旧 359 条未改，追加 7 条、total=366；冻结摘要与计数显式更新；AC-40/41/48 均被真实 REQ acceptance 引用 |

附加核验：**27 条日志哈希全部匹配**；三个负例首行码符合合同。相对 `d0e240c` 的禁区目录及 PROGRESS 未见改动或新增文件。EP-05/06/07 均是真 CLI；但 red 证据另有以下问题。

## P0（阻断，必须修）

无。

## P1

- **读取失败被当成空规则文件，可能覆盖用户内容。**  
  [doctor.py:118](F:/codist/src/codist/doctor.py:118) 使用 `errors="replace"`，并在 `OSError` 时返回空串；[doctor.py:290](F:/codist/src/codist/doctor.py:290) 随后按 MISSING 处理，确认后在第 322 行写回。非法 UTF-8 会被替换后覆盖；读失败但仍可写时，原文件可能被整个替换。它违反“不可判定则阻塞”和精确替换要求，涉及用户规则内容丢失。应严格解码，读取失败直接阻塞，禁止进入写分支。

- **遇到参数值或位置参数后停止扫描，漏掉后续无效开关。**  
  [doctor.py:451](F:/codist/src/codist/doctor.py:451) 的 `break` 使 `{python} -m codist.plan --root . --frobnicate` 只检查 `--root`；`{python} -m codist.prd check prd/PRD-0001.md --frobnicate` 同样漏检。真实 skill 的 `findings --severity p2 --open` 连 `--open` 都没有检查。AC-48 的阻塞门因此可放行无效命令。应解析完整命令，区分参数值与位置参数，并覆盖二者之后的非法开关。

- **开关按模块合并，错误的子命令与开关组合也能通过。**  
  [doctor.py:539](F:/codist/src/codist/doctor.py:539) 将开关汇总到模块，[doctor.py:571](F:/codist/src/codist/doctor.py:571) 仅检查模块集合。例如 `{python} -m codist.prd register --strict prd/PRD-0001.md` 会被认可，但 `--strict` 只属于 [prd.py:631](F:/codist/src/codist/prd.py:631) 的 `check`，`register` 不接受。应保留子命令层级及其参数归属，按完整调用路径校验。

- **三个 red 证据由无条件失败制造，不能证明实现前缺口。**  
  [rules_check.py:36](F:/codist/tests/doctor/rules_check.py:36)、[plan/check.py:37](F:/codist/tests/plan/check.py:37)、[skills_check.py:34](F:/codist/tests/doctor/skills_check.py:34) 都先断言实现正确，再调用 `self.fail()`。对应 `C-01/C-05/C-10.out:7` 明确落在这些调用上。因此 exit=1 与功能缺失没有因果关系，不能作为图纸要求的 red 证据验收。应移除人为失败，提供可标识基线版本的真实失败回放及实现后的通过证据；若固定步骤合同阻碍真实验证，应提出 repair，不能补造历史失败。

## P2

- **出图片仍复制字段表、枚举和约束，自检与测试共同漏报。**  
  [SKILL.md:41](F:/codist/skills/codist-drawing/SKILL.md:41) 保留任务字段表，第 59 行枚举 `kind`，第 76 行起复制字段约束，违反 [PRD-0001.md:2258](F:/codist/prd/PRD-0001.md:2258)。[doctor.py:354](F:/codist/src/codist/doctor.py:354) 只识别特定“字段｜类型”表头；[test_skills_inventory.py:58](F:/codist/tests/test_skills_inventory.py:58) 又复用同一检测函数，不能独立证明无契约正文。应将这些内容改为权威引用，并增加能捕获当前字段表的反例。

- **“字节一致”的部分证据实际比较归一化文本。**  
  [test_rules_injection.py:130](F:/codist/tests/test_rules_injection.py:130) 两次通过 `read_text()` 比较；[receipt_facts.py:35](F:/codist/dispatch/DRW-0019/T03/run/receipt_facts.py:35) 使用 `text=True`，随后将 stdout 重新编码计算摘要。换行已经可能被归一化，无法支撑 [receipt.md:91](F:/codist/dispatch/DRW-0019/T03/receipt.md:91) 的原始字节对照表述。应分别使用 `read_bytes()` 和二进制 stdout 捕获，重新生成证据。此问题不否定 `plan --check` 本身的 bytes 比较实现。

## P3（记录，不阻断）

无。