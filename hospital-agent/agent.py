#!/usr/bin/env python3
"""
Hospital Edge Integration Agent.

Autonomous on-premise service that:
1. Connects to local hospital test feed exports.
2. Extracts clinical registration and encounter streams.
3. Normalizes local terminology to centralized platform schemas.
4. Enforces edge privacy rules (partial ID masking, billing code stripping).
5. Validates structural and clinical data integrity.
6. Authenticates with and transmits encrypted payloads to the central platform API.
7. Generates local synchronization audit logs.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from connectors import LocalFeedConnector
from transformers import ClinicalRecordNormalizer
from validators import PayloadValidator
from uploader import CentralPlatformClient

# Configure Logging
LOGS_DIR = Path(__file__).parent / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
log_file = LOGS_DIR / "agent.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file, encoding="utf-8"),
    ],
)
logger = logging.getLogger("HospitalAgent")


class HospitalAgent:
    """Orchestrates local hospital data extraction, transformation, validation, and upload."""

    def __init__(self, config_path: Path, dry_run: bool = False):
        self.base_dir = config_path.parent
        self.dry_run = dry_run

        with open(config_path, "r", encoding="utf-8") as f:
            self.config: dict[str, Any] = json.load(f)

        self.connector = LocalFeedConnector(self.base_dir)
        self.normalizer = ClinicalRecordNormalizer(
            hospital_code=self.config.get("hospital_code", "AIIMS-DELHI"),
            privacy_rules=self.config.get("privacy_rules", {}),
        )
        self.validator = PayloadValidator()
        self.uploader = CentralPlatformClient(
            base_url=self.config.get("central_api_url", "http://localhost:8000/api/v1")
        )

    def run_sync_cycle(self) -> dict[str, int]:
        """Execute one complete synchronization cycle."""
        logger.info("=" * 60)
        logger.info("[SYNC] Initiating Hospital Edge Sync for '%s'...", self.config.get("hospital_name"))
        stats = {"extracted": 0, "valid": 0, "uploaded": 0, "failed": 0, "skipped": 0}

        # 1. Authenticate with Central Platform
        if not self.dry_run:
            auth_cfg = self.config.get("auth", {})
            authenticated = self.uploader.authenticate(
                username=auth_cfg.get("username", ""),
                password=auth_cfg.get("password", ""),
            )
            if not authenticated:
                logger.error("[ERROR] Aborting sync cycle: Unable to authenticate with central API.")
                return stats

            # Resolve Central Hospital UUID
            hosp_uuid = self.uploader.resolve_hospital_id(self.config.get("hospital_code", "AIIMS-DELHI"))
            if not hosp_uuid:
                logger.error("[ERROR] Aborting sync cycle: Unable to resolve hospital UUID.")
                return stats
        else:
            logger.info("[INFO] Running in DRY-RUN mode. Network transmissions disabled.")
            hosp_uuid = "00000000-0000-0000-0000-000000000001"

        # 2. Extract Local Patient Feed
        feed_rel_path = self.config.get("sources", {}).get("patient_feed_path", "sample_data/hospital_patients_feed.json")
        raw_patients = self.connector.read_patient_feed(feed_rel_path)
        stats["extracted"] = len(raw_patients)

        # 3. Transform, Validate, and Upload
        for raw_p in raw_patients:
            # Transform
            normalized_payload = self.normalizer.normalize_patient(raw_p, hosp_uuid)

            # Validate
            is_valid, validation_errors = self.validator.validate_patient(normalized_payload)
            if not is_valid:
                logger.warning(
                    "[WARN] Validation failed for %s %s: %s",
                    raw_p.get("first_name"),
                    raw_p.get("last_name"),
                    validation_errors,
                )
                stats["failed"] += 1
                continue

            stats["valid"] += 1

            # Upload (or Dry Run)
            if self.dry_run:
                logger.info(
                    "[DRY-RUN] Would upload valid patient: %s %s (Aadhaar: %s)",
                    normalized_payload["first_name"],
                    normalized_payload["last_name"],
                    normalized_payload.get("national_id"),
                )
                stats["uploaded"] += 1
            else:
                upload_res = self.uploader.upload_patient(normalized_payload)
                if upload_res.get("success"):
                    stats["uploaded"] += 1
                else:
                    # If patient already exists (e.g. duplicate MRN/Aadhaar), count as handled
                    if "already exists" in str(upload_res.get("error")):
                        logger.info("Patient %s %s already registered in central database (Skipped).", normalized_payload["first_name"], normalized_payload["last_name"])
                        stats["skipped"] += 1
                    else:
                        stats["failed"] += 1

        logger.info(
            "[SUCCESS] Edge Sync complete. Extracted: %d, Valid: %d, Uploaded: %d, Skipped: %d, Failed: %d",
            stats["extracted"],
            stats["valid"],
            stats["uploaded"],
            stats["skipped"],
            stats["failed"],
        )
        return stats


def main():
    parser = argparse.ArgumentParser(description="Hospital Edge Integration Agent")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).parent / "config.json",
        help="Path to agent config.json file",
    )
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Execute one synchronization cycle and terminate",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Extract and validate feeds without transmitting to central API",
    )
    args = parser.parse_args()

    agent = HospitalAgent(config_path=args.config, dry_run=args.dry_run)

    if args.run_once:
        stats = agent.run_sync_cycle()
        sys.exit(0 if stats["failed"] == 0 else 1)
    else:
        interval = agent.config.get("sync_interval_seconds", 60)
        logger.info("Starting Hospital Edge Agent daemon (Interval: %ds)...", interval)
        try:
            while True:
                agent.run_sync_cycle()
                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("Hospital Edge Agent daemon stopped by user.")


if __name__ == "__main__":
    main()
