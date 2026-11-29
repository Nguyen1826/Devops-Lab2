"""Provision/rotate demo DB secrets locally without printing their values.

Run from WSL or Windows with Docker available. Existing DB volumes are preserved.
Rebuild/redeploy result and worker immediately afterwards to use the new secret.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import secrets
import subprocess


def run(command, data=None):
    result = subprocess.run(command, input=data, text=True, capture_output=True)
    if result.returncode:
        # Never echo stdin/stderr: a server may include a rejected Secret object.
        raise RuntimeError('Database configuration operation failed; secret values suppressed')
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rotate', action='store_true', help='Replace an existing local password')
    args = parser.parse_args()
    microservices = Path(__file__).resolve().parents[1]
    env_file = microservices / 'example-voting-app/.env'
    original = env_file.read_text() if env_file.exists() else ''
    match = re.search(r'^POSTGRES_PASSWORD=(.*)$', original, flags=re.M)
    password = match.group(1).strip() if match and not args.rotate else ''
    if not password:
        password = secrets.token_hex(32)
    line = f'POSTGRES_PASSWORD={password}'
    updated = re.sub(r'^POSTGRES_PASSWORD=.*$', lambda _: line, original, flags=re.M) if match else original.rstrip() + '\n' + line + '\n'
    descriptor = os.open(env_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        stream.write(updated.lstrip('\n'))
    os.chmod(env_file, 0o600)

    # SQL is supplied through stdin, never a process argument or shell command.
    sql = "SET standard_conforming_strings = on;\nALTER ROLE postgres WITH PASSWORD '" + password.replace("'", "''") + "';\n"
    compose = ['docker', 'compose', '-f', str(microservices / 'example-voting-app/docker-compose.yml')]
    if run(compose + ['ps', '--status', 'running', '-q', 'db']):
        run(compose + ['exec', '-T', 'db', 'psql', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1'], sql)
        print('Existing Compose database password updated; data preserved.')

    kubectl = ['docker', 'compose', '-f', str(microservices / 'ci/compose.yaml'),
               'exec', '-T', '-e', 'KUBECONFIG=/var/jenkins_home/.kube/nt548', 'jenkins', 'kubectl']
    namespace = 'nt548-voting'
    if not run(kubectl + ['get', 'namespace', namespace, '--ignore-not-found', '-o', 'name']):
        run(kubectl + ['create', 'namespace', namespace])
    if run(kubectl + ['-n', namespace, 'get', 'deployment', 'db', '--ignore-not-found', '-o', 'name']):
        run(kubectl + ['-n', namespace, 'exec', '-i', 'deployment/db', '--',
                       'psql', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1'], sql)
        print('Existing Kubernetes database password updated; PVC preserved.')
    secret = {'apiVersion': 'v1', 'kind': 'Secret',
              'metadata': {'name': 'voting-db', 'namespace': namespace},
              'type': 'Opaque',
              'data': {'POSTGRES_PASSWORD': base64.b64encode(password.encode()).decode()}}
    run(kubectl + ['apply', '-f', '-'], json.dumps(secret))
    print('Ignored local .env and Kubernetes Secret configured; values not displayed.')
    print('Rebuild/redeploy Compose result/worker and the Kubernetes application now.')


if __name__ == '__main__':
    main()
