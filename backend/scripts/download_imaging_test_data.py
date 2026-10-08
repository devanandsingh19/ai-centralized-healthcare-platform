"""
Download Legitimate Clinical Test Radiographs for Demonstration and Testing.

Fetches open-access, public domain chest radiographs from Wikimedia Commons:
1. normal_chest_xray.png - Clear lung fields PA chest radiograph
2. test_xray_sample.png - Secondary adult PA radiograph
Places them in data/imaging/test_images/
"""

from __future__ import annotations

import logging
import urllib.request
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("download_imaging_test_data")

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent
TEST_IMG_DIR = REPO_DIR / "data" / "imaging" / "test_images"
TEST_IMG_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_URLS = [
    {
        "filename": "normal_chest_xray.png",
        "url": "https://upload.wikimedia.org/wikipedia/commons/c/c8/Chest_Xray_PA_3-8-2010.png",
        "description": "Posteroanterior (PA) adult chest radiograph demonstrating clear lung fields.",
    }
]


def download_test_images() -> None:
    for item in IMAGE_URLS:
        target = TEST_IMG_DIR / item["filename"]
        if target.exists() and target.stat().st_size > 1000:
            logger.info("File %s already exists (%d bytes), skipping download.", target.name, target.stat().st_size)
            continue
        logger.info("Downloading %s from %s...", item["filename"], item["url"])
        try:
            req = urllib.request.Request(
                item["url"],
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CentralHealth/2.0"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            target.write_bytes(data)
            logger.info("Successfully saved %s (%d bytes)", target.name, len(data))
        except Exception as exc:
            logger.warning("Could not download %s: %s", item["filename"], exc)


if __name__ == "__main__":
    download_test_images()
