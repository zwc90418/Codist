{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:27",
      "evidence": "顶层 parser 沿用 argparse 默认的长选项缩写。`run --he` 会把未登记的 `--he` 当作 `--help`，在未实现子命令的拒绝分支之前退出 0；`check-config --he` 同样会跳过配置校验并返回成功。两者均未按 W-01 对非法参数报 `E_FIELD_OUT_OF_RANGE`。",
      "fix": "构造 `_Parser` 时设置 `allow_abbrev=False`。补充负例，断言 `check-config --he` 退 2、stdout 为空且 stderr 含 `E_FIELD_OUT_OF_RANGE`；保留合法 `--help` 和 doctor 截获用例。"
    },
    {
      "severity": "P2",
      "path": "src/codist/codes.py:266",
      "evidence": "`E_SUPERVISOR_BUDGET_ACTION` 的 fix 写着「kill 不得绕过失联宽限与 timeout_s 兜底」，`docs/DRAWING-CODES.md:619` 也照录了这句话。但 `drawings/DRW-0025.md:1731` 明确要求人工 `--action kill` 即刻回收进程树；宽限与 `timeout_s` 只约束无人响应时的自动回收。当前提示会让操作员误以为手动终止也必须等待。",
      "fix": "同步更正码表与 §9.9：人工 `kill` 立即回收；`extend` 必须带正整数 `--extra-seconds`；只有无人响应的自动回收才须同时满足失联宽限和 `timeout_s`。"
    }
  ],
  "summary": "收口前需修正两处：CLI 对未登记缩写误报成功，预算错误码的修复提示与人工终止合同相反。其余指定项未见偏差：agents_config.py 为 400 行、净增 0；能力基线仅新增 4 条 REQ-172 认领，原 459 条未改，合计 463 条，摘要复算一致；5 个错误码在 EDIT_CANDIDATE 中有序且无重复。已核对既有红绿收据，未运行测试套件，未写文件、Git 或账本。"
}