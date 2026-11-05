"""REQ-94 / AC-113：层集合由 ARCH 自己声明（未声明层即拒；扩展层要有定义与反例）。

判据只读**声明集合**：``arch_model`` / ``arch_layers`` 不再拿全局六层常量当门
（``arch_model.LAYERS`` 只是 codist 自己的声明，历史块兜底用）。
"""

from __future__ import annotations

import unittest
from unittest import mock

from codist import arch_layers, arch_model

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


def block_with_layers(layers, modules=None):
    block = support.arch_block()
    block["layers"] = layers
    if modules is not None:
        block["modules"] = modules
    return block


class DeclaredLayersTest(unittest.TestCase):
    def test_codist_six_layers_pass(self) -> None:
        block = support.arch_block()
        self.assertEqual(arch_layers.check(block), [])
        self.assertEqual(arch_model.check(block), [])

    def test_module_in_undeclared_layer_is_rejected(self) -> None:
        block = support.arch_block()
        block["modules"] = [{"id": "ui_shell", "component": "core", "layer": "ui"}]
        found = codes(arch_layers.check(block))
        self.assertIn("E_ARCH_LAYER_UNKNOWN", found)
        self.assertIn("E_ARCH_LAYER_UNKNOWN", codes(arch_model.check(block)))

    def test_extension_layer_needs_definition_rejects_and_role(self) -> None:
        extra = {"id": "ui", "role": "delivery", "definition": "界面层",
                 "depends_on": ["domain"], "rejects": ["领域规则不放在界面层"]}
        layers = support.arch_block()["layers"] + [extra]
        block = block_with_layers(layers, modules=[
            {"id": "core_rule", "component": "core", "layer": "domain"},
            {"id": "ui_shell", "component": "core", "layer": "ui"},
        ])
        self.assertEqual(arch_layers.check(block), [])

        broken = dict(extra)
        del broken["rejects"]
        block = block_with_layers(support.arch_block()["layers"] + [broken])
        self.assertIn("E_ARCH_LAYER_DEFINITION", codes(arch_layers.check(block)))

        broken = dict(extra, rejects=[])
        block = block_with_layers(support.arch_block()["layers"] + [broken])
        self.assertIn("E_ARCH_LAYER_DEFINITION", codes(arch_layers.check(block)))

        no_definition = {key: value for key, value in extra.items() if key != "definition"}
        block = block_with_layers(support.arch_block()["layers"] + [no_definition])
        self.assertIn("E_ARCH_LAYER_DEFINITION", codes(arch_layers.check(block)))

    def test_missing_domain_or_delivery_role_is_rejected(self) -> None:
        layers = [layer for layer in support.arch_block()["layers"]
                  if layer["role"] not in ("domain", "delivery")]
        block = block_with_layers(layers, modules=[])
        found = [item["code"] for item in arch_layers.check(block)]
        self.assertEqual(found.count("E_ARCH_LAYER_ROLE"), 2)

    def test_bad_role_is_rejected(self) -> None:
        layers = [dict(layer) for layer in support.arch_block()["layers"]]
        layers[0]["role"] = "core"
        self.assertIn("E_ARCH_LAYER_ROLE", codes(arch_layers.check(block_with_layers(layers))))

    def test_depends_on_must_point_at_declared_layers(self) -> None:
        layers = [dict(layer) for layer in support.arch_block()["layers"]]
        layers[0]["depends_on"] = ["nowhere"]
        self.assertIn("E_ARCH_LAYER_DEFINITION", codes(arch_layers.check(block_with_layers(layers))))

    def test_legacy_arch2_layers_are_read_only_compatible(self) -> None:
        # ``@2`` 只有 layers[].id：按历史六层闭集判，不追加 definition/rejects。
        block = support.arch_block(schema="codist/arch@2")
        block["layers"] = [{"id": "domain"}, {"id": "cli"}]
        block["modules"] = [{"id": "core_rule", "component": "core", "layer": "domain"}]
        self.assertEqual(arch_layers.check(block), [])
        block["layers"] = [{"id": "domain"}, {"id": "nope"}]
        self.assertIn("E_ARCH_LAYER_UNKNOWN", codes(arch_layers.check(block)))


class DeclaredLayersMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code(self) -> None:
        block = support.arch_block()
        block["modules"] = [{"id": "ui_shell", "component": "core", "layer": "ui"}]
        self.assertIn("E_ARCH_LAYER_UNKNOWN", codes(arch_layers.check(block)))
        with mock.patch.object(arch_layers, "_check_modules",
                               lambda _block, _declared: []):
            self.assertNotIn("E_ARCH_LAYER_UNKNOWN", codes(arch_layers.check(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
