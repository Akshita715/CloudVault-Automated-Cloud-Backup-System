# CloudVault | Automated Cloud Backup System

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![AWS S3](https://img.shields.io/badge/Amazon%20S3-Object%20Storage-569A31?logo=amazons3&logoColor=white)
![Boto3](https://img.shields.io/badge/Boto3-AWS%20SDK-FF9900)
![Offline](https://img.shields.io/badge/Offline-Mode%20Available-0F766E)

A beginner-friendly **cloud computing project** that automates the backup and recovery of local files. CloudVault compresses a folder into a timestamped ZIP archive, saves it to Amazon S3 or an offline storage folder, maintains backup history, and restores selected backups without overwriting the originals.

## Problem statement

Manual backups are slow, repetitive and easy to forget. CloudVault provides a reusable backup workflow that can run on demand or at a selected interval, with a history of completed backups and a simple restore process.

## Features

| Feature | Description |
| --- | --- |
| Backup | Compress files and subfolders into uniquely named ZIP archives |
| Cloud storage | Upload and download backups using the AWS SDK for Python (Boto3) |
| Offline mode | Run the same workflow on a local folder without AWS or internet |
| History | View backup object names, compressed size and UTC timestamps |
| Restore | Extract a selected backup into a separate directory |
| Automation | Repeat backups at a selected interval or via Windows Task Scheduler |
| Safety | No credentials in source code; rejects unsafe archive paths and duplicate restore folders |

## Architecture

```mermaid
flowchart LR
    A["Source folder on PC"] --> B["Python + zipfile"]
    B --> C["Timestamped ZIP"]
    C --> D{"Storage mode"}
    D -->|Offline| E["Local object-store simulation"]
    D -->|Cloud| F["Boto3 using AWS credentials"]
    F --> G[("Private Amazon S3 bucket")]
    E --> H["Backup history"]
    G --> H
    H --> I["Select backup"]
    I --> J["Download and validate ZIP"]
    J --> K["New restore directory"]
    L["GUI or scheduled CLI"] --> B
```

**Hosting model:** the Python application runs on the local computer. Amazon S3 is the remote object-storage service. EC2 is not required for this architecture; hosting the application in EC2 is a separate deployment option, not a feature implemented here.

## Technology stack

- Python 3.10+
- Tkinter for the desktop interface
- Boto3 for S3 communication
- ZIP files for compressed full snapshots
- Windows Task Scheduler or a repeating command for automation
- Python unittest for verification

## Quick start

### Offline mode (recommended for the first run)

```bash
git clone https://github.com/Akshita715/CloudVault-Automated-Cloud-Backup-System.git
cd CloudVault-Automated-Cloud-Backup-System
python app.py
```

On Windows, double-click **Run_Project.bat** instead if preferred.

1. Keep storage mode set to **local** and choose the provided sample_files folder.
2. Click **Backup Now**. A ZIP is created in offline_cloud.
3. Select the resulting history entry and click **Restore Selected**.
4. Verify the recovered files inside restores.
5. Start the automatic backup timer to create multiple snapshots, then click **Stop**.

The offline mode requires only Python with Tkinter. No cloud credentials or internet connection are needed.

### Amazon S3 mode

```bash
python -m pip install -r requirements.txt
python app.py
```

Use an existing authorized AWS CLI profile. Create a private general-purpose S3 bucket in your chosen region, keep public access blocked, and leave server-side encryption enabled. Select **s3** in the GUI and enter your own bucket name and region.

**Run_Cloud_Mode.bat** opens the S3 interface on Windows. The repository deliberately contains no real AWS account IDs, bucket names, passwords, access keys, tokens or backup archives. A sample least-privilege IAM policy is included in iam-policy-example.json; edit its placeholder for your own bucket.

Detailed AWS configuration, credential-provider setup and Windows scheduling: [Setup guide](docs/setup.md).

### CLI and automatic backup

```bash
python app.py backup sample_files
python app.py history
python app.py restore "BACKUP_KEY_FROM_HISTORY" restores
python app.py schedule sample_files --minutes 5
```

For S3, add backend options before the command:

```bash
python app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 backup sample_files
python app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 history
```

The scheduler runs while the program is open. To stop recurring terminal backups, press Ctrl+C. For daily Windows backups, use Task Scheduler as described in the setup guide. AWS storage and transfer can incur charges depending on your plan; use small synthetic files for testing.

## Repository structure

```text
CloudVault/
|-- app.py                   # GUI, CLI and repeating scheduler
|-- backup_core.py           # Backup, object storage adapters, history, restore
|-- requirements.txt         # Boto3 dependency for S3 mode
|-- test_backup.py           # Unit and integration-style offline tests
|-- iam-policy-example.json  # Template for scoped S3 access
|-- Run_Project.bat          # Windows offline launcher
|-- Run_Cloud_Mode.bat       # Windows cloud-mode launcher
|-- Run_Offline_Backup.bat     # Terminal backup workflow
|-- sample_files/            # Only synthetic test data
|-- docs/
|   |-- setup.md             # Full step-by-step setup
|   |-- architecture.md      # Code walkthrough and design analysis
|   `-- verification.md              # Verified results and verification procedure
`-- .gitignore
```

## Testing and verification

```bash
python -m unittest -v
```

All five automated tests passed on Python 3.14 on Windows, including local backup/restore, a simulated S3 adapter, nested/binary files, empty folders and unsafe archive rejection. A separate live S3 test uploaded two synthetic files as a 333-byte encrypted ZIP, listed it in backup history, downloaded it and restored it. SHA-256 hashes of both restored files matched the originals. A short automatic backup run produced two additional offline snapshots.

See [Backup and verification results](docs/verification.md) for the reproducible steps.

## Design analysis

CloudVault separates user controls, backup logic and storage operations. Both storage modes expose upload, download and history operations, making the same backup and restore functions reusable. Timestamped object names preserve previous snapshots. A temporary ZIP is removed after use, and restoration is isolated from source data.

**Limitations:** backups are full snapshots, not incremental; the local mode is not a substitute for independent off-site storage; the GUI performs transfers synchronously; an automated backup process requires the computer and, for AWS mode, a valid network connection and AWS credentials. No automatic cloud deletion or paid resource provisioning is performed by the application.

Read the [Architecture and code walkthrough](docs/architecture.md) for module-by-module explanations and security considerations.

---
**Domain:** Cloud Computing | Educational internship project
