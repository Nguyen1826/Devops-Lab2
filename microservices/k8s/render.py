"""Render local Kubernetes resources using the current pipeline image tag."""
import json
import sys

tag = sys.argv[1]
secret_version = sys.argv[2] if len(sys.argv) > 2 else 'initial'
namespace = 'nt548-voting'
items = [
    {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': namespace}},
    {'apiVersion': 'v1', 'kind': 'PersistentVolumeClaim',
     'metadata': {'name': 'db-data', 'namespace': namespace},
     'spec': {'accessModes': ['ReadWriteOnce'], 'resources': {'requests': {'storage': '1Gi'}}}},
]
for name, image, port in [
    ('db', 'postgres:15-alpine', 5432), ('redis', 'redis:7-alpine', 6379),
    ('vote', f'nt548/vote:{tag}', 80), ('result', f'nt548/result:{tag}', 4000),
    ('worker', f'nt548/worker:{tag}', None),
]:
    container = {
        'name': name, 'image': image, 'imagePullPolicy': 'IfNotPresent',
        'resources': {'requests': {'cpu': '100m', 'memory': '128Mi'},
                      'limits': {'cpu': '1', 'memory': '512Mi'}},
    }
    if port:
        container['ports'] = [{'containerPort': port}]
        probe = {'tcpSocket': {'port': port}, 'periodSeconds': 5}
        if name in ('vote', 'result'):
            probe = {'httpGet': {'path': '/', 'port': port}, 'periodSeconds': 5}
        container['readinessProbe'] = probe
    pod = {'containers': [container]}
    labels = {'app': name}
    if name in ('vote', 'result', 'worker'):
        labels['nt548-build'] = tag
    if name in ('db', 'result', 'worker'):
        container['env'] = [{'name': 'POSTGRES_PASSWORD', 'valueFrom': {
            'secretKeyRef': {'name': 'voting-db', 'key': 'POSTGRES_PASSWORD'}}}]
    if name == 'db':
        container['env'] += [
            {'name': 'POSTGRES_USER', 'value': 'postgres'},
            {'name': 'PGDATA', 'value': '/var/lib/postgresql/data/pgdata'},
        ]
        container['volumeMounts'] = [{'name': 'data', 'mountPath': '/var/lib/postgresql/data'}]
        pod['volumes'] = [{'name': 'data', 'persistentVolumeClaim': {'claimName': 'db-data'}}]
    items.append({
        'apiVersion': 'apps/v1', 'kind': 'Deployment',
        'metadata': {'name': name, 'namespace': namespace},
        'spec': {'replicas': 1, 'revisionHistoryLimit': 2,
                 'selector': {'matchLabels': {'app': name}},
                 'template': {'metadata': {'labels': labels,
                              'annotations': {'nt548/database-secret-version': secret_version}}, 'spec': pod}},
    })
    if port:
        service_port = {'port': 80 if name == 'result' else port, 'targetPort': port}
        if name in ('vote', 'result'):
            service_port['nodePort'] = 31000 if name == 'vote' else 31001
        items.append({
            'apiVersion': 'v1', 'kind': 'Service',
            'metadata': {'name': name, 'namespace': namespace},
            'spec': {'selector': labels, 'ports': [service_port],
                     'type': 'NodePort' if name in ('vote', 'result') else 'ClusterIP'},
        })
print(json.dumps({'apiVersion': 'v1', 'kind': 'List', 'items': items}, indent=2))
