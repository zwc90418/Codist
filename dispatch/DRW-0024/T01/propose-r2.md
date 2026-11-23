`propose(repair)`：DRW-0024/T01 已激活，但五个现有用例仍要求用裸文件成功发起代码评审或通过验收。这与 REQ-159 的「清单是唯一受审对象」冲突；保留裸文件回退不能解决。

请督导在 T01 的修改声明中补列 `tests/test_worker_contract.py:284`、`tests/test_agents_config.py:124`、`tests/test_review_channel.py:509`，授权迁移夹具后重新派工。原有验收命令和断言保留。

五个基线用例通过，架构检查 0 error。仅更新了 `dispatch/DRW-0024/T01/report.md:1`；未修改源码、Git 或账本。C-01 至 C-03 未运行，AC-185/c1、c2 均未交付。

STATUS: propose