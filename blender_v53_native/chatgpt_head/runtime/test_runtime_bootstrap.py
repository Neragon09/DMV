"""Offline tests for runtime lock and checksum parsing. No download, extraction or execution."""
import json,pathlib,tempfile,unittest
from runtime_bootstrap import validate_lock,checksum_entry,digest
class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.lock=json.loads(pathlib.Path(__file__).with_name("runtime_lock.json").read_text())
    def test_pending_lock_rejected(self):
        d=dict(self.lock,status="AWAITING_OFFICIAL_ARCHIVE_DIGEST",archive_sha256=None)
        with self.assertRaises(ValueError):validate_lock(d)
    def test_valid_format(self):
        d=dict(self.lock,status="VERIFIED_PIN",archive_sha256="a"*64,checksum_file_sha256="b"*64)
        validate_lock(d)
        with self.assertRaises(ValueError):validate_lock(dict(d,build_hash="wrong"))
    def test_checksum_parser(self):
        with tempfile.TemporaryDirectory() as directory:
            p=pathlib.Path(directory)/"checksums"
            p.write_text("a"*64+"  "+self.lock["archive"]+"\n")
            self.assertEqual(checksum_entry(p,self.lock["archive"]),"a"*64)
            self.assertEqual(len(digest(p)),64)
            p.write_text(p.read_text()*2)
            with self.assertRaises(ValueError):checksum_entry(p,self.lock["archive"])
if __name__=="__main__":unittest.main()
