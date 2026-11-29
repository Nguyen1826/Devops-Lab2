"""Run inside a vote pod to exercise HTTP and submit a synthetic vote."""
import sys
import json
import urllib.parse
import urllib.request

if sys.argv[1] == '--scores':
    # Verify result can authenticate to PostgreSQL and emit real live scores.
    endpoint = 'http://result/socket.io/?EIO=4&transport=polling'
    with urllib.request.urlopen(endpoint, timeout=15) as response:
        handshake = response.read().decode()
    session = json.loads(handshake[1:])['sid']
    endpoint += '&sid=' + urllib.parse.quote(session)

    def send(packet):
        request = urllib.request.Request(endpoint, data=packet.encode(),
                                         headers={'Content-Type': 'text/plain'}, method='POST')
        with urllib.request.urlopen(request, timeout=15) as response:
            response.read()

    send('40')
    found = False
    for attempt in range(10):
        with urllib.request.urlopen(endpoint, timeout=15) as response:
            packets = response.read().decode().split('\x1e')
        for packet in packets:
            if packet == '2':
                send('3')
            if packet.startswith('42'):
                event = json.loads(packet[2:])
                if event[0] == 'scores':
                    scores = json.loads(event[1]) if isinstance(event[1], str) else event[1]
                    if int(scores['a']) > 0 and int(scores['b']) >= 0:
                        found = True
        if found:
            break
    send('1')
    if not found:
        raise RuntimeError('Result did not emit database-backed voting scores')
    print('Result Socket.IO scores passed: database authentication and live results work.')
    sys.exit(0)

voter = sys.argv[1]
for service in ('vote', 'result'):
    with urllib.request.urlopen(f'http://{service}/', timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f'{service} HTTP status {response.status}')
request = urllib.request.Request(
    'http://vote/', data=urllib.parse.urlencode({'vote': 'a'}).encode(),
    headers={'Cookie': f'voter_id={voter}'}, method='POST',
)
with urllib.request.urlopen(request, timeout=15) as response:
    if response.status != 200:
        raise RuntimeError('Voting failed')
print(f'HTTP endpoints and vote submission passed for {voter}')
