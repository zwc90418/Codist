STATUS: blocked

# DRW-0059 rev2 / T02 修复轮 r3

派工 `D-349f462a398b4233a251f54da86706c1`，运行 `2fc3b6fb57fc434e99b91c06b637d11b`。

- F-03（P1）现有修复在锁内复用裁决的带时区解析规则检查整个已验证账本前缀。首次批准、pending 补写及其与冲突拒绝的交错均通过。补测覆盖日期、无时区、非法值及不按时点排列的历史事件。 [supervisor_resume.py:198](../../../src/codist/supervisor_resume.py#L198) · [supervisor_authority.py:392](../../../src/codist/supervisor_authority.py#L392) · [supervisor.py:240](../../../src/codist/supervisor.py#L240) · [test_supervisor_resume.py:431](../../../tests/test_supervisor_resume.py#L431)
- F-04（P2）现有修复在文件身份比对前校验双整数序列。畸形输入经裁决入口返回 `E_FIELD_OUT_OF_RANGE`，零裁决事件。 [supervisor_resume.py:178](../../../src/codist/supervisor_resume.py#L178) · [test_supervisor_resume.py:228](../../../tests/test_supervisor_resume.py#L228)
- F-05（P3）现有包装入口只为完整任务名补齐隐含图纸，风险、决定与信号顺序沿用原判定。补测验证补齐后仍保持先后顺序，输入申请保持原样。 [supervisor_resume.py:252](../../../src/codist/supervisor_resume.py#L252) · [test_supervisor_resume.py:322](../../../tests/test_supervisor_resume.py#L322)

## 本轮验证

| 门禁 | 登记命令 | green 退出码与证据 | red 变异证据 |
|---|---|---|---|
| C-04 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_no_decision_keeps_paused` | 0，[C-04.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-04.out)，SHA-256 `2e270eb6df4c91aec5d624cd30751ccbd23e100dd882b6ebf16ee6029c435914` | 退出 1，无裁决时默认放行使 `test_no_decision_keeps_paused` 失败。[C-04-mutation.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-04-mutation.out)，SHA-256 `c500983ba671811d595eff664be5db7a4cfcfa071a469e9c65a110704ab3107f` |
| C-05 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_denied_does_not_dispatch` | 0，[C-05.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-05.out)，SHA-256 `1c98265903932618168b76bef6851eceb6e2be79c4fc4be09412f916d7e317d6` | 退出 1，提案标识只绑定 dispatch_id使 `test_denied_does_not_dispatch` 失败。[C-05-mutation.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-05-mutation.out)，SHA-256 `c47eca415e2d5488b27c55067cb948f55cb89ed8b2e29e9813f0cd9c1a5602fa` |
| C-06 | `{python} -m unittest tests.test_supervisor_resume.Resume.test_granted_resumes_once_and_is_idempotent` | 0，[C-06.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-06.out)，SHA-256 `f619b9fd1785d39cba203b5ae879e545074935cb788cf7d453fbe997b2489402` | 退出 1，移除已派后继的防重派判定使 `test_granted_resumes_once_and_is_idempotent` 失败。[C-06-mutation.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/C-06-mutation.out)，SHA-256 `49680917b352d856c5df375fd61f33d19ef862391aa8fc5f9f01aba2566fc869` |

- 变异通过 `{python} -c` 在隔离的 unittest 进程内载入单处变异，再运行表中同名用例。
- 恢复套件 23 项和裁决套件 10 项均通过。[findings-green.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/findings-green.out)，SHA-256 `c0546536fdbaa62f778cc2810fbc624b8c98d2cd006a7ec6e4c3f31627084d9b` · [authority-current.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/authority-current.out)，SHA-256 `7031b54ff9f5880c807ee9614e3fa417ac455889197b41e090376d80e907ad9d`
- 131 项督导回归在 HEAD 与工作区均为 26 失败、2 错误，按失败签名逐项核对，增减均为 0。[eight-head.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/eight-head.out)，SHA-256 `35dbaadbe4ae24a34e5f2584e6a2628ebcd89074a4dcc7290891dd92441cbeb9` · [eight-current.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/eight-current.out)，SHA-256 `7d970dc26625823ab21c84d50725970b2782230b54fa87d6acc61e7340d5fc4b` · [eight-delta.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/eight-delta.out)，SHA-256 `3dc43f78fc4da8e37b118b66e8aeca13971f6308925413050310a00a8dbb1ac5`
- 图纸全检与当前 ARCH 检查退出 0。固定的 ARCH rev69 检查退出 2，87 条错误与 HEAD 逐项一致。[drawing-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/drawing-check.out)，SHA-256 `e0ba8b72f361b6f4f71dc78a0b7a570475bdd44e176caad604ba134208475403` · [arch-current-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/arch-current-check.out)，SHA-256 `418786ed6e09fb9dae8e4e7a803af177d2805a2a82dd57a673592291dc553503` · [arch-pinned-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/arch-pinned-check.out)，SHA-256 `86a90e47e07bd4e182946c0e81ea5c280b7015c4396ce35f35f3250f96d5262b` · [arch-pinned-delta.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/arch-pinned-delta.out)，SHA-256 `c948955cbdb9b6a3425f4e9a5fd7db9057d372e762a79a8a5e69ef00005b3480`
- `git diff --check` 退出 0。三个既有生产文件仍为 400 行，恢复模块 300 行，高于 240 行建议值并满足 400 行硬上限。[diff-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/diff-check.out)，SHA-256 `fbb321a7766760e47311846f1071a8680c58fce33663b99146e1cb0735af7fcb` · [diff-scope-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/diff-scope-check.out)，SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` · [line-check.out](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/line-check.out)，SHA-256 `4f911bcd035a27c6e5c63cfd55f00c8815e51b875c15d1a8761da3f55242190e`
- Windows 沙盒拒绝直接运行时创建夹具，测试在隔离启动环境内重跑。复审前已删除 `local-tmp` 及基线源码树。
- 两个诊断目录在内容创建前即遭 Windows 拒绝，删除也被拒绝。自动策略预审拦截了合并的强制删除命令，返回 `blocked by policy`。遗留目录为 `tmpn7_gspz0`、`run/workers/2fc3b6fb57fc434e99b91c06b637d11b/t02-acl-probe-448`。

## 宿主复审

第 1 轮请求 SHA-256 为 `607bcc86644f355f5f04b40e81a98bc9562f0e462e646c9ff36671dd2a57a2eb`。

匹配回执 [review-result-1.json](review-result-1.json) 的 SHA-256 为 `9dfb9da450b1b740d385939964f75f869394b261e64bbee01fe278179e395dbc`。

正式报告 [D-349f462a398b4233a251f54da86706c1.json](../../../reviews/D-349f462a398b4233a251f54da86706c1.json) 的回执声明 SHA-256 为 `e5579b422c51e57b4593a37c7f63cf2ea9dc9cbdd64d5858e08c223d5fdf4224`。

无法读取并核验匹配回执所指的正式报告，错误为 `PermissionError`。同轮候选副本也被 Windows 拒绝读取。

propose(continue) 请督导从宿主侧读取本轮报告，按匹配回执核验 SHA-256，并依据正式结论及未关闭项推进提交门。

worker 终态为 `propose_pending`。[terminal.json](../../../run/workers/2fc3b6fb57fc434e99b91c06b637d11b/terminal.json)
