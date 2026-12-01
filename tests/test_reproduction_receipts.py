"""Real receipt IO and deliberate collision faults; no model/data jobs."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from analysis import c09_reproduce, c10_reproduce


class ReproductionReceiptTests(unittest.TestCase):
    modules = (c09_reproduce, c10_reproduce)

    def test_private_default_and_optional_fresh_public_receipt(self):
        for module in self.modules:
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as private, tempfile.TemporaryDirectory(dir=module.ROOT/'analysis/experiments') as public:
                payload = {'kind': 'synthetic IO fixture, not forecast evidence'}
                output = Path(private)/'private'; output.mkdir()
                module.save_result(output, payload)
                self.assertEqual(json.loads((output/'reproduction.json').read_text()), payload)
                self.assertEqual(list(Path(public).iterdir()), [])
                other = Path(private)/'other'; other.mkdir()
                receipt = Path(public)/'fresh.json'
                module.save_result(other, payload, receipt)
                self.assertEqual(json.loads(receipt.read_text()), payload)
                self.assertEqual(json.loads((other/'reproduction.json').read_text()), payload)

    def test_completed_public_fault_stops_before_source_or_fit(self):
        for module in self.modules:
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory(dir=module.ROOT/'data') as private, tempfile.TemporaryDirectory(dir=module.ROOT/'analysis/experiments') as public:
                output = Path(private)/'not-created'
                receipt = Path(public)/'complete.json'; receipt.write_text('{"immutable": true}\n')
                before = receipt.read_bytes()
                with patch.object(module.data, 'verify') as source, patch.object(module.model, 'fit') as fit:
                    with self.assertRaises(FileExistsError): module.run(output, receipt=receipt)
                    source.assert_not_called(); fit.assert_not_called()
                self.assertFalse(output.exists())
                self.assertEqual(receipt.read_bytes(), before)
                existing = Path(private)/'existing'; existing.mkdir()
                with self.assertRaises(FileExistsError): module.save_result(existing, {}, receipt)
                self.assertFalse((existing/'reproduction.json').exists())

    def test_private_receipt_refuses_overwrite(self):
        for module in self.modules:
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as private:
                output = Path(private); module.save_result(output, {'immutable': True})
                before = (output/'reproduction.json').read_bytes()
                with self.assertRaises(FileExistsError): module.save_result(output, {})
                self.assertEqual((output/'reproduction.json').read_bytes(), before)

    def test_public_destination_boundary(self):
        for module in self.modules:
            with self.subTest(module=module.__name__):
                with self.assertRaises(module.ContractError): module.receipt_path('/tmp/receipt.json')
                with self.assertRaises(module.ContractError): module.receipt_path(module.ROOT/'analysis/experiments/receipt.txt')


if __name__ == '__main__':
    unittest.main()
