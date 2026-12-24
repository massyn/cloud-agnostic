# silverlining

silverlining gives a Python app one set of calls for the cloud services it uses. The app says what it
wants, such as "store this file" or "give me this secret", and silverlining talks to the platform it
runs on. Moving from AWS to a laptop with Docker is a change of settings, not of code.

## What is built

| Service | Local disk | AWS | Google Cloud | Azure |
|---|---|---|---|---|
| Storage | Built | Built (S3) | Planned | Planned |
| Secrets | Built (encrypted file) | Built (SSM Parameter Store and Secrets Manager) | Planned | Planned |
| Notifications, email, queues, AI | Planned | Planned | Planned | Planned |

Only the built services are in the package today. Anything marked planned does not work yet.

## Install

silverlining needs Python 3.10 or later.

```bash
pip install silverlining          # local disk
pip install "silverlining[aws]"   # and AWS, adds boto3
```

The AWS extra is optional. Install it only if the app uses `s3://`, `ssm://` or `secretsmanager://`.

## Connect

```python
import silverlining

cloud = silverlining.connect(storage="s3://acme-raw", secrets="ssm:///app/")
```

`connect()` takes keyword arguments only. Leave them out and it reads two environment variables instead:

| Variable | Local disk | AWS |
|---|---|---|
| `SILVERLINING_STORAGE` | `file://./data` | `s3://bucket` or `s3://bucket/folder` |
| `SILVERLINING_SECRETS` | `file://./secrets.enc` | `ssm:///app/` or `secretsmanager:///app/` |

A service left out is not an error until the app uses it. Then it raises `ConfigError`. An empty
argument such as `connect(storage="")` is also a `ConfigError`. An empty environment variable counts as
not set.

Next: [Getting started](getting-started.md), [Storage](storage.md), [Secrets](secrets.md),
[Errors](errors.md) and [Testing](testing.md).
