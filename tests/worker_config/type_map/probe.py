import unittest


class TypeMapProbe(unittest.TestCase):
    def test_unknown_type_rejected(self):
        try:
            from codist.worker_config import WorkerConfigError, type_map
        except ModuleNotFoundError as exc:
            if exc.name != "codist.worker_config":
                raise
            self.fail("worker_config#type_map is missing; cannot reject an unknown worker_type")

        with self.assertRaises(WorkerConfigError) as error:
            type_map("unregistered")
        self.assertEqual(error.exception.code, "E_WORKER_TYPE_UNKNOWN")
