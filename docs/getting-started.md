# Getting started on local disk

This runs silverlining with no cloud account. Storage is a folder and secrets are an encrypted file.

## 1. Install

```bash
pip install silverlining
```

## 2. Set the settings

Storage goes in a folder called `data`, and secrets go in `secrets.enc`, both relative to the folder
you run the app from. The secrets file needs a passphrase.

Bash:

```bash
export SILVERLINING_STORAGE="file://./data"
export SILVERLINING_SECRETS="file://./secrets.enc"
export SILVERLINING_SECRETS_KEY="a-long-random-passphrase"
```

PowerShell:

```powershell
$env:SILVERLINING_STORAGE = "file://./data"
$env:SILVERLINING_SECRETS = "file://./secrets.enc"
$env:SILVERLINING_SECRETS_KEY = "a-long-random-passphrase"
```

Keep the passphrase out of your code and out of version control. It is all that protects a copy of the
secrets file, and losing it means the secrets cannot be read again.

## 3. Use it

```python
import silverlining

cloud = silverlining.connect()

cloud.storage.write("reports/june.txt", b"June report")
print(cloud.storage.read("reports/june.txt"))
print(cloud.storage.list("reports/"))

cloud.secrets.set("db-password", "example-value")
print(cloud.secrets.get("db-password"))
```

`connect()` with no arguments reads the two settings from step 2. The app's code does not change when
it moves to AWS: only the settings do.

## 4. Keep local data out of git

Add these to `.gitignore`:

```
data/
*.enc
*.enc.lock
```

The secrets file is encrypted, but a copy of it plus a weak passphrase can be attacked offline, so do
not commit it.

## 5. Run the example

The repository includes a complete example that writes, reads and deletes through both services, in a
temporary folder:

```bash
python examples/local.py
```

It prints `All checks passed` when it works.

## Using Docker

Mount a volume and point the storage setting at a folder below the mount, for example:

```
SILVERLINING_STORAGE=file:///data/default
SILVERLINING_SECRETS=file:///data/secrets.enc
```

A bucket is a folder beside the default one, so `bucket="archive"` is `/data/archive`. Such a bucket must
already exist; silverlining does not create it. Create it in the image or on the volume first.

## Next

- [Storage](storage.md) for every storage call and the bucket option.
- [Secrets](secrets.md) for the file, SSM and Secrets Manager backends.
- [Testing](testing.md) for running the test suite and the AWS check.
