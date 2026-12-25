# Secrets

Secrets hold short strings such as passwords and API keys. silverlining has three backends, chosen by
the setting.

```python
cloud.secrets.set("db-password", "value")   # create, or replace the value
cloud.secrets.get("db-password")            # returns the string
cloud.secrets.delete("db-password")         # no error if it is already gone
```

## Names and values

A secret name is 1 to 127 lowercase letters, digits and hyphens, such as `db-password`. Capitals,
underscores, dots and slashes are refused on every backend. A bad name raises `InvalidNameError`.

A secret value must be a `str` of 1 to 4096 bytes of UTF-8, and must not contain `{{`, which AWS reserves.
4096 bytes is the smallest limit of any backend, so a value that fits here fits everywhere. A value that
breaks these rules raises `InvalidValueError`. A value that is not a `str` raises `TypeError`.

The path in the setting is joined to the name. `ssm:///app/` with `db-password` reads `/app/db-password`.
A path must start with three slashes, may contain only the name rules above, and cannot contain spaces.
A bad path raises `ConfigError` when `connect()` runs.

Every call is safe to repeat: deleting a secret that is not there is not an error.

## Local file

```
SILVERLINING_SECRETS=file://./secrets.enc
SILVERLINING_SECRETS_KEY=a-long-random-passphrase
```

Secrets are kept in one encrypted file, for development and demos. The file is created on the first
`set()`.

- **The passphrase is the only protection.** Use a long, random one. The key is derived from it with scrypt,
  and the contents are encrypted with Fernet. Anyone with a copy of the file and a weak passphrase can try
  to guess it offline.
- **Keep the file out of git.** Add `*.enc` and `*.enc.lock` to `.gitignore`.
- **Writes take turns.** Each write holds a lock in a `.lock` file beside the secrets file, so two processes
  cannot overwrite each other's changes. The file is replaced whole, so a failed write leaves the old one.
- **The file on POSIX systems is created with mode 600**, so only its owner can read it.
- A missing passphrase raises `ConfigError` when `connect()` runs.
- A wrong passphrase, or a damaged file, raises `AccessDeniedError` on the next read.
- A file written in another format version raises `SilverliningError`.

Do not use the local file for production secrets. Use SSM or Secrets Manager.

## AWS SSM Parameter Store

```
SILVERLINING_SECRETS=ssm:///app/
```

Each secret is a `SecureString` parameter under the path, such as `/app/db-password`.

- `set()` overwrites an existing parameter.
- `get()` decrypts the value.
- silverlining does not choose a KMS key. Parameters use the account's default key for SSM.
- `delete()` on a missing parameter does nothing.

Use this unless your organisation needs Secrets Manager.

## AWS Secrets Manager

```
SILVERLINING_SECRETS=secretsmanager:///app/
```

Each secret is a Secrets Manager secret named under the path, such as `app/db-password`.

- `set()` creates the secret if it does not exist.
- `delete()` schedules the secret for deletion with AWS's default 30-day recovery window. During that time
  `get()` raises `NotFoundError`, and `set()` restores the secret before writing the new value. If that
  write then fails, the restored secret is deleted again, so the old value is not left readable.
- AWS is eventually consistent: a change can take a few seconds to show everywhere. After a restore,
  silverlining waits (up to about 20 seconds) until the secret can be read.
- silverlining does not choose a KMS key. Secrets use the account's default key.

Choose this if your compliance rules call for Secrets Manager. silverlining does not set up automatic
rotation; configure that in AWS.

## Credentials and region

Both AWS backends use the usual AWS settings: an IAM role on the host, `AWS_PROFILE`, or
`AWS_ACCESS_KEY_ID` with `AWS_SECRET_ACCESS_KEY`, and `AWS_REGION`. silverlining does not read or store
credentials itself.

- No usable credentials raise `AccessDeniedError`.
- No region raises `ConfigError`.

## IAM for SSM

Scope the policy to the path the app uses.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["ssm:GetParameter", "ssm:PutParameter", "ssm:DeleteParameter"],
      "Resource": "arn:aws:ssm:eu-west-1:123456789012:parameter/app/*"
    }
  ]
}
```

Replace the region and account. A read-only app needs only `ssm:GetParameter`.

If the account's default SSM key is a customer-managed KMS key, also allow `kms:Decrypt` and `kms:Encrypt`
on that key.

## IAM for Secrets Manager

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:PutSecretValue",
        "secretsmanager:CreateSecret",
        "secretsmanager:DeleteSecret",
        "secretsmanager:DescribeSecret",
        "secretsmanager:RestoreSecret"
      ],
      "Resource": "arn:aws:secretsmanager:eu-west-1:123456789012:secret:app/*"
    }
  ]
}
```

A read-only app needs `secretsmanager:GetSecretValue` and `secretsmanager:DescribeSecret`. `DescribeSecret`
tells a secret waiting for deletion apart from one that is missing. Without it, `get()` raises
`AccessDeniedError` for a secret that is scheduled for deletion, instead of `NotFoundError`.

If the account's default Secrets Manager key is a customer-managed KMS key, also allow `kms:Decrypt` and
`kms:Encrypt` on that key.
