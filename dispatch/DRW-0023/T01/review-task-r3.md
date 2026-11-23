# DRW-0023 rev2 / T01 第二次独立只读复审

沿用 `dispatch/DRW-0023/T01/review-task-r1.md` 合同和 JSON 输出格式。只读，不跑测试，不修改文件。复审 `src/codist/agents_config.py`、`src/codist/config.py`、`src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_agents_config.py`。新增模块和测试仍未跟踪，须直接读。

重点复核 `dispatch/DRW-0023/T01/review-r2.json` 五条：多种可识别或不透明凭据从公开标识投影固定遮蔽；POSIX 发布后也复核目录身份、Windows 名称在租约期间不可换位；旧 code 复用在实际传输前预检，不改有效旧布局、格式或探针协议；当前项目发现排除全局路径，写入口拒两层共址；旧 worker 读取错误保留结构化系统故障。POSIX 承诺绑定写入目录对象、不跟随替代目录，并在检测到换位时拒绝成功，不承诺回滚被无协作者移动的原目录对象。核对其它 P0/P1/P2，并保留 T02/T04/T07 界线。

最终只输出 JSON：`{"verdict":"pass|fail","counts":{"p0":0,"p1":0,"p2":0,"p3":0},"findings":[]}`。
