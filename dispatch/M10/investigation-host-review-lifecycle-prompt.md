# HostReview `host review session closed` 生命周期调查

你是只读独立调查员，不修改仓库任何文件、不写 Git、不写账本/注册表/图纸/正式评审报告。动态复现放仓外临时目录。工作目录 F:\codist。

背景：T05 受管自审多次出现 `review-result-1.json` 为 `aborted / E_INTERNAL / host review session closed`，无正式报告；重试后有时成功。最近三次：

- 修复轮 D-d3e72c4bf50c4718942ea4c4f463437d / run 922893512dfe4369b9441f69d214c456，request_sha256 9f781971cdf26b26a03a5835d1ecaea52995b758432234c7ab8f30ac8793c3d3。
- 正式收尾 D-d6c5ccfafaeb4a83bf82e0f7c925a626 / run 4afc2c33cb2c4cc39751c3ddf3d7e5c0 成功，报告 f5f0f87b…。
- 修复轮 D-5edc480c597f4f86a195aaf1336618b3 / run 5b9fc635129d4fc4a24780235895de84，request_sha256 bd510691e7bae1ecf7effbe282d1a74ad0c093fac8827ab9abe8a279b656b953，再次 aborted。

只读检查 `src/codist/review_channel.py` 的 HostReview 启动、app-server/stdin/stdout、会话/线程生命周期、轮次 claim、取消与异常路径；检查 `src/codist/supervisor_bundle.py` 的 hook/wrap_execute 与 HostReview 交互；检查对应 `dispatch/DRW-0059/T05/review-runs/**`、`run/workers/**/channel-*/stdout.log/stderr.log`、`run/channel-probes.jsonl` 与正式成功/失败回执。当前 DSH GUI 为 http://127.0.0.1:60610，不重启服务、不新建替代服务器。

必须回答：

1. `host review session closed` 的精确抛出点、上游条件与生命周期时序；是模型/额度、app-server 线程卸载、stdin 关闭、轮次 claim、宿主进程退出、sandbox/ACL，还是 orchestrator 取消。
2. 为什么同一请求重试有时成功；是否与等待时长、worker 退出、app-server `thread_unload_delay_secs=0`、冷恢复或 round claim 有关。给证据，不猜。
3. 这是已知可恢复瞬断、宿主缺陷、codist 缺陷，还是 orchestrator 使用方式问题？是否有 P0/P1 安全风险（误放行、重复评审、报告/回执错绑）。
4. 在当前只允许 T05 五文件、不得改 review_channel.py/worker.py 的约束下，是否存在安全的宿主编排规避方案（例如请求转发时机、等待/取消顺序、受管重试边界）？若必须改生产代码，明确归属任务和最小方案，但不要实施。
5. 给 go/no-go 与推荐下一步：能否再派一次正式收尾，还是必须先修生命周期。禁止无依据建议无限重试。

只输出调查正文，不写任何文件；保持 plan/sandbox 只读。
