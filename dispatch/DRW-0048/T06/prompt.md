# DRW-0048/T06（repair）：M9 契约夹具补落盘声明文件

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班只做 **T06**（`kind: repair`）。

## 背景（我实测到的真回归）

`tests.test_worker_contract` 现在 **182 例里有 12 个 error**：

```
test_m9_all_16_tasks_fit_l1_and_prepare_cleanly (drawing='DRW-0027', task='T03')
codist.worker_prompt.WorkerError: write-set-margin: src/codist/drawing_relations.py:
  declared modified source file is missing
```

原因：该夹具把真图纸拷进 `tempfile.TemporaryDirectory()` 根，但**没有把图纸声明的 `modified` 文件落盘**；T05 起 `write-set-margin` 把「声明的 modified 源文件缺失」判红，于是 12 个子例报错。真仓库里这些文件都在——**这是夹具不完整，不是产品缺陷**。

## 唯一任务

改 `tests/test_worker_contract.py`，让 `test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 在 temp 根里把**图纸声明的写集路径落盘**（`modified` 与 `created` 都可以，内容空即可），使预检的写集门看到"文件存在、0 行"。

- **不许**改判据、不许把「缺失 modified」重新当 0 行、不许删/弱化任何断言、不许 skip；
- 只在该测试构建 temp 根的地方补一段落盘（建议放在 prepare 之前，用 `path.parent.mkdir(parents=True, exist_ok=True)` + `write_text("")`）；
- 若落盘后还有子例因为别的缺失失败，按同样方式补齐（仍然是夹具侧的补齐，不是放宽判据）。

## 完成判据

```bat
<py> -X utf8 -m unittest tests.test_worker_contract -v      # 182 例全绿（0 error / 0 failure）
<py> -X utf8 -m unittest tests.test_m10_preflight -v         # 28/28
<py> -X utf8 -m unittest tests.test_worker_entry -v          # 27/27
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- tests/test_worker_contract.py
```

## 硬规矩

- 只写 `tests/test_worker_contract.py`（+ `draft.md`/`run/`）；不 Git、不碰其它文件与配置。
- 写 `dispatch/DRW-0048/T06/draft.md`（`STATUS: draft`），写清「哪个夹具、补了哪些声明路径、为什么不是放宽判据」；不写 `report.md`，写完即 idle。
- 若真发现产品缺陷（例如某图纸声明的文件在真仓库也不存在），写 `blocked.md` 说明，不要动判据。
