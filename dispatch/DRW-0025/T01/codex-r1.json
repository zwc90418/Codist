{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P1",
      "path": "src/codist/supervisor.py:51",
      "evidence": "未传 --root 时，check-config 把当前目录直接当作项目根；config read 则从当前目录向上查找项目标记。在仓库子目录执行时，check-config 会漏读仓库根的 .codist/agents.json，却仍返回 ok=true。项目层即使含非法配置，也可能被误报为通过。",
      "fix": "让两个 CLI 共用项目根解析规则，而不只是共用 agents_config.resolve。增加从项目子目录调用的用例：合法项目覆盖应得到与 config read 相同的视图和 digest，非法项目覆盖应被拒绝。"
    },
    {
      "severity": "P2",
      "path": "tests/test_supervisor_budget.py:226",
      "evidence": "C-05 对 self.root 拍快照，但调用 supervisor.main([\"bogus\"]) 前既未切换到 self.root，也未传入该路径。若未知子命令误写当前工作目录，前后快照仍会相等。此外，snapshot 只包含文件，新增空目录也不会被发现。当前实现确实提前拒绝；问题是该门禁不能证明所声称的“不写工作区”。",
      "fix": "在临时项目内切换 cwd 后调用未知子命令，并比较该目录的文件及目录条目；保留退出码、stderr 和空 stdout 的断言。"
    },
    {
      "severity": "P2",
      "path": "tests/test_supervisor_budget.py:133",
      "evidence": "old_digest 是用改后实现现场计算的，第 145 行又用同一实现比较。若以后误把默认 supervisor 视图无条件加入 digest，缺段配置的历史摘要会全部改变，但这两次结果仍相等，第 143 行与显式非默认段的不等断言也仍能通过。当前 diff 保留了旧摘要输入，测试却没有锁住这项兼容承诺。",
      "fix": "为确定性的无 supervisor 旧配置固定一个改前 digest，先断言缺段结果与该值逐字相等，再单独断言显式空段和非默认段会改变摘要。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_config.py:10",
      "evidence": "预算轴另行硬编码了四种 worker_type，而 agents_config.py:21 从 worker_config._TYPE_MAP 派生派工轴。当前四项相符，但测试也只与硬编码集合比较；派工类型增删或改名时，配置校验与实际派工可以不一致而不触发这项测试。",
      "fix": "从同一领域常量派生派工类型和预算允许键，并在接缝测试中直接比较生效预算的非 default 键与 agents_config.WORKER_TYPES。"
    }
  ],
  "summary": "建议修正后复审，首要问题是 check-config 可能核验错项目。其余核对项中，整数校验排除了 bool 和非正数，未知键及非法 on_breaker 被拒绝；空对象可继承默认值，预算按键合并，项目 null 可清除全局派工上限。agents_config.py 为 398 行（净减 2），config.py 为 106 行且只新增视图透传。五个码的 group/fix/owner 逐字一致，冻结基线未动。强制测试名与短名委托符合裁定；C-01 为真实配置接缝的 AssertionError，C-03 检查目标配置的字节及 mtime，C-05 实际比较码表与文档。列入可读清单的七份输出哈希均与 gates.log 一致；02 失败记录和文件保留，02b 成功另记。未运行测试，未写文件、Git 或账本。"
}