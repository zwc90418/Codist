{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:49",
      "evidence": "只有空 argv 使用六子命令 parser。对合法的 `check-config --json`，实际入口另建子 parser；`doctor._command_problem` 截获的是这个子 parser，却传入完整 argv，导致 `check-config` 被当作多余参数，误报 SKILL_DRIFT。C-18 只验证能截获 parser，没有覆盖这个用法。",
      "fix": "让 `run()` 用同一个顶层 parser 解析完整 argv，再把解析结果交给 `check-config`。保留空 argv 和未实现子命令的拒绝行为，并增加断言：doctor 校验 `check-config --json` 不报漂移。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:57",
      "evidence": "`check-config --root` 缺少参数值时，argparse 只向 stderr 输出 usage 和普通错误文本；捕获 SystemExit 后直接返回 2。退出码正确，但没有结构化错误码，不符合图纸 W-01 对非法参数的要求。",
      "fix": "将参数解析失败统一映射为带错误码和参数位置的 stderr 诊断，保留退出码 2；用缺少 `--root` 值的用例断言 stdout 为空、stderr 含错误码且工作区不变。"
    }
  ],
  "summary": "只读复核发现 2 项 P2，未运行测试。空 argv、未知子命令和已知未实现子命令均返回 2；有效配置下 `check-config --json` 返回 0 并输出 JSON，这四条路径均未见工作区写入。其余 r3 合同核对无差异：agents_config.py 为 400 行、净增 0；config.py 只透传；五个码与文档一致；PRE_T1_* 未改；C-01 红因是 AssertionError。冻结治理基线未计入 findings。"
}