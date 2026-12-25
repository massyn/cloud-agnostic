# silverlining

One set of calls for the cloud services a running app talks to, so it can move between platforms.

This is an early release, with storage and secrets on local disk and AWS. Google Cloud, Azure,
notifications, email, queues and AI are planned.

Documentation: https://massyn.github.io/silverlining/

## Install

```bash
pip install silverlining          # local disk
pip install "silverlining[aws]"   # and AWS
```

## Use

```python
import silverlining

cloud = silverlining.connect(storage="s3://acme-raw", secrets="ssm:///app/")

cloud.storage.write("2026/assets.csv", b"id,name\n")               # default bucket
cloud.storage.write("june.csv", b"total\n", bucket="acme-reports")  # another bucket
data = cloud.storage.read("2026/assets.csv")
names = cloud.storage.list("2026/")
cloud.storage.delete("2026/assets.csv")

cloud.secrets.set("db-password", "value")
password = cloud.secrets.get("db-password")
cloud.secrets.delete("db-password")
```

[`examples/local.py`](examples/local.py) is a complete example that runs with no cloud account.

## Settings

Leave the arguments off and `connect()` reads the environment, so moving an app to another platform
needs no code change.

| Variable | Local disk | AWS |
|---|---|---|
| `SILVERLINING_STORAGE` | `file://./data` | `s3://bucket` or `s3://bucket/folder` |
| `SILVERLINING_SECRETS` | `file://./secrets.enc` | `ssm:///app/` or `secretsmanager:///app/` |

- **Local secrets** are kept in an encrypted file, for development and demos. Set
  `SILVERLINING_SECRETS_KEY` to the passphrase.
- **AWS** credentials and region come from the usual AWS settings, such as an IAM role or
  `AWS_REGION`.
- **Secret names** are up to 127 lowercase letters, digits and hyphens, so they work on every platform.
- **Secret values** are 1 to 4,096 bytes with no `{{`.
- **File names** cannot hold control characters or `< > : " | ? * \`, end a part with a dot or space,
  or use a Windows device name such as `NUL`.
- **Secrets Manager** keeps a deleted secret for 30 days. It reads as not found, and setting it again
  restores it. The role needs `secretsmanager:GetSecretValue`, `PutSecretValue`, `CreateSecret`,
  `DeleteSecret`, `DescribeSecret` and `RestoreSecret`.
- **Buckets:** `bucket=` takes a plain name. A folder in the default setting does not apply to another
  bucket. It must already exist. On local disk a bucket is a folder beside the default one. Never
  take `bucket=` from user input.

## Errors

Every backend raises the same errors: `NotFoundError`, `AccessDeniedError`, `InvalidNameError`,
`InvalidValueError` and `ConfigError`, all based on `SilverliningError`. The cloud SDK's own error is
kept as the cause.

Deleting a file or secret that does not exist is not an error.

## Developing

```bash
git config core.hooksPath .githooks  # once per clone: rejects AI attribution in commits
pip install -e ".[test]"
pytest                    # every backend, with AWS faked
python examples/local.py  # local disk
python examples/aws.py    # real AWS
```

`examples/aws.py` uses your own AWS sign-in, and reads the region and test bucket from `.env` (see
[`.env.example`](.env.example)).

[`etc/aws-test-stack.yaml`](etc/aws-test-stack.yaml) creates the test bucket and the role GitHub
Actions assumes through OIDC:

```bash
aws cloudformation deploy --template-file etc/aws-test-stack.yaml --stack-name silverlining-test --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name silverlining-test --query "Stacks[0].Outputs"
```

Save the outputs as the GitHub Actions secrets `AWS_ROLE_ARN`, `AWS_REGION` and
`SILVERLINING_TEST_BUCKET`. Add `--parameter-overrides CreateOidcProvider=false` if the account
already has a GitHub OIDC provider.

## Releasing

Every push to `main` publishes to PyPI with the next patch number, once the tests, the real AWS check
and `examples/local.py` have passed. For a minor or major release, raise `version` in
`pyproject.toml` above the published one. The workflow sets `__version__` to match when it builds.

## Licence

[MIT](LICENSE)
