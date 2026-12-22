# Architecture and implementation analysis

## System design

CloudVault is a local-first client for cloud object storage. The computer holds the source files and executes Python. Amazon S3 holds remote backup ZIP objects. A separate EC2 instance is unnecessary for this use case because there is no deployed web backend.

| Module | Responsibility |
|---|---|
| app.py | Parse user input, select backend, display backup history and schedule backups |
| backup_core.py | Compress, transfer, list and recover snapshots; validate paths |
| LocalStore | Use a local directory as an offline object-store simulation |
| S3Store | Use Boto3 upload_file, download_file and paginated list_objects_v2 |
| test_backup.py | Verify portable behaviour and exercise the S3 adapter with a fake client |

## Backup process

1. Confirm that the selected input directory exists and is separate from the local backup store.
2. Walk through regular files in the directory. Skip symbolic links.
3. Compress each file to a temporary ZIP, preserving relative paths.
4. Generate a unique key using UTC timestamp and a random suffix.
5. Upload the archive to the selected storage implementation.
6. Return file count, archive size and object key only after success.

## Restore process

1. Select a listed backup key from history.
2. Download its ZIP to a temporary folder.
3. Check member paths against traversal and symbolic-link risks before extraction.
4. Create a new restore directory; refuse to replace an existing restore.
5. Extract each file; remove the incomplete restore directory if extraction fails.

## Why two backends?

Offline development and demonstration do not require AWS access. S3 mode demonstrates real API-based backup, object storage, IAM authentication and encryption at rest. Reusing a common interface reduces the need to duplicate logic.

## Security controls

- AWS credentials stay with the SDK credential provider, not hardcoded Python.
- A private S3 bucket with server-side encryption is recommended.
- The provided IAM example restricts access to the selected bucket and college-backups prefix.
- The optional BACKUP_EXPECTED_ACCOUNT environment variable lets the program verify the authenticated AWS account before creating an S3 client.
- Unique names preserve older snapshots. Restore does not overwrite originals or follow symbolic links.
- Offline ZIPs are compressed but not encrypted by the application; a local disk failure can affect both source and local backup.

## Trade-offs and next steps

| Decision | Benefit | Limitation |
|---|---|---|
| Full ZIP snapshot | Easy to implement and recover | Copies unchanged files repeatedly |
| Timestamped unique keys | Easy history and version identification | Storage grows until managed |
| Synchronous GUI | Small, understandable source code | Large transfers can temporarily block UI |
| Local process scheduling | Works without additional infrastructure | PC must remain on, with valid AWS credentials for S3 |
| No EC2 | Avoids complexity and standing compute costs | App is not remotely hosted |

Possible future extensions include incremental backups, an explicit checksum manifest, background transfer worker, retention policies and a web backend hosted on EC2. These are future options, not claims about the current implementation.
