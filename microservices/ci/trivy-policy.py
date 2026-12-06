"""Summarize image findings and block fixable HIGH/CRITICAL vulnerabilities."""
import collections
import json
from pathlib import Path
import sys

directory = Path(sys.argv[1])
failed = False
lines = ['Trivy image vulnerability scan',
         'Policy: block HIGH/CRITICAL vulnerabilities with an available fixed version.',
         'Unfixed and lower-severity findings remain in the reports; they are not remediated.', '']
for service in ('vote', 'result', 'worker'):
    path = directory / f'trivy-{service}.json'
    if not path.exists():
        lines.append(f'{service}: ERROR - scan report is missing')
        failed = True
        continue
    try:
        report = json.loads(path.read_text())
        if not report.get('ArtifactName') or not isinstance(report.get('Results'), list):
            raise ValueError('Incomplete Trivy report')
        findings = [v for result in report.get('Results', []) for v in result.get('Vulnerabilities', [])]
    except (ValueError, OSError):
        lines.append(f'{service}: ERROR - scan report is invalid')
        failed = True
        continue
    counts = collections.Counter(v.get('Severity', 'UNKNOWN') for v in findings)
    blocked = [v for v in findings if v.get('Severity') in ('HIGH', 'CRITICAL') and v.get('FixedVersion')]
    lines.append(f'{service}: severity counts={dict(counts)}, blocking findings={len(blocked)}')
    for finding in blocked:
        lines.append('  {VulnerabilityID} {PkgName} {InstalledVersion} -> {FixedVersion} ({Severity})'.format(**finding))
    if report.get('Metadata', {}).get('OS', {}).get('EOSL'):
        lines.append('  BLOCKED: operating system is end-of-support')
        failed = True
    failed = failed or bool(blocked)
text = '\n'.join(lines) + '\n'
(directory / 'trivy-summary.txt').write_text(text)
print(text, end='')
raise SystemExit(1 if failed else 0)
