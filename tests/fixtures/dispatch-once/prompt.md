# 派工夹具提示词

这是 `tests/fixtures/dispatch-once` 的离线提示词，只用于 AC-14 的入口 e2e：
`codist.flow dispatch --once --root tests/fixtures/dispatch-once` 会对它算 sha256
并写进 `dispatch.requested.payload.prompt`。没有任何真实 agent 被启动。
