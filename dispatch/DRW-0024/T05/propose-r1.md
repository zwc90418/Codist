**结论：`propose(repair)`，T05 在派工前置核验中停手，未修改任何文件。** `py -X utf8 -m codist.next --json` 退出 0，指向 `DRW-0024/T05`；阻塞在验收合同，不在派工状态。

- **P0 回归门禁**：`py -X utf8 -m unittest tests.test_doctor tests.test_scaffold` 退出 1，报 `ModuleNotFoundError: No module named 'tests.test_scaffold'`。当前 `HEAD` 和指定基线 `ec9a6b7` 均只跟踪 `tests/test_scaffold_gate.py:40`；实跑 `tests.test_scaffold_gate` 的 8 项测试全部通过，退出 0。新增兼容文件超出本轮写集。
- **C-03 合同冲突**：`drawings/DRW-0024.md:1429` 执行 `test_worker_card_limits_content_and_safety_valve`，派工书指定 `test_worker_card_limits_content_and_rejects_violations`。请督导将回归门禁改为 `tests.test_scaffold_gate`，并统一 C-03 方法名，或明确授权在新测试文件内保留兼容入口，再重新派工。

**三步证据**
- C-01 / C-02：`py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema` 均未执行。测试类探测退出 1 是模块不存在，**不计作真实红测**。
- C-03：`py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve` 未执行，未取得退出码。
- 其余只读核验：`tests.test_doctor`、`tests.test_worker_entry`、`tests.test_arch_rubric`、`py -X utf8 -m codist.doctor` 均退出 0；`py -m codist.arch check arch/ARCH-0001.md` 退出 0，无 `E_ARCH_RATCHET*`。

**交付与未做项**
- c1 骨架、最小填充 diff 与真实校验结果未产生；c2 五类坏卡未执行，均无拒绝证据。
- 行数经 PowerShell 和 Python 独立复核：`worker/arch.md:1`、`worker/code.md:1`、`worker/management.md:1`、`worker/requirements.md:1` 各 9 行，仍是原薄壳。
- `git diff HEAD --exit-code -- skills src/codist/doctor.py` 退出 0；`src/codist/doctor.py:393` 的 200/50 口径未动。未进入施工，未发起自评审，无评审结论。

STATUS: propose