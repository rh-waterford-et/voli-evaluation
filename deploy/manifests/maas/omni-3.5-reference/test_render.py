"""Verify placeholder rendering, adjacent tokens and overwrite protection."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
RENDER = HERE / 'render.py'


class RenderTests(unittest.TestCase):
    def test_adjacent_tokens_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            template = root / 'template.json'
            values = root / 'values.json'
            output = root / 'result.json'
            template.write_text(json.dumps({'path':'/__MODEL____ENDPOINT__'}))
            values.write_text(json.dumps({'MODEL':'model', 'ENDPOINT':'/v1/completions'}))
            command = [sys.executable, str(RENDER), str(template), '--values', str(values), '--output', str(output)]
            first = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(json.loads(output.read_text()), {'path':'/model/v1/completions'})
            second = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(json.loads(output.read_text()), {'path':'/model/v1/completions'})

    def test_missing_value_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            template = root / 'template.json'
            values = root / 'values.json'
            output = root / 'result.json'
            template.write_text(json.dumps({'namespace':'__NAMESPACE__'}))
            values.write_text('{}')
            run = subprocess.run([sys.executable, str(RENDER), str(template), '--values', str(values), '--output', str(output)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
