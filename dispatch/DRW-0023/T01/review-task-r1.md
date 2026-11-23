# DRW-0023 rev2 / T01 独立只读自评审

审查工作区四个交付（新增未跟踪文件需直接读，不要只看 `git diff`）：`src/codist/agents_config.py`、`src/codist/config.py`、`src/codist/review.py`、`tests/test_agents_config.py`。只读，不跑测试套件、不修改文件，不审其他并行工作。

合同见 `drawings/DRW-0023.md` T01、`prd/PRD-0001.md` REQ-167/AC-193，以及 `dispatch/DRW-0023/T01/prompt.md` 末尾 rev2 督导裁定。T01 的 c3 只在调通道前读取上限并拒绝 N+1；终态/封存与派发 ID 消费分别归 T04/T07，不要把它们判为 T01 遗漏。真实新通道装配归 T02。核对 c2 真返回业务拒绝、未写配置，旧布局只读，收据/摘要不绑定密钥或本机路径，六个用例不读真实主目录。复查有效层继承、写边界、离线接缝、既有评审入口与架构棘轮。按适用 R1–R22 给严重度、位置、事实与修复建议。

将最终结果写为一个 JSON 对象（无 Markdown）：`{"verdict":"pass|fail","counts":{"p0":0,"p1":0,"p2":0,"p3":0},"findings":[]}`。有 P0/P1/P2 则 `fail`，不要把未运行测试声明为已执行。
