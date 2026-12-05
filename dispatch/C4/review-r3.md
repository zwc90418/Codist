## 总结

**P0=0 / P1=2 / P2=1。不能签字注册。** r2 的六项中，五项已关；P1-4 修复了 `drawing_task` 漏扫，但时钟门仍有两个独立漏检：**包初始化文件不在闭包内；同一行的第二次时钟调用会沿用第一次调用的豁免。** 两个反例均通过内存替换输入验证，真实 `arch check` 都退出 `0`，没有报错。

独立复算确认：`arch/ARCH-0001.md:733` 是未签字的 `@4` rev20，105746 字节，文件 SHA-256 为 `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，`arch_hash` 为 `52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。`standard`、16 组件、107 模块（99 existing、8 planned）、S1–S6 均相符；**gap 实为 21 条，不是 20 条**。

## 逐条复核

| 编号 | 关掉了？ | 证据 | 残留 |
|---|---|---|---|
| P1-1 推进门 | **已关** | 两个 CLI 的夹具回执一致：4 组件、缺 reason、缺 mode 均退出 `2`，分别报 `E_ARCH_MINIMAL_LIMIT`、`E_ARCH_MINIMAL_WAIVER`、`E_ARCH_MODE`，路径均为 `/arch`；真实 rev20 的 standard 块和合法 minimal 均退出 `0`。见 `dispatch/C4/run/02-gate-probes.out:54`。 | `src/codist/arch_schema.py:95` 只做版本分流和路径转换，复用 `src/codist/arch_contract.py:44`，没有第二套 mode 判定。 |
| P1-4 时钟闭包 | **部分关闭** | 实扫 70 模块；`drawing_task.py` 第 61、379 行均命中，有非空理由。rev20 无报错，rev21 的 11 项全部过期；另起一行新增调用、缺失 `drawing_task.py` 均实测报 `E_ARCH_CLOCK_READ`。见 `dispatch/C4/run/05-clock-scan.out:3`、`arch/ARCH-0001.md:2414`。 | G-3 如实记录了 ctx 未迁移；但它不是下列两个静态漏检的豁免。 |
| P1-6 规模旧债 | **已关** | 逐一对比 Git HEAD、基线和工作区，46/46 条吻合。`ownership.py` 为 `1207 / 1207 / 1207`，无 approval；实调 rev21 返回 `E_ARCH_RATCHET_OVERDUE`。见 `dispatch/C4/run/10-ratchet-baseline.out:30`。 | 旧债仍在 `arch/ARCH-0001.md:2463`，未算作本轮获批增长。 |
| P1-7 越层边 | **已关** | 三处真实导入分别是 `src/codist/drawing_checks.py:27`（service→cli）、`src/codist/review_channel.py:74`（io→cli）、`src/codist/arch_clock.py:42`（io→cli）。与 `arch/ARCH-0001.md:2442` 起三条 gap 的源、目标、行号和层逐一吻合。 | 三条均有收敛方式和 `supervisor/M3`；关闭的是**漏登记**，不是越层债本身。 |
| r2 新 P1 拒绝码 | **已关** | 三个 mode 码实调 `is_known_reject_code` 均为 `True`。独立 AST 扫描整个 `src` 并与 HEAD 比较：本轮新增 20 个不同的 `E_ARCH_*` / `W_ARCH_*` 字面量，未登记数为 **0**。见 `src/codist/drawing_codes.py:674`、`src/codist/code_registry.py:48`。 | 全量扫描另有 22 个 **HEAD 已存在**的未登记码；不能说全仓无码表欠账，但不属于本条 `@4` 增量。 |
| r2 新 P2 文本 warnings | **已关** | `src/codist/arch.py:88` 的 JSON 分支仍直接输出结果；成功和失败文本分支都到第 100 行打印 `warnings`。两条文本路径均有针对性断言：`tests/test_arch_cli_json.py:70`。 | 本次未执行注册，结论来自分支核对与已有测试回执 `dispatch/C4/run/09-target-tests.out:1`。 |

## 三个额外判断

1. **minimal 码不是只靠闭集“看起来合法”。** 我仅在内存中把候选改成有合法豁免、但组件超限的 minimal，真实 `arch check` 退出 `2`，唯一错误是 `E_ARCH_MINIMAL_LIMIT /components`。不过，某张图填了这个码，不等于它自己的 `negative.cmd` 就能触发；码表只证明码存在，具体命令仍须执行取证。见 `src/codist/arch_contract.py:51`、`src/codist/code_registry.py:63`。
2. **rev19 不会因缺 mode 被追溯判红，但当前工作区确实会报另一种红。** 里程碑按事件读取并验哈希的 pin 快照；实取 rev19 事件和快照，结果为 `[]`。图纸在 pin 为最新注册版本时核当前正文，旧 pin 才读该版事件快照。当前账本最新是 rev19、工作正文已是未注册 rev20，实测报 `E_ARCH_PIN_HASH`；在内存中换回真实 rev19 正文后结果为 `[]`，没有 `E_ARCH_MODE`。见 `src/codist/milestones.py:404`、`src/codist/arch_snapshot.py:119`、`src/codist/drawing_arch_pin.py:383`、`src/codist/drawing_arch_pin.py:411`。
3. **20 条 warning 可接受，不是本轮拒签原因。** 独立运行普通 `arch check` 得 `0` 错误、`14+1+5` 条告警；加 `--placeholder` 后仅多出 `E_PLACEHOLDER_MISSING`，退出 `2`。五项批准均对应真实增量：`arch_register` 470→493（+23）、`arch_schema` 482→489（+7）、`drawing_arch_pin` 723→727（+4）、`drawing_codes` 768→808（+40）、`milestones` 947→948（+1）。见 `dispatch/C4/run/10-ratchet-baseline.out:2`、`dispatch/C4/run/03-arch-check-after.out`。

## 新发现

- **P1：包初始化文件漏扫。** `src/codist/arch_clock.py:73` 补父包时只纳入以 `codist.` 开头的名字，根包 `codist` 不在实际闭包中。只在内存中给 `src/codist/__init__.py` 增加一次未放行的 `date.today()`，真实 `arch check` 仍返回 `0`。包初始化是导入检查器时会执行的代码。当前闭包清单可核 `dispatch/C4/run/05-clock-scan.out:2`。
- **P1：一条时钟豁免能覆盖同一行的多次调用。** `src/codist/arch_clock.py:121` 只按 `(path, line)` 查例外，不核命中次数。在内存中把 `src/codist/drawing_task.py:61` 从一次读取变成同一行两次读取，真实 `arch check` 仍返回 `0`；对照组把新增调用放到新行，则正确退出 `2`。
- **P2：复评任务的候选摘要少算一条 gap。** `dispatch/C4/review-task-r3.md:11` 写 20，实际解析 `arch/ARCH-0001.md:2321` 得 21。哈希正确，是摘要错，不应为凑数删除机器块条目。

## 最小修复面

1. 将实际执行的包初始化文件纳入时钟闭包；增加包初始化中新时钟调用必须报 `E_ARCH_CLOCK_READ` 的入口测试。
2. 禁止一条例外放行同一行的第二次调用；为现有单调用通过、同一行双调用拒绝补一对测试。
3. 将复评摘要改为 21 条 gap。两项 P1 修完后重新出具时钟探针和 `arch check` 回执，再进入签字流程。