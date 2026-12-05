**P1**

- **P1-1 授权在基线注册后不会继续做过期与撤销校验。** `_authorize` 只在新 marker 指向新基线时运行。复用当前锚点时，`_select_baseline` 直接返回，`check_repository` 随后只把非空 `capability_ref` 交给旧的 `check_ratchet`，因此已注册基线对应的 `grant.recorded` 即使后来过期或被撤销，仍会产生 `W_ARCH_RATCHET_APPROVED`，并允许后续同一基线的 ARCH 注册。证据在 `src/codist/arch_ratchet.py:197-224`、`src/codist/arch_ratchet.py:273-283` 和 `src/codist/arch_review.py:285-295`。现有测试只覆盖注册前撤销，见 `tests/test_arch_ratchet_anchor.py:198-203`。设计明确要求过期或撤销 fail-closed，应补充注册后过期、撤销和同 marker 后续注册的拒绝测试，并在检查路径逐项核验 grant。

**P2**

- **P2-1 `bootstrap_check_block` 确实绕过了两条真实架构诊断。** `src/codist/arch_register.py:218-222` 把投影后的 block 交给完整性与导入检查，`src/codist/arch_ratchet.py:312-320` 自动补入 `ratchet_inputs` 并把 `arch_ratchet` 改成 `service`。这会压掉 `E_ARCH_MODULE_UNMAPPED` 和部分 `E_ARCH_LAYER_IMPORT_INPUT`。当前 rev22 过渡需要保留旧 `arch check` 的四条 warning，因此暂不直接判为 P1，但必须把它记录成一次性 rev23 过渡，并补充“除这两个已知变化外仍能拒绝新模块和新越层导入”的负例。rev23 注册完成后应移除该投影。

- **P2-2 实仓闭环尚未完成。** 当前 `arch/ARCH-0001.md` 仍是 revision 22，机器块没有 marker，账本最后的 ARCH 注册事件也是 rev22，见 `ledger/current.jsonl:288`。`dispatch/C10-ARCH23/report-r1.md:28` 也明确说明真实 bootstrap、rev23 注册和独立评审尚未执行。临时根测试证明了注册路径，但不能证明真实仓库的 rev23 candidate、grant 和 rebuild 全链路。

- **P2-3 测试覆盖仍缺三个边界。** 没有注册成功后 grant 过期或撤销的测试，没有只改变 `capability_ref` 且有效额度不变的直接测试，也没有“一个线程推进父版、另一个线程随后提交旧父版”的并发测试。现有并发用例只验证同一 revision 的两个不同快照最终只有一个发布，见 `tests/test_arch_ratchet_anchor.py:295-319`。

**逐条结论**

- `1` P2。投影确实掩盖模块与层导入诊断，应限时并补负例。
- `2` pass。锚点来自 verified events 中最高 revision 的注册快照，快照路径、字节 hash、机器块 hash、marker 缺失和 marker 格式均 fail-closed，见 `src/codist/arch_ratchet.py:51-99`。
- `3` P1。新基线注册时的 canonical reason、父子额度、对象 revision、seq、过期和撤销检查基本完整，但已注册基线复用时没有重新验证 grant。
- `4` pass。`check` 与 `register` 共用 `check_repository`，注册锁覆盖父版复核、快照写入和 append，见 `src/codist/arch_register.py:387-456`。
- `5` pass。同 revision 的不同 hash 拒绝，同内容重放复用既有事件，校验失败发生在快照写入前，见 `src/codist/arch_register.py:400-430`。
- `6` P2。临时根场景下无 grant 会拒绝，有正确 bootstrap grant 可通过。真实 rev23 尚未注册，实仓证据缺失。
- `7` P2。已有 10 项新增测试和 107 项定向回归证据，但缺少上述 post-registration 授权生命周期和真实并发父版测试。
- `8` pass。行数、warning 字节不变和 107 项定向测试均有收据，见 `dispatch/C10-ARCH23/run/07-warning-compare.out`、`dispatch/C10-ARCH23/run/08-lines.out` 和 `dispatch/C10-ARCH23/run/06-after-tests.out`。
- `9` pass（代码路径）。rebuild 会保留所有已注册 marker，只追加 orphan 收据，不删除历史基线，见 `src/codist/arch_ratchet.py:292-309`。回滚的真实注册收据仍待补。

本次没有重新执行测试套件，结论依据静态代码路径、现有定向测试收据和账本状态。

REVIEW: block