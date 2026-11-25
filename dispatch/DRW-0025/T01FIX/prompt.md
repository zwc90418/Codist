<!-- preflight: task=DRW-0025/T01 drawing=DRW-0025 stage=build write=tests/test_t12fix2_write_isolation.py,tests/test_agents_config.py,tests/closure_copy_support.py -->
# M9A-FIXTURE：修两条“环境泄漏”造成的红（只改测试，不碰生产门禁）

你是本仓施工 worker。本轮只做两件事，都是**测试夹具**问题，**不许改 `src/` 一个字节**，
**不许改 `prd/` `arch/` `drawings/` `ledger/` `reviews/`**，**不写 Git**。

## 背景（可自行复核）

1. `tests/test_t12fix2_write_isolation.py` 的 `MilestoneCheckOnCopyTest` 在 `%TEMP%` 副本上跑
   `closure check --milestone M6`，本意是测“M6 写命令在隔离副本里执行、不往副本账本写 `prd.resigned`”。
   现在它红，唯一原因是**副本里混进了属于未收口里程碑 M9 的在建模块**
   （`src/codist/supervisor.py`、`src/codist/supervisor_config.py`；ARCH rev34 里两者 `status == "planned"`），
   `closure` 于是报 `E_ARCH_MODULE_UNMAPPED`。这是**夹具保真度**问题，不是门禁该让步。
2. `tests/test_agents_config.py::test_config_cli_resolves_current_to_project_root_from_other_cwd`
   现在也红：它假设“全局配置不存在”，而本机已经有真的 `~/.codist/agents.json`（运维配置，**不要删它**）。
   测试必须自己隔离 `CODIST_HOME` 到临时目录，不能依赖开发机的 home。

## 要做的事

### A. 副本收口夹具（`tests/test_t12fix2_write_isolation.py`）

1. 抽一个共享 helper（放 `tests/closure_copy_support.py`，若已有同名/等价 helper 就复用，不要重复造）：
   在**副本根**上，找出并删除「模块文件」，判据必须是**推导的**，不许硬编码文件名：
   - 读副本里**最新已注册** ARCH 机器块的 `modules[]`，取 `status == "planned"` 的模块；
   - 读副本账本，取**没有 `milestone.closed`** 的里程碑（即未收口）；
   - 由 ARCH 的 `target_state`/模块归属判断该模块是否属于未收口里程碑（按仓库现有的归属口径实现，
     在报告里写清你用了哪个字段）；
   - 删除副本里 `src/codist/<module>.py` 这类**该模块对应的文件**（对应关系按 ARCH/仓库既有映射，
     不要用"前缀猜测"兜底）。
2. helper 返回被剔除的清单；测试里**断言并打印**这份清单（剔了哪些、为什么剔），
   并且断言「被剔除的模块全部属于未收口里程碑」——让"今天剔 2 个"和"明年剔 20 个"都看得见。
3. `MilestoneCheckOnCopyTest` 原有的硬断言**一条都不许动**：`code == 0`、`gaps == []`、
   `prd.resigned` 零新增、`C-04/C-07/C-08 isolated=True`。
4. 加一条**反向证明**（同文件新增一个测试方法）：不过滤的副本上，`closure` 仍然报
   `E_ARCH_MODULE_UNMAPPED`。这条是"生产门禁没被妥协"的唯一机器证据，必须存在。
5. 如果有**别的副本型收口测试**（如 `ClosureConfirmIsolationTest`、`DrawingCheckFullStageTest`）
   也踩同一个坑，一并改用同一 helper；但**只改真需要的**，不要顺手重构。

### B. 全局配置隔离（`tests/test_agents_config.py`）

把 `test_config_cli_resolves_current_to_project_root_from_other_cwd` 改成：在临时目录里
把 `CODIST_HOME` 指到该临时目录（或等价手段），让"无全局配置"这条分支可复现；
**断言原样保留**（仍是 exit 2 + 空输出）。不许把断言放宽成"退出码非 0 即可"。

## 验收（命令 + 退出码 + 原始输出，落 `dispatch/DRW-0025/T01FIX/run/NN-<slug>.out`）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_t12fix2_write_isolation            # 必须 OK
py -X utf8 -m unittest tests.test_agents_config                      # 必须 OK
py -X utf8 -m unittest discover -s tests -t .                        # 必须 0 失败（约 22 分钟，跑一次就够）
```

## 硬规矩

1. 只改上面 `write=` 里列的三个文件；要动别的，先写 `blocked.md` + `PROPOSE: repair` 并停手。
2. 不许为了变绿删用例、删断言、放宽比较、加 `skip`、把 helper 写成"抓不到就返回空"的恒真逻辑。
3. 不许碰 `~/.codist/agents.json`（那是真实运维配置），只能在自己的测试里临时改 `CODIST_HOME`。
4. 报告 `dispatch/DRW-0025/T01FIX/report.md`，首行 `STATUS: done`；写清：helper 的判据、剔除了哪些、
   反向证明在哪、全量套件 `Ran N tests` 与失败数、以及"没碰 src/prd/arch/drawings/ledger/reviews/Git"。
