"""Run python -m unittest -v to test without cloud credentials."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
import shutil
import unittest
import zipfile
from backup_core import LocalStore, S3Store, backup, history, restore, PREFIX

class FakeS3:
    """Exercises the S3 adapter contract without real AWS calls."""
    def __init__(self):
        self.objects = {}
    def upload_file(self, filename, bucket, key):
        self.objects[(bucket, key)] = Path(filename).read_bytes()
    def download_file(self, bucket, key, filename):
        Path(filename).write_bytes(self.objects[bucket, key])
    def get_paginator(self, operation):
        assert operation == "list_objects_v2"
        return self
    def paginate(self, Bucket, Prefix):
        yield {"Contents": [
            {"Key": k, "Size": len(v), "LastModified": datetime.now(timezone.utc)}
            for (b, k), v in self.objects.items() if b == Bucket and k.startswith(Prefix)
        ]}

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "hello.txt").write_text("hello world")
        (self.source / "nested").mkdir()
        (self.source / "nested" / "data.bin").write_bytes(b"\x00\x01\xff")
        self.local = LocalStore(self.root / "cloud")
    def tearDown(self):
        self.tmp.cleanup()
    def check_roundtrip(self, store):
        one = backup(self.source, store)
        two = backup(self.source, store)
        self.assertNotEqual(one["key"], two["key"])
        self.assertEqual(len(history(store)), 2)
        result = restore(store, one["key"], self.root / "restored")
        self.assertEqual(result["files"], 2)
        out = Path(result["folder"])
        self.assertEqual((out/"hello.txt").read_text(), "hello world")
        self.assertEqual((out/"nested"/"data.bin").read_bytes(), b"\x00\x01\xff")
        with self.assertRaises(FileExistsError):
            restore(store, one["key"], self.root / "restored")
    def test_local(self):
        self.check_roundtrip(self.local)
    def test_s3_adapter(self):
        self.check_roundtrip(S3Store("example", client=FakeS3()))
    def test_empty_folder(self):
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError):
            backup(empty, self.local)
        self.assertEqual(history(self.local), [])
    def test_no_recursive_backup(self):
        with self.assertRaises(ValueError):
            backup(self.root, self.local)
    def test_bad_zip(self):
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("../escape.txt", "invalid")
        self.local.upload(archive, PREFIX+"bad.zip")
        with self.assertRaises(ValueError):
            restore(self.local, PREFIX+"bad.zip", self.root/"restored")
        self.assertFalse((self.root/"escape.txt").exists())

if __name__ == "__main__":
    unittest.main()
