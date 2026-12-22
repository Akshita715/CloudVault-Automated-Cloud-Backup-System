# Demo and verification

## Live demonstration

1. Open CloudVault in offline mode using Run_Project.bat.
2. Choose sample_files and click Backup Now.
3. Open the generated offline_cloud folder and observe the unique ZIP name.
4. Select the backup in the history table and restore it.
5. Compare the restored files against the original two synthetic files.
6. Set a short automation interval and Start Auto Backup. Stop it once new history entries appear.
7. In real S3 mode, select your private bucket and repeat the test. The S3 console shows the new object under college-backups.

No real user data, AWS access keys, account-specific screenshot, or private bucket identifier is included in this repository.

## Verified results

| Check | Result |
|---|---|
| Offline GUI initialization | Passed on Windows |
| Manual offline backup | Two synthetic files compressed |
| Offline restore | Restored bytes matched source files |
| Recurring offline backup | Two additional backups produced, then stopped |
| Automated unit tests | Five tests passed |
| Real AWS S3 object upload | Successful, 333-byte ZIP |
| S3 history | Uploaded object appeared with timestamp and size |
| S3 encryption | AES256 (SSE-S3) |
| S3 restore | Both files recovered; source and restore SHA-256 hashes matched |
| S3 GUI initialization | Passed on Windows using an authorized profile |

## Example terminal output (illustrative key)

```text
SUCCESS: {'key': 'college-backups/backup-YYYYMMDDTHHMMSSZ-example.zip', 'files': 2, 'size': 333}
college-backups/backup-YYYYMMDDTHHMMSSZ-example.zip | 333 bytes | UTC timestamp
RESTORED: {'folder': 'restores/restored-backup-example', 'files': 2}
```

The exact key, timestamp and ZIP size vary with the files and execution.

## Explain the project in one minute

CloudVault automates a common cloud computing task: making backups of local files. Python compresses a selected folder into a uniquely named ZIP. Boto3 uploads it to Amazon S3, where backup objects can be listed and downloaded for recovery. The offline mode simulates object storage, so the same application works without internet. A timer enables repeated backups. Restored files are placed in a separate directory to protect the originals.
