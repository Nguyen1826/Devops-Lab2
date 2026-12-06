import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

POLICY = Path(__file__).resolve().parents[1] / 'trivy-policy.py'


class SecurityGateTests(unittest.TestCase):
    def evaluate(self, finding=None, invalid=False, eosl=False):
        with tempfile.TemporaryDirectory() as directory:
            for service in ('vote', 'result', 'worker'):
                report = {'ArtifactName': f'nt548/{service}:test',
                          'Metadata': {'OS': {'EOSL': eosl}},
                          'Results': [{'Vulnerabilities': [finding] if finding else []}]}
                text = '{invalid' if invalid else json.dumps(report)
                Path(directory, f'trivy-{service}.json').write_text(text)
            return subprocess.run([sys.executable, str(POLICY), directory],
                                  capture_output=True, text=True)

    def test_fixable_high_blocks_deployment(self):
        result = self.evaluate({'VulnerabilityID': 'TEST-1', 'PkgName': 'example',
                                'InstalledVersion': '1', 'FixedVersion': '2', 'Severity': 'HIGH'})
        self.assertEqual(result.returncode, 1)
        self.assertIn('blocking findings=1', result.stdout)

    def test_unfixed_high_is_reported_but_does_not_block(self):
        result = self.evaluate({'VulnerabilityID': 'TEST-2', 'PkgName': 'example',
                                'InstalledVersion': '1', 'FixedVersion': '', 'Severity': 'HIGH'})
        self.assertEqual(result.returncode, 0)
        self.assertIn("'HIGH': 1", result.stdout)

    def test_invalid_reports_fail_closed(self):
        self.assertEqual(self.evaluate(invalid=True).returncode, 1)

    def test_unsupported_os_blocks_deployment(self):
        self.assertEqual(self.evaluate(eosl=True).returncode, 1)


if __name__ == '__main__':
    unittest.main()
