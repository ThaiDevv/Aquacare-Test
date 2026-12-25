import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(os.environ.get("AQUACARE_OOSD", Path(__file__).resolve().parents[3]))
SCRIPT = ROOT / "scripts/ml/extract_frames.py"


class FrameExtractionTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Set AQUACARE_OOSD to the OOSD checkout")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip = self.root / "20261224_B1_01/raw/bua-an.avi"
        self.clip.parent.mkdir(parents=True)
        writer = cv2.VideoWriter(
            str(self.clip), cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 64)
        )
        self.assertTrue(writer.isOpened())
        try:
            for i in range(3600):
                writer.write(np.full((64, 64, 3), i % 255, dtype=np.uint8))
        finally:
            writer.release()

    def extract(self, source, folder, *args):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(source),
                str(folder),
                "--fps",
                "1",
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_sessions_and_time_order(self):
        second = self.root / self.clip.name
        shutil.copyfile(self.clip, second)
        for source, session, args in [
            (self.clip, "20261224_B1_01", []),
            (second, "20261225_B1_02", ["--session", "20261225_B1_02"]),
        ]:
            folder = self.root / "frames" / session
            result = self.extract(source, folder, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            names = sorted(p.name for p in folder.glob("*.jpg"))
            expected = [f"{session}_bua-an_{i * 1000:07d}.jpg" for i in range(120)]
            self.assertEqual(names, expected)

    def test_truncated_video_reports_partial_output(self):
        with self.clip.open("r+b") as file:
            file.truncate(self.clip.stat().st_size // 2)
        folder = self.root / "partial"
        result = self.extract(self.clip, folder)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Possible incomplete video", result.stderr)
        self.assertNotIn("Saved", result.stdout)
        count = len(list(folder.glob("*.jpg")))
        self.assertTrue(0 < count < 120)
        self.assertIn(f"{count} partial images", result.stderr)


if __name__ == "__main__":
    unittest.main()
