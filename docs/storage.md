# Storage

Storage reads, writes, lists and deletes files as bytes.

```python
cloud.storage.write("2026/assets.parquet", data)                   # default bucket
cloud.storage.write("june.parquet", data, bucket="acme-reports")   # another bucket
cloud.storage.read("2026/assets.parquet")                          # returns bytes
cloud.storage.list("2026/")                                        # sorted list of names
cloud.storage.delete("2026/assets.parquet")
```

## Calls

| Call | What it does |
|---|---|
| `write(name, data, bucket=None)` | Writes `data` to `name`, replacing anything already there. `data` must be `bytes`, `bytearray` or `memoryview`. |
| `read(name, bucket=None)` | Returns the file's bytes. Raises `NotFoundError` if there is no such file. |
| `list(prefix="", bucket=None)` | Returns every name that starts with `prefix`, sorted. Covers sub-folders too. |
| `delete(name, bucket=None)` | Removes the file. Deleting a file that is not there is not an error. |

Names are relative paths separated by `/`, such as `2026/june.csv`. Names come back from `list()` exactly
as they went in.

## Name rules

The same rules apply on every backend, so a name that works on local disk works on AWS.

- At most 1024 bytes of UTF-8.
- No control characters, and none of `< > : " | ? * \`.
- No part that is empty, `.` or `..`, or that ends with `.` or a space.
- No part that is a Windows device name, such as `con`, `nul` or `lpt1`, with or without an extension.
- No part that ends with `.silverlining-tmp`, which is used for local writes in progress.

A bad name raises `InvalidNameError`. A name that is not a string raises `TypeError`.

Keep names distinct when they differ only by case. Windows and macOS treat `Report.csv` and `report.csv`
as one file on local disk, but S3 treats them as two.

On local disk a name cannot be both a file and a folder. Writing `folder` when `folder/x` exists, or
`file/x` when `file` exists, raises a `SilverliningError`.

## Buckets

The default bucket comes from the setting. Every call takes `bucket=` to use another one. The value is a
plain bucket name, not a path or URL: lowercase letters, digits, `.`, `_` and `-`, starting with a letter
or digit.

- **silverlining never creates a bucket.** An explicit `bucket=` must already exist, on AWS and on local
  disk. If it does not, the call raises `NotFoundError`.
- **On AWS**, the default is `s3://bucket` or `s3://bucket/folder`. The folder applies only to the
  default bucket. `bucket="other"` writes to the root of that bucket.
- **On local disk**, a bucket is a folder beside the default one. With `file://./data`, `bucket="archive"`
  is `./archive`.

Never take `bucket=` from user input. Any caller who can choose a bucket can reach every bucket the
credentials allow.

## Behaviour to know about

- **Local writes are atomic.** The new content is written to a temporary file and then moved into place,
  so a reader sees the old file or the new one, never part of one. Local reads wait briefly if Windows
  has the file open.
- **Local deletes clear empty folders**, so their names can be used for files again.
- **There is no locking between writes.** Two writes to the same name leave whichever finished last.
- **S3 has no folders.** A "folder" is a name prefix. Console folder markers are left out of `list()`.
- **`read()` returns `bytes`**, and `write()` accepts `bytes`, `bytearray` or `memoryview`. Any other
  type raises `TypeError`.

## IAM for S3

The role or user needs these actions. Replace the bucket name with yours, and add a pair of statements for
each extra bucket used with `bucket=`.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::acme-raw/*"
    },
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::acme-raw"
    }
  ]
}
```

`s3:ListBucket` is needed even for read-only apps. Without it, S3 answers a missing file with "access
denied", so `read()` raises `AccessDeniedError` instead of `NotFoundError`.

A read-only app needs only `s3:GetObject` and `s3:ListBucket`.

If the bucket uses a customer-managed KMS key, the role also needs `kms:Encrypt` and `kms:Decrypt` on that
key.
