# silverlining

A Python module that lets an app use cloud services without being tied to one cloud. The app says
what it wants (store this file, give me this secret), and silverlining talks to whatever platform it
is running against. Moving from AWS to Google Cloud, Azure or a laptop with Docker should be a
change of settings, not of code.

It started as `massyn/cloud-agnostic`, a single script wrapping boto3 and the Google Storage SDK.

## Scope

Operational services only: the things a running app has to talk to.

| Service | What it is for | AWS | Google | Azure | Non-cloud | Status |
|---|---|---|---|---|---|---|
| Storage | Read, write, list and delete files as bytes | ![S3](https://img.shields.io/badge/S3-brightgreen) | ![Cloud Storage](https://img.shields.io/badge/Cloud%20Storage-lightgrey) | ![Blob Storage](https://img.shields.io/badge/Blob%20Storage-lightgrey) | ![Local disk](https://img.shields.io/badge/Local%20disk-brightgreen) | Local disk and AWS |
| Secrets | Get, set and delete | ![SSM Parameter Store](https://img.shields.io/badge/SSM%20Parameter%20Store-brightgreen) ![Secrets Manager](https://img.shields.io/badge/Secrets%20Manager-brightgreen) | ![Secret Manager](https://img.shields.io/badge/Secret%20Manager-lightgrey) | ![Key Vault](https://img.shields.io/badge/Key%20Vault-lightgrey) | ![Encrypted local file](https://img.shields.io/badge/Encrypted%20local%20file-brightgreen) | Local file and AWS |
| Notifications | Publish a message | ![SNS](https://img.shields.io/badge/SNS-lightgrey) | ![Pub/Sub](https://img.shields.io/badge/Pub%2FSub-lightgrey) | ![Event Grid](https://img.shields.io/badge/Event%20Grid-lightgrey) | ![ntfy.sh](https://img.shields.io/badge/ntfy.sh-lightgrey) | Not built |
| Email | Send an email | ![SES](https://img.shields.io/badge/SES-lightgrey) | ![None of its own](https://img.shields.io/badge/None%20of%20its%20own-lightgrey) | ![Communication Services Email](https://img.shields.io/badge/Communication%20Services%20Email-lightgrey) | ![Mailgun](https://img.shields.io/badge/Mailgun-lightgrey) | Not built |
| Queues | Send and receive messages | ![SQS](https://img.shields.io/badge/SQS-lightgrey) | ![Pub/Sub](https://img.shields.io/badge/Pub%2FSub-lightgrey) | ![Queue Storage](https://img.shields.io/badge/Queue%20Storage-lightgrey) | ![Local disk](https://img.shields.io/badge/Local%20disk-lightgrey) | Not built |
| AI | One call to a model from any platform | ![Bedrock](https://img.shields.io/badge/Bedrock-lightgrey) | ![Vertex AI](https://img.shields.io/badge/Vertex%20AI-lightgrey) | ![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-lightgrey) | ![Not decided](https://img.shields.io/badge/Not%20decided-lightgrey) | Not built |

Green badges are built. Grey ones are not.

ntfy.sh and Mailgun are agreed. The Google and Azure choices for notifications, email, queues and AI,
and local disk for queues, are proposals to confirm when each service is designed.

**Out of scope:** creating infrastructure such as VMs or EC2 instances. Other platforms and services,
such as DigitalOcean and MinIO, are not supported yet.

Storage and secrets come first, for local disk and AWS.

## Principles

- **Simplicity beats complexity.**
- **Uniformity across clouds beats any one cloud's features.** Offer the common denominator: the same
  calls, names and behaviour work on every backend. Where clouds differ, take the strictest rule or
  make them behave alike, even if one cloud's service could do more.
- **Errors raise.** Never return `False` or only log a failure.
- **Vendor SDKs are optional extras**, imported only when used, so nobody installs AWS and Google
  libraries to write a local file.
- **Every service has a non-cloud backend**, so an app runs without a cloud account. ntfy.sh and
  Mailgun still need a network connection, and Mailgun needs its own account.
- **Keep each call small.** Do one thing well. An app with unusual needs can use the vendor SDK.
- **Do not build what the cloud already does.** Secrets live in the cloud's own secrets service
  (SSM Parameter Store, Key Vault, Secret Manager), whose security is already documented and audited.
- **Secrets never go into storage.** The one exception is an encrypted local file for demos on local
  disk.

## Invocation

```python
cloud = silverlining.connect(storage="s3://acme-raw", secrets="ssm:///app/")

cloud.storage.write("2026/assets.parquet", data)                  # default bucket
cloud.storage.write("june.parquet", data, bucket="acme-reports")  # override
password = cloud.secrets.get("db-password")
```

- **One entry point.** `connect()` takes one setting per service. With no arguments it reads
  `SILVERLINING_STORAGE` and `SILVERLINING_SECRETS`.
- **The setting names the backend.** No guessing which cloud the app is on. An unknown or missing
  scheme raises.

  | Cloud | Storage | Secrets |
  |---|---|---|
  | AWS | `s3://bucket` | `ssm:///app/` or `secretsmanager:///app/` |
  | Google | `gs://bucket` | `gsm://project` |
  | Azure | `az://account/container` | `keyvault://vault` |
  | Local | `file://./data` | `file://./secrets.enc` |

- **`arn:` settings are accepted** where a service's entry point is an ARN. They mean AWS. Storage and
  secrets do not take ARNs.
- **Secret names are lowercase letters, digits and hyphens**, up to 127, on every backend. Group secrets with
  the URL's path, or a separate vault or project.
- **A deleted secret reads as not found, and can be set again**, including where the cloud keeps it
  recoverable (Secrets Manager, Key Vault).
- **Delete is safe to repeat.** Deleting a file or secret that is not there is not an error.
- **File names** are refused on every backend if any backend cannot store them unchanged: control
  characters, `< > : " | ? * \`, parts ending in a dot or space, Windows device names, more than 1,024
  bytes. Case is not forced, so existing files stay readable. Some local disks ignore it.
- **Secret values** are 1 to 4,096 bytes with no `{{`, the SSM limits.
- **A bucket named with `bucket=` must exist**, on local disk too.
- **Errors** are `NotFoundError`, `AccessDeniedError`, `InvalidNameError`, `InvalidValueError` and
  `ConfigError`, all based on `SilverliningError`.
- **Local disk must be `file://`.** A plain path raises, so a missing `s3://` cannot write locally.
- **Services are independent.** Secrets on AWS with storage on Azure is valid.
- **Default bucket, overridable.** Every storage call takes `bucket=`, a plain name on the same
  backend as the default. A folder prefix in the default does not apply to another bucket. On local
  disk a bucket is a folder beside the default one. On Azure it is the container.
- **Credentials and region are the cloud SDK's job**, through its usual variables and identity.

## Layout

One folder per service, one file per cloud. A folder is added when its service is built.

```
src/silverlining/
    __init__.py          connect()
    errors.py            errors every backend raises
    urls.py              reads the URL settings
    names.py             name and value rules shared by every backend
    files.py             atomic writes and locking for the local backends
    storage/
        base.py          the calls every storage backend provides
        local.py
        aws.py
        gcp.py
        azure.py
    secrets/
        base.py
        local.py
        aws.py
        gcp.py
        azure.py
```

- **Everything for one service on one cloud lives in one file**, so a GCP secrets bug is in
  `secrets/gcp.py`. Do not split a file by operation without a compelling reason.
- **Behaviour every cloud shares** sits once in that service's `base.py`.
- **Each cloud file turns its SDK's errors into silverlining errors**, so an app never catches
  `botocore` or other vendor exceptions.
- **Tests mirror the layout.** `tests/<service>/test_contract.py` runs against every backend, so a new
  cloud is added to the fixtures in `tests/conftest.py`. What only one cloud does goes in
  `tests/<service>/test_<cloud>.py`.

## Testing

A release needs all three, and the workflow runs them:

- `pytest`, with AWS faked by moto, on Linux and Windows, oldest and newest Python.
- `python examples/aws.py` against real AWS. `etc/aws-test-stack.yaml` makes the bucket and the role
  GitHub assumes through OIDC, so no access key is stored. Change permissions there.
- `python examples/local.py` against the built package.

## Design ideas, not yet agreed

Confirm these before building on them.

- For AI, a library rather than a hosted proxy. Evaluate LiteLLM before writing our own.

## Releasing

Every push to `main` publishes to PyPI through `.github/workflows/workflow.yml` (trusted publishing,
`release` environment) and reports the result to ntfy. A change to `main` is a release, so work on a
branch and open a pull request.

The version takes the next patch number automatically. For a minor or major release, raise `version`
in `pyproject.toml` above the published one.

`.github/scripts/set_version.py` sets the version in the build only, so the number in the repository
can be behind PyPI.

Dependabot pull requests are merged automatically. `main` requires both `build`, so a failing build
cannot be merged, and `auto-merge`, so the merge happens while that job is running and the branch is
deleted.

## Writing

Australian English. No emdashes.
