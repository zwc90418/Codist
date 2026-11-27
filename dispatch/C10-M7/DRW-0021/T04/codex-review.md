**P0**　未发现。

**P1**

- **只读权限未落实到执行进程（AC-169/c2、c4）。** 默认 runner 只设置 `CODIST_RUNNER_READONLY=1`，随后在真实仓库目录启动原命令。五个保护目录的快照只能发现执行结束时仍存在的内容变化。c4 也明确断言，报出 `E_DRY_RUN_WROTE_REPO` 后，新增源码仍留在仓库。判据应同时覆盖写入被拒、仓库保持原样、没有成功回报。[dispatch.py:316](F:/codist/src/codist/dispatch.py:316) · [dry_run.py:191](F:/codist/src/codist/dry_run.py:191) · [test_worker_contract.py:3462](F:/codist/tests/test_worker_contract.py:3462)
- **公开派发入口绕过干跑检查（W-15）。** 直接调用 `once(dry_run=True)` 会跳过激活并执行 runner，但注册时序、前后快照和回报校验都只在外层 `dry_run.run`。因此同一 runner 的写入经 `once` 可返回成功，经 `dry_run.run` 才报错。图纸要求从 `dispatch#once` 进入 `dry_run#run`，两个入口应执行同一套判据。[DRW-0021.md:714](F:/codist/drawings/DRW-0021.md:714) · [dispatch.py:622](F:/codist/src/codist/dispatch.py:622) · [dry_run.py:189](F:/codist/src/codist/dry_run.py:189)
- **已注册版本可以事后补写回报（AC-169/c3）。** 两次检查都用调用方传入的 `at` 比较注册时间。c1 先写入真实的 `drawing.validated`，再传较早的 `at`，仍成功生成文件。c3 只证明相等或更晚的时间值会被拒。验收应同时证明，同版本已注册后，即使传入较早的 `at`，也无法新建或覆盖记录。[dry_run.py:50](F:/codist/src/codist/dry_run.py:50) · [dry_run.py:200](F:/codist/src/codist/dry_run.py:200) · [test_worker_contract.py:3401](F:/codist/tests/test_worker_contract.py:3401)
- **空的任务边界和判据映射可以被接收（AC-169/c5）。** runner 显式返回 `task_boundaries=[]`、`criteria_map=[]` 时会跳过图纸回填，并通过类型检查。对含 T01 的图纸，这会生成只有两个空标题的成功回报。判据应要求回报能对应到实际任务及其 AC。[dry_run.py:108](F:/codist/src/codist/dry_run.py:108) · [dry_run.py:125](F:/codist/src/codist/dry_run.py:125)

**P2**

- **负例错误码与图纸不一致。** W-07、W-15 都指定 `E_CAPABILITY`，c2 实际断言 `E_FIELD_OUT_OF_RANGE`，c4 实际断言用户点名的 `E_DRY_RUN_WROTE_REPO`。现有绿色日志无法证明图纸 §6 的绑码判据。需统一权威口径，或明确能力拒绝码与具体原因码的对应关系。[DRW-0021.md:605](F:/codist/drawings/DRW-0021.md:605) · [DRW-0021.md:725](F:/codist/drawings/DRW-0021.md:725) · [test_worker_contract.py:3424](F:/codist/tests/test_worker_contract.py:3424) · [test_worker_contract.py:3459](F:/codist/tests/test_worker_contract.py:3459)

已核对 `readonly` 默认 `False`，干跑三轴为 `code/drawing/drawing`，常规派发保留三轴与激活检查。未注册图纸的 c5 收据含图纸哈希、`at` 和 `review=not_applicable`。其中 T01 缺口确实由夹具 runner 读取空的 `done_when.evidence` 得出。[dispatch.py:38](F:/codist/src/codist/dispatch.py:38) · [dispatch.py:59](F:/codist/src/codist/dispatch.py:59) · [dispatch.py:653](F:/codist/src/codist/dispatch.py:653) · [dispatch.py:697](F:/codist/src/codist/dispatch.py:697) · [test_worker_contract.py:3370](F:/codist/tests/test_worker_contract.py:3370) · [AC-169-c5.out:10](F:/codist/dispatch/DRW-0021/T04/run/AC-169-c5.out:10)

REVIEW: block