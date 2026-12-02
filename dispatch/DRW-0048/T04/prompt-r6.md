# DRW-0048/T04 · run6（收尾）：把两个适配器夹具补成 env-capable，恢复 11/11

图纸已升 **rev6**（`task.activated` 1364 / `drawing.activated` 1365）：`tests/test_channel_adapter.py` 已进 T04 写集（交付物 D-06），**授权你改它**。

## 唯一任务

`tests/test_channel_adapter.py` 现有**两个**夹具的 runner 不接受 `env`，而 run5 之后 live probe 的合同是「runner 不支持 `env` → 启动前拒绝」，于是原套件 **9/11**。

改法（只许这样改）：
- 给这两个夹具的 runner **补 `env=None` 关键字参数**（并把它透传给被测代码需要的路径）；
- **保留原断言强度**：不许删用例、不许 `skip`、不许把「应成功」改成「应失败」、不许放宽错误码断言；
- 不引入新的 sleep/重试；不改 `_ENV` 相关的生产判据（`channel_adapter.py` 本轮不要动，除非修完仍红且原因确实是实现 bug——那就写清原因）。

## 完成判据（全跑，输出落 `run/r6-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_channel_adapter -v      # 必须 11/11 OK
<py> -X utf8 -m unittest tests.test_m10_preflight -v        # 必须 26/26 OK
<py> -X utf8 -m unittest tests.test_worker_entry -v         # 必须 27/27 OK
<py> -X utf8 -m codist.doctor --preflight worker --json     # 允许仍红 write-set-margin
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py src/codist/worker.py src/codist/channel_adapter.py src/codist/process_tree.py tests/test_m10_preflight.py tests/test_channel_adapter.py
```

## 回执

覆盖写 `dispatch/DRW-0048/T04/draft.md`（`STATUS: draft`），包含：
- 改了两个夹具的哪两个方法、签名怎么补、为什么断言强度不变；
- 四条套件的实测行（数字要跟上面判据一致）；
- 写集原始输出；
- 实仓预检现状（只写红的是哪几项、为什么属存量）。

不写 `report.md`，不建 Goal，写完即 idle。
