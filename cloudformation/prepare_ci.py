"""Generate Taskcat and deploy parameters from CodeBuild environment variables."""

import ipaddress
import json
import os
from pathlib import Path

import yaml


def main():
    cidr = str(ipaddress.IPv4Network(os.environ['ALLOWED_SSH_CIDR'], strict=True))
    if not cidr.endswith('/32'):
        raise ValueError('ALLOWED_SSH_CIDR must identify one public IPv4 address (/32)')
    role = os.environ['LAMBDA_ROLE_ARN']
    if not role.startswith('arn:aws:iam::') or ':role/' not in role:
        raise ValueError('LAMBDA_ROLE_ARN must be an existing IAM role ARN')
    parameters = {
        'ProjectName': 'nt548-lab2-cfn',
        'AllowedSshCidr': cidr,
        'KeyName': os.environ.get('KEY_NAME', 'nt548-lab01-key'),
        'ExistingLambdaRoleArn': role,
        'AvailabilityZone': 'us-east-1a',
    }
    config = {
        'project': {
            'name': 'nt548-lab2-test',
            'regions': ['us-east-1'],
            's3_bucket': os.environ['ARTIFACT_BUCKET'],
            's3_regional_buckets': False,
            's3_object_acl': 'bucket-owner-full-control',
        },
        'tests': {
            'infrastructure': {
                'template': 'cloudformation/template.yaml',
                'parameters': dict(parameters, ProjectName='nt548-lab2-test'),
            }
        },
    }
    Path('.taskcat.yml').write_text(yaml.safe_dump(config), encoding='utf-8')
    Path('cloudformation/parameters.json').write_text(
        json.dumps({'Parameters': parameters}, indent=2) + '\n', encoding='utf-8'
    )


if __name__ == '__main__':
    main()
