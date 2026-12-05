import json

from codist.channel_adapter import ExecResult


def confirm_discipline(root):
    target = root / "arch" / "discipline.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({
        "schema": "codist/discipline@1", "confirmed": True,
        "confirmed_by": "supervisor", "confirmed_at": "2026-11-24T00:00:00+08:00",
        "capability_ref": "test-confirmation", "rules": ["M1", *(f"R{index}" for index in range(1, 23))],
        "note": "offline fixture",
    }), encoding="utf-8")


def configure_readonly(root, *, declared=True, argv=None, model=None):
    source = json.loads((root / "reviewers.json").read_text(encoding="utf-8"))
    target = root / ".codist" / "agents.json"
    target.parent.mkdir(exist_ok=True)
    config = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
    groups = []
    for item in source["channels"]:
        group = {key: item[key] for key in ("provider", "model", "effort", "priority", "timeout_s")}
        group["channel"] = {"fixture": "fake"}.get(item["kind"], item["kind"])
        if declared:
            group["read_only"] = True
        if argv is not None:
            group["argv"] = argv
        groups.append(group)
    if model:
        groups[0]["model"] = model
    target.write_text(json.dumps({**config, "review": groups}), encoding="utf-8")


def baseline_answer():
    return {"lenses": {
        "biz": {"coverage": [{"req": "REQ-12", "ac": "AC-18", "evidence": "example.py:1: exported value is 1",
                              "assertion": "not-applicable", "reason": "no changed test or callable"}]},
        "break": {"diff": "reviewed the full patch", "callers": "no callers of the module constant",
                  "boundaries": {key: {"status": "not-applicable", "evidence": "constant assignment only"}
                                 for key in ("concurrency", "exceptions", "resources")}},
        "arch": {"evidence": "no layer edge or rule violation in the patch"},
    }, "findings": []}


class FakeAdapter:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []
        self.answer_paths = []

    def execute(self, group, request):
        self.calls.append((group, request))
        path = request.log_dir / "lens-answer.json"
        if self.answer is not None:
            path.write_text(self.answer if isinstance(self.answer, str) else json.dumps(self.answer), encoding="utf-8")
            self.answer_paths.append(path)
        return ExecResult(ok=True, terminal="succeeded", exit_code=0)
