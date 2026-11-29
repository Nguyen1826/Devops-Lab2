"""Choose a Ready pod, excluding old pods that are terminating."""
import json
import sys

pods = json.load(sys.stdin)['items']
ready = [p for p in pods if not p['metadata'].get('deletionTimestamp')
         and p.get('status', {}).get('phase') == 'Running'
         and any(c['type'] == 'Ready' and c['status'] == 'True'
                 for c in p.get('status', {}).get('conditions', []))]
if not ready:
    raise SystemExit('No non-terminating Ready pod matches the selected build')
print(sorted(ready, key=lambda p: p['metadata']['creationTimestamp'])[-1]['metadata']['name'])
