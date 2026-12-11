"""Benign format-selection regression tests; no exploit samples."""
import tempfile, unittest
from pathlib import Path
from PIL import Image
import customization, portable_backup

class ImageFormatTests(unittest.TestCase):
    def test_branding_rejects_disguised_tiff(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'disguised.png'
            Image.new('RGB',(32,32)).save(p,format='TIFF')
            with self.assertRaises(OSError):
                customization.save_art(Path(td),'logo',p)
            self.assertFalse((Path(td)/'branding'/'logo.png').exists())
    def test_backup_rejects_disguised_tiff(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'member'
            Image.new('RGB',(32,32)).save(p,format='TIFF')
            with self.assertRaises(OSError):
                portable_backup.check_image(p,'branding/logo.png')
    def test_all_advertised_import_formats(self):
        with tempfile.TemporaryDirectory() as td:
            for fmt in ['PNG','JPEG','GIF','WEBP','BMP']:
                p=Path(td)/(fmt+'.img')
                Image.new('RGB',(32,32)).save(p,format=fmt)
                customization.save_art(Path(td),'logo',p)
                with Image.open(Path(td)/'branding'/'logo.png') as im:
                    self.assertEqual(im.format,'PNG')
