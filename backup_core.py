"""Core backup operations; offline and Amazon S3 stores share the same API."""
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import os
import shutil
import stat
import tempfile
import uuid
import zipfile

BASE = Path(__file__).resolve().parent
DEFAULT_STORE = BASE / "offline_cloud"
PREFIX = "college-backups/"


def check_key(key):
    if not key.startswith(PREFIX) or "/" in key[len(PREFIX):] or not key.endswith(".zip"):
        raise ValueError("Invalid backup name.")
    return key


class LocalStore:
    """Local filesystem emulates object storage without any internet."""
    def __init__(self, folder=DEFAULT_STORE):
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)

    def path(self, key):
        return self.folder / Path(check_key(key)).name

    def upload(self, filename, key):
        target = self.path(key)
        with tempfile.NamedTemporaryFile(dir=self.folder, delete=False) as temp:
            temporary = Path(temp.name)
        try:
            shutil.copyfile(filename, temporary)
            if target.exists():
                raise FileExistsError(target)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    def download(self, key, filename):
        shutil.copyfile(self.path(key), filename)

    def history(self):
        return [
            {"key": PREFIX + p.name, "size": p.stat().st_size,
             "updated": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)}
            for p in self.folder.glob("*.zip") if p.is_file()
        ]


class S3Store:
    """Real Amazon S3 integration; credentials come from Boto3's standard chain."""
    def __init__(self, bucket, region=None, client=None):
        if not bucket or not bucket.strip():
            raise ValueError("Enter your existing S3 bucket name.")
        self.bucket = bucket.strip()
        if client is None:
            try:
                import boto3
            except ImportError as exc:
                raise RuntimeError("Install Boto3 first: python -m pip install -r requirements.txt") from exc
            expected_account = os.environ.get("BACKUP_EXPECTED_ACCOUNT")
            if expected_account:
                actual_account = boto3.client("sts", region_name=region or "ap-south-1").get_caller_identity()["Account"]
                if actual_account != expected_account:
                    raise RuntimeError("Wrong AWS account. Reconnect the selected account before using S3.")
            client = boto3.client("s3", region_name=region or None)
        self.client = client

    def upload(self, filename, key):
        self.client.upload_file(str(filename), self.bucket, check_key(key))

    def download(self, key, filename):
        self.client.download_file(self.bucket, check_key(key), str(filename))

    def history(self):
        records = []
        for page in self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=PREFIX
        ):
            for item in page.get("Contents", []):
                try:
                    check_key(item["Key"])
                except ValueError:
                    continue
                records.append({"key": item["Key"], "size": item["Size"], "updated": item["LastModified"]})
        return records


def backup(source, store):
    """Create a timestamped, compressed full backup and upload it."""
    source = Path(source).resolve()
    if not source.is_dir():
        raise ValueError("Choose an existing source folder.")
    if isinstance(store, LocalStore) and (source == store.folder or source in store.folder.parents
                                          or store.folder in source.parents):
        raise ValueError("Choose a source folder separate from offline cloud storage.")
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    key = f"{PREFIX}backup-{now}-{uuid.uuid4().hex[:10]}.zip"
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "backup.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for root, dirs, files in os.walk(source):
                dirs[:] = sorted(d for d in dirs if not (Path(root) / d).is_symlink())
                for name in sorted(files):
                    file = Path(root) / name
                    if file.is_symlink() or not file.is_file():
                        continue
                    z.write(file, file.relative_to(source).as_posix())
                    count += 1
        if count == 0:
            raise ValueError("No regular files found in the selected folder.")
        size = archive.stat().st_size
        store.upload(archive, key)
    return {"key": key, "files": count, "size": size}


def history(store):
    return sorted(store.history(), key=lambda r: r["key"], reverse=True)


def restore(store, key, destination):
    """Extract a backup to a NEW directory. Existing source files are never overwritten."""
    check_key(key)
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / ("restored-" + Path(key).stem)
    if output.exists():
        raise FileExistsError(f"Restore folder already exists: {output}. Choose another destination.")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "download.zip"
        store.download(key, archive)
        with zipfile.ZipFile(archive, "r") as z:
            targets = []
            seen = set()
            # Validate all paths before creating files; reject traversal, links and unsafe Windows names.
            for member in z.infolist():
                path = PurePosixPath(member.filename)
                if (path.is_absolute() or not path.parts or ".." in path.parts or
                    any(":" in p or "\\" in p or p.rstrip(" .") != p or p in (".", "..")
                        for p in path.parts) or stat.S_ISLNK(member.external_attr >> 16)):
                    raise ValueError("Unsafe path in backup archive.")
                relative = Path(*path.parts)
                target_key = str(relative).casefold()
                if target_key in seen:
                    raise ValueError("Duplicate path in backup archive.")
                seen.add(target_key)
                targets.append((member, relative))
            output.mkdir()
            try:
                count = 0
                for member, relative in targets:
                    target = output / relative
                    if member.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(member) as src, target.open("xb") as dst:
                            shutil.copyfileobj(src, dst)
                        count += 1
            except Exception:
                shutil.rmtree(output)
                raise
    return {"folder": str(output), "files": count}
