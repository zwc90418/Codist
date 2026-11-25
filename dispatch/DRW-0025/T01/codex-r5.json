{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:61",
      "evidence": "`check-config --help` 正常打印帮助后，argparse 抛出 `SystemExit(0)`；`int(exc.code or 2)` 把 0 改成 2，调用方会把成功查看帮助误判为参数错误。",
      "fix": "保留 argparse 的退出码，例如 `return int(exc.code or 0)`；补断言确认 `check-config --help` 退 0、stdout 有帮助文本、stderr 为空。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:48",
      "evidence": "`supervisor --help` 在调用 `parse_args` 前直接返回 0。doctor 只在 `parse_args` 被调用时截获 parser，因此会把这条合法命令误报为 `SKILL_DRIFT`；`check-config --json` 的零 extras 断言不覆盖这条路径。",
      "fix": "让顶层 `-h` / `--help` 也交给同一个 parser 处理，并确保手工未知子命令检查不会提前拒绝帮助选项；补断言确认 doctor 接受 `supervisor --help`。"
    }
  ],
  "summary": "r4 两条 P2 已修：doctor 截获的顶层 parser 能完整消费 `check-config --json`；缺 `--root` 值时在读取配置前退 2，stdout 为空，stderr 以 `E_FIELD_OUT_OF_RANGE: /args:` 开头。空 argv、未知子命令和已知未实现子命令仍可区分，成功 JSON 与 r3 合同未见回归。结论依据源码及已有回执；未运行测试，八条冻结治理红项未计入。"
}