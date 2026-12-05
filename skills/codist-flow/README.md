# codist-flow 插件（v0.3.0）

这份 `SKILL.md` 与 `plugin.json` 是 run3 冷启动实验用的插件源，与 `<沙箱>/codist_test/plugins/codist`
里安装的那份**逐字相同**（tree hash 见该沙箱 `run/00-freeze.txt` 的 `plugin_tree_sha256`）。

- 与 v0.2.0 的差别：验收支持 `cases`（正反两例各一条 case）；注册前必须有评审记录（占位=债务）；
  签名默认 agent、operator 必须带授权来源、改内容用 `--resign`；图纸声明要求（交付物必须被
  `created` 覆盖、AC 只被一个任务整条认领、证据命令用 `{python} -m`）。
- 派工与图纸终审**不在**本版范围内（见 `docs/TODO.md`「开工许可与图纸评审」一节）。