# CloudVault - Automated Cloud Backup System
**Domain:** Cloud Computing | **Language:** Python | **Cloud:** Amazon S3 + Boto3
**Platform:** Windows 10/11, Python 3.10+ (Python 3.12 used for tests)

This project automatically compresses a local folder into a timestamped ZIP archive, stores it as a unique backup object, lists backup history, and restores any selected backup to a separate folder. It has a graphical interface, command-line interface and repeated automatic backups. The local mode simulates cloud object storage on your PC; the S3 mode uses real AWS S3.

## 1. Run offline (no AWS account, no internet, no third-party package)

1. Extract the ZIP to a folder such as Documents or Desktop. Do not run it directly from the ZIP preview.
2. Open the AutomatedCloudBackup folder in File Explorer.
3. Double-click **Run_Project.bat**. If Windows asks how to open a file, open the folder in VS Code instead and run `python app.py` from the terminal.
4. The CloudVault window opens in local mode, with `sample_files` selected.
5. Click **Backup Now**. Two sample files are compressed; a new ZIP appears in `offline_cloud`.
6. The backup history shows the unique backup name, size and UTC timestamp.
7. Select the backup row, then click **Restore Selected**.
8. The restored files appear in a new folder under `restores`. Original files are never overwritten.
9. Change the source folder with Browse if you want to test your own sample folder.
10. To demonstrate automation, set Auto backup every to 0.1 (6 seconds) or 1 (one minute) and click **Start Auto Backup**. It immediately creates a backup, then repeats. Click **Stop** after two or three backups appear.

If Python is already installed, nothing else is needed for offline use. Verify from Command Prompt with `py -3 --version` (or `python --version`). If missing, install Python from https://www.python.org/downloads/windows/ with the default Tcl/Tk component and PATH option. Python installation itself requires internet once.

## 2. Real AWS S3 setup (internet required)

**Costs:** AWS storage, requests and data transfer may incur charges. Use tiny test files and stop automation after testing. The application does not create/delete AWS resources or make public buckets. Use only your own existing AWS account and bucket.

### Step A: Create a private test bucket
1. Sign in to your AWS console and search for S3.
2. Choose Create bucket, General purpose, and select a region (e.g. Asia Pacific Mumbai / ap-south-1).
3. Give the bucket a globally unique name (e.g. yourname-college-backup-unique123). If you already have a suitable bucket you can use that instead.
4. Keep Block all public access enabled and default server-side encryption enabled. Create the bucket.
5. Note the exact bucket name and region.

### Step B: Configure AWS authentication
Use an IAM identity that has permission only to list the required prefix, upload and download backup objects. Never use root access keys or paste keys into project source code.
- If you already have an AWS CLI profile, verify it using `aws sts get-caller-identity`.
- For IAM Identity Center, configure with `aws configure sso`, log in with `aws sso login --profile YOUR_PROFILE`, and set `$env:AWS_PROFILE="YOUR_PROFILE"` in PowerShell before launching app.py. Ask your admin if the identity needs permissions.
- If your authorized IAM user uses access keys, open a terminal and run `aws configure` (AWS CLI required); enter your access key and secret privately, then your region and JSON as output. Do not include credentials in screenshots or project files. Short-lived credentials are preferred.

Install AWS CLI v2 if it is not installed: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
Boto3 uses the standard AWS credential chain; no credentials are required or accepted by CloudVault itself.

### Step C: Install Boto3 and run the application
In VS Code, open folder AutomatedCloudBackup. Use Terminal > New Terminal, then:
```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```
You can use `python` instead of `py -3` if that is your Python executable.
1. Select **s3** from Storage mode.
2. Enter the exact bucket name and region.
3. Leave sample_files selected and click Backup Now.
4. Open the S3 console, open the bucket and the `college-backups/` prefix. A uniquely timestamped ZIP should be present.
5. Click Refresh History. It lists matching objects in your S3 bucket, even after restarting the project.
6. Select the backup and click Restore Selected. Boto3 downloads and extracts it to a new restore folder.
7. To demonstrate recurring uploads, set 1 minute then Start Auto Backup (stop after testing).
8. Screenshots you can capture: GUI before backup, backup success and history, S3 bucket showing ZIP, restored folder. Do not include access keys or private files.

### IAM example
The provided `iam-policy-example.json` is an example only. Replace YOUR_BUCKET_NAME in the resource ARN with your own bucket name, then have the account administrator attach the policy to the authorized identity. Bucket and KMS policies may require additional permissions; use the bucket's default SSE-S3 encryption for this beginner demo.

## 3. Command line (real automation)

All commands below go in a terminal opened in the extracted project folder.

Offline backup and history:
```powershell
py -3 app.py backup sample_files
py -3 app.py history
```
Restore: copy the full key displayed by history and replace BACKUP_KEY below.
```powershell
py -3 app.py restore "BACKUP_KEY" restores
```
Real S3 backup:
```powershell
py -3 app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 backup sample_files
py -3 app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 history
py -3 app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 restore "BACKUP_KEY" restores
```
Continually repeat every 5 minutes (Ctrl+C stops):
```powershell
py -3 app.py schedule sample_files --minutes 5
py -3 app.py --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 schedule sample_files --minutes 5
```
Only choose one command; the first is offline, the second uses real S3. GUI automation lasts while the window is open, and terminal automation lasts while the terminal process runs.

### Optional: Daily scheduled backup on Windows
1. Open Task Scheduler > Create Basic Task.
2. Name it CloudVault Daily Backup, Trigger Daily, select time, Action Start a program.
3. Program/script: select your full Python executable path. Run `py -3 -c "import sys; print(sys.executable)"` to find it.
4. Add arguments (replace with your exact paths and bucket):
   `"C:\PATH\AutomatedCloudBackup\app.py" --mode s3 --bucket YOUR_BUCKET_NAME --region ap-south-1 backup "C:\PATH\SOURCE_FOLDER"`
5. Start in: enter the full extracted project folder path, without quotes.
6. Finish and run the task once to verify. Use the same Windows account as your AWS profile. Credentials must be valid at scheduled execution, and the PC must be on and connected for S3 mode. For offline daily backup omit the --mode/--bucket/--region options. You can disable/delete the scheduled task whenever you want.

## 4. Project structure
```
AutomatedCloudBackup/
  app.py                  GUI, CLI and automation
  backup_core.py          ZIP, local backend, S3 adapter, history and restore
  sample_files/           Two safe files for demonstration
  requirements.txt        Boto3 dependency (optional for offline use)
  Run_Project.bat         Windows GUI launcher
  Run_Offline_Demo.bat    Windows backup/history terminal demo
  iam-policy-example.json Sample least-privilege policy
  test_backup.py          Offline automated tests
  README.md               This setup guide
  offline_cloud/          Generated when running offline
  restores/               Generated on restore
```

Flow: Source folder -> Compress (ZIP) -> Local storage or Boto3/S3 -> Backup history -> Select object -> Download -> Extract to separate directory.

## 5. Testing and limits
Run `py -3 -m unittest -v`. Tests cover nested and binary files, distinct backups, history, restore, duplicate restore, empty folders and unsafe paths, and simulated S3 adapter round trip. Live S3 operations require your account and network and have not been executed against AWS. GUI is designed for Windows with Tcl/Tk; the CLI is the fallback.
- Each backup is a full snapshot, not incremental. Empty directories and symbolic links are not backed up.
- Offline storage is a local simulation; it is not a separate cloud or protection from computer disk failure. ZIP is compressed, not inherently encrypted. In S3 mode, encryption at rest depends on bucket settings; Boto3 normally uses TLS.
- Backups accumulate until removed through your storage manager; automatic deletion is deliberately not implemented. Keep test data small.
- Never back up private documents without authorization. Do not back up the project root if it contains the offline storage.
- Do not put source files in the offline_cloud folder. Choose a separate source folder.
- The basic GUI performs transfers synchronously; large uploads may take time.

Official AWS documentation:
- S3 SDK: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html
- Credentials: https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html
- AWS CLI SSO: https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html
