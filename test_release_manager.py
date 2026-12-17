import tempfile, unittest
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from release_manager import create_manifest, artifact_identity
from update_core import verify_manifest, select_release, verify_package

class ReleaseManagerTests(unittest.TestCase):
    def test_enabled_and_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); key=Ed25519PrivateKey.generate(); pub=key.public_key().public_bytes_raw().hex(); secret=b'test-passphrase'; pem=root/'private.pem'; pem.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(secret)))
            pkg=root/'Bayspair_PDF_Editor_0.4.39-win32-amd64_Portable.zip';pkg.write_bytes(b'example')
            raw=create_manifest(pem,secret,'0.4.39',{'windows-portable-x64':pkg},public_key=pub)
            release=select_release(verify_manifest(raw,pub),'windows-portable','x64','0.4.38');verify_package(pkg,release)
            self.assertTrue(release['url'].endswith(pkg.name))
            raw=create_manifest(pem,secret,'0.4.39',{},enabled=False,public_key=pub)
            self.assertFalse(verify_manifest(raw,pub)['enabled'])
            with self.assertRaises(ValueError):create_manifest(pem,secret,'0.4.39',{},enabled=False,public_key='00'*32)
            with self.assertRaises(ValueError):create_manifest(pem,secret,'0.4.40',{'windows-portable-x64':pkg},public_key=pub)

    def test_native_artifact_identity(self):
        for arch,normalized in [('amd64','x64'),('x86_64','x64'),('arm64','arm64'),('aarch64','arm64')]:
            for platform,suffix,target in [('win32','Portable.zip','windows-portable'),('win32','Setup.exe','windows-installer'),('darwin','Update.zip','macos')]:
                self.assertEqual(artifact_identity(f'Scarless_PDF_Editor_0.4.53-{platform}-{arch}_{suffix}'),(f'{target}-{normalized}','0.4.53'))
        for name in ['test.zip','Bayspair_PDF_Editor_0.4.53-win32-amd64_APP_SOURCE_ONLY.zip','Scarless_PDF_Editor_0.4.53-darwin-arm64_Setup.exe','Scarless_PDF_Editor_0.4.53-win32-x86_Portable.zip']:
            with self.assertRaises(ValueError):artifact_identity(name)
