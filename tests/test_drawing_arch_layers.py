from __future__ import annotations

import unittest

from codist.drawing_arch import check_wiring


DELIVERABLE_PATH = "/tasks/0/deliverables/0/consumes/0"
DOMAIN_TO_SERVICE = "domain 不得依赖 service：违反 may_depend_on / must_not_depend_on / forbidden_edges"
SERVICE_TO_DOMAIN = "service 不得依赖 domain：违反 may_depend_on / must_not_depend_on / forbidden_edges"


def _block(owner: str | None = "domain", target: str = "service#run") -> dict:
    return {
        "architecture": {
            "layers": [
                {"id": "domain", "may_depend_on": [], "must_not_depend_on": []},
                {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": []},
            ],
            "modules": [
                {"id": "domain", "layer": "domain", "path_prefix": "src/codist/domain_api.py"},
                {"id": "service", "layer": "service", "path_prefix": "src/codist/service_cli.py"},
            ],
            "forbidden_edges": [],
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": [{
            "deliverables": [{
                "infrastructure": {"owner": owner},
                "consumes": [{"kind": "symbol", "ref": target}],
            }],
        }],
    }


def _edge(source: str, target: str) -> dict:
    return {
        "from": source,
        "to": target,
        "e2e": {"cmd": "ok", "expect_exit": 0},
        "negative": {"cmd": "reject", "expect_exit": 2},
    }


def _entrypoint(invoke: str) -> dict:
    return {
        "id": "EP-01",
        "kind": "cli",
        "invoke": invoke,
        "e2e": {"cmd": invoke, "expect_exit": 0},
        "consumes": [{"kind": "symbol", "ref": "domain#read"}],
    }


def _findings(block: dict) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_wiring(block, findings)
    return findings


def _violation(path: str, message: str) -> dict[str, str]:
    return {"code": "E_LAYER_VIOLATION", "severity": "block", "path": path, "message": message}


class DrawingArchLayersTest(unittest.TestCase):
    def test_domain_deliverable_cannot_consume_service_artifact(self) -> None:
        self.assertEqual(_findings(_block()), [_violation(DELIVERABLE_PATH, DOMAIN_TO_SERVICE)])

    def test_service_deliverable_may_consume_domain_artifact(self) -> None:
        self.assertEqual(_findings(_block("service", "domain#read")), [])

    def test_consumes_normalizes_ref_like_artifact_closure(self) -> None:
        block = _block(target=" \tservice#run \n")
        self.assertEqual(_findings(block), [_violation(DELIVERABLE_PATH, DOMAIN_TO_SERVICE)])

    def test_layer_check_skips_unresolvable_endpoint(self) -> None:
        for owner, kind, target in (
            ("domain", "entrypoint", "entrypoint:EP-01"),
            ("domain", "symbol", "missing#run"),
            ("missing", "symbol", "service#run"),
            (None, "symbol", "service#run"),
            ("domain", "module", "service"),
            ("domain", "symbol", "service#"),
            ("domain", "symbol", "service##run"),
            ("domain", "symbol", "service# run"),
            ("domain", "symbol", "service#run task"),
        ):
            with self.subTest(owner=owner, target=target):
                block = _block(owner, target)
                block["tasks"][0]["deliverables"][0]["consumes"][0]["kind"] = kind
                self.assertEqual(_findings(block), [])

    def test_consumes_check_does_not_change_wiring_findings(self) -> None:
        block = _block()
        block["tasks"][0]["declarations"] = {"authority_of": ["domain#read", "service#run"]}
        block["architecture"]["wiring"] = [
            _edge("domain#read", "service#run"),
            _edge("service#run", "domain#read"),
        ]
        self.assertEqual(_findings(block), [
            _violation("/architecture/wiring/0/to", DOMAIN_TO_SERVICE),
            _violation(DELIVERABLE_PATH, DOMAIN_TO_SERVICE),
        ])

    def test_entrypoint_consumes_module_endpoint_is_checked(self) -> None:
        block = _block("service", "domain#read")
        architecture = block["architecture"]
        architecture["entrypoints"] = [_entrypoint("{python} -m codist.service_cli")]
        self.assertEqual(_findings(block), [])
        architecture["forbidden_edges"] = [{"from": "service", "to": "domain"}]
        block["tasks"] = []
        self.assertEqual(_findings(block), [
            _violation("/architecture/entrypoints/0/consumes/0", SERVICE_TO_DOMAIN),
        ])

    def test_entrypoint_without_a_declared_module_is_skipped(self) -> None:
        block = _block("service", "domain#read")
        architecture = block["architecture"]
        architecture["entrypoints"] = [_entrypoint("{python} -m codist.external_cli")]
        architecture["forbidden_edges"] = [{"from": "service", "to": "domain"}]
        block["tasks"][0]["deliverables"] = []
        block["tasks"][0]["declarations"] = {"authority_of": ["service#run"]}
        architecture["wiring"] = [_edge("entrypoint:EP-01", "service#run")]
        self.assertEqual(_findings(block), [])

    def test_entrypoint_submodule_requires_a_directory_declaration(self) -> None:
        block = _block("service", "domain#read")
        architecture = block["architecture"]
        architecture["entrypoints"] = [_entrypoint("{python} -m codist.service_cli.extra")]
        architecture["forbidden_edges"] = [{"from": "service", "to": "domain"}]
        block["tasks"] = []
        self.assertEqual(_findings(block), [])
        architecture["modules"][1]["path_prefix"] = "src/codist/service_cli"
        self.assertEqual(_findings(block), [
            _violation("/architecture/entrypoints/0/consumes/0", SERVICE_TO_DOMAIN),
        ])
        for module_name in ("codist.service_cli.", "codist.service_cli..extra"):
            with self.subTest(module_name=module_name):
                architecture["entrypoints"] = [_entrypoint(f"{{python}} -m {module_name}")]
                self.assertEqual(_findings(block), [])

    def test_layer_findings_preserve_original_consumes_indices(self) -> None:
        block = _block()
        deliverable = block["tasks"][0]["deliverables"][0]
        deliverable["consumes"].insert(0, None)
        entrypoint = _entrypoint("{python} -m codist.domain_api")
        entrypoint["consumes"] = [None, {"kind": "symbol", "ref": "service#run"}]
        block["architecture"]["entrypoints"] = [entrypoint]
        self.assertEqual(_findings(block), [
            _violation("/tasks/0/deliverables/0/consumes/1", DOMAIN_TO_SERVICE),
            _violation("/architecture/entrypoints/0/consumes/1", DOMAIN_TO_SERVICE),
        ])

    def test_consumes_respects_must_not_depend_on_even_when_allowed(self) -> None:
        block = _block("service", "domain#read")
        block["architecture"]["layers"][1]["must_not_depend_on"] = ["domain"]
        self.assertEqual(_findings(block), [_violation(DELIVERABLE_PATH, SERVICE_TO_DOMAIN)])

    def test_consumes_respects_both_forbidden_edge_forms(self) -> None:
        for source, target in (("service", "domain"), ("service_cli", "domain_api")):
            with self.subTest(source=source, target=target):
                block = _block("service_cli", "domain_api#read")
                architecture = block["architecture"]
                architecture["modules"][0]["id"] = "domain_api"
                architecture["modules"][1]["id"] = "service_cli"
                architecture["forbidden_edges"] = [{"from": source, "to": target}]
                self.assertEqual(_findings(block), [_violation(DELIVERABLE_PATH, SERVICE_TO_DOMAIN)])
