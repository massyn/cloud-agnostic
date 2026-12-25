# Errors

Every backend raises the same errors, so the app never has to catch a vendor SDK's exceptions. Where a
vendor error caused the failure, it is kept as the cause (`__cause__`) for debugging.

| Error | Raised when |
|---|---|
| `NotFoundError` | The file, bucket or secret does not exist. A bucket passed with `bucket=` that is not there counts. |
| `AccessDeniedError` | The credentials or IAM policy do not allow the call, the credentials are missing or expired, or the local passphrase is wrong. |
| `InvalidNameError` | A file, bucket or secret name is not allowed. Also a `ValueError`. |
| `InvalidValueError` | A secret value is empty, longer than 4096 bytes, or contains `{{`. Also a `ValueError`. |
| `ConfigError` | A setting is missing, empty, has no scheme, names an unknown backend or an unsupported ARN, or needs an extra that is not installed. |
| `SilverliningError` | Any other failure, such as a network or service error. Every error above is based on it. |

```python
import silverlining

try:
    password = cloud.secrets.get("db-password")
except silverlining.NotFoundError:
    password = None
```

Catch `SilverliningError` to handle every silverlining failure in one place.

## What is not an error

- Deleting a file or secret that does not exist.
- Listing a folder with nothing in it. It returns an empty list.

## Errors that are not wrapped

Wrong types raise the standard `TypeError`, such as passing a string to `storage.write()`. These are
programming mistakes, so they are not wrapped.

## ConfigError messages

`ConfigError` messages say how to fix the setting. Common ones:

- `has no scheme`: the setting is missing `://`. Use `s3://`, `ssm://`, and so on, or `file://` for local disk.
- `ARN settings are not supported`: pass a URL, such as `s3://bucket`, not an ARN.
- `needs boto3`: install the AWS extra with `pip install "silverlining[aws]"`.
- `needs a passphrase`: set `SILVERLINING_SECRETS_KEY` for a `file://` secrets setting.
- `No AWS region is set`: set `AWS_REGION`.
- `Storage is not set` or `Secrets are not set`: set the matching variable, or pass the argument to `connect()`.
