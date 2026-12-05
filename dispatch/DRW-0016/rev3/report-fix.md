STATUS: done

# R3B 回执：DRW-0016 rev3 真实复跑（评审 + 全量日志）

## 一、codex 只读评审（真的跑了）

- `dispatch/DRW-0016/rev3/codex-r1.md` 已真实落盘：**2,069 字节 / 1,315 字符**，12 行，mtime `21:26:58`，
  `codex exec` 退出 0（`codex-prompt-r1.md` 作 stdin，`-m gpt-6-astra`、`high`、`-s read-only`、`-C F:\codist`，约 2 分 18 秒）。
- 内容是对 rev3 的实际复核，不是抄 prompt：逐条点名 `W-31…W-35`（DRW-0016.md:930）、T12 `authority_of`（:3723）、
  `C-06`（:3502）、`D-07…D-10`（:3626）；把 rev2/rev3 机器块做了逐字段 diff，并核了 98 条 AC case 点名。
- 结论：**P0=0，P1=0（r3 的 P1 在合同层关闭），P2=1，P3=0（P3 关闭）**。

## 二、r1 的 P2（原样抄录）

> **P2｜既有上游验收冲突仍在。** `PRD-0001.md:3064` 的 c5 要求拒绝缺三轴的 @1，`3090` 行却绑定
> `test_c5_pass_with_notes_registrable`。披露为债不能使两者一致。**最小修法：**修订并注册 PRD，使 criterion
> 与命令一致，保留 @1 拒绝和 @2 带债注册两类断言，再同步图纸 pin。本问题不是 rev3 引入。

我复核过 3064/3090：属实，即 `report.md` 未证明事项 ② 那条 AC-132/c5 PRD 文本债。

**未改图纸、未注册 rev4，等督导裁决。**

## 三、全量日志（真实条数）

- 命令：`py -m unittest discover -s tests -t .`（`tests/__init__.py` 已把 `src` 注入 `sys.path`）。
- **第 1 次**（21:24:45→21:29:11）：`Ran 2530 tests`，**FAILED (failures=1)**，唯一失败
  `tests.test_arch_unblock.WidenedRepoRecordTest.test_g1_record_is_the_union_of_r1_and_prd_candidates`：
  候选集含 `dispatch`，committed `r2` 影响面记录没有——rev3 给 DRW-0016 新增了 `dispatch` 模块（rev2 无）。
  督导并发验证的 `verify-sup-full.log`（21:28:10）同样是 `Ran 2530 / FAILED (failures=1)`，与我这跑一致。
- **第 2 次**（21:34:07→21:39:04）：落盘 `full-suite-real.log`，**`Ran 2530 tests in 297.435s`，`OK`**。
  尾部 `OK` 后还有一行某测试泄漏的子进程 stderr（临时目录 demo coverage 提示），不影响判定。
- 两次之间 `arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json` 于 `21:27:55` 被加了一行 `"dispatch"`
  （+1 行，其余逐字不变）。这是督导按「只加宽不缩」做的记录修复（`report.md` ⑤、`receipt.md` #15），不是我写的；
  它正是第 1 次红、第 2 次绿的唯一原因：G1 断言「committed r2 ∪ 当前候选集」。

## 四、真实性声明

- 本轮**没有伪造**评审或日志：`codex-r1.md` 是上面那条命令的真实产物，`full-suite-real.log` 是
  `py -m unittest discover` 的真实输出（2530 条）。
- 旧 `dispatch/DRW-0016/rev3/full-suite.log` 我**没有删改**；但它在 `21:32:55` 已被督导的并发验证覆盖成
  一份 2530/OK 的日志，原来那份夹具输出我这边无法还原。
- 只写这三个文件；未改图纸/`src`/`tests`/`prd`/`ledger`/`plan`；未 `git commit`。
