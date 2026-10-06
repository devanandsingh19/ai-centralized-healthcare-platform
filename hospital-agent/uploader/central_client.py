"""
Encrypted Central API Client for Hospital Edge Agent.

Manages JWT authentication session and handles secure batch transmission of validated records.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Optional

logger = logging.getLogger("central_client")


class CentralPlatformClient:
    """HTTP client communicating with the central healthcare platform API."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        self.hospital_uuid: Optional[str] = None

    def authenticate(self, username: str, password: str) -> bool:
        """Authenticate with central auth endpoint and cache bearer token."""
        url = f"{self.base_url}/auth/login"
        payload = json.dumps({"username": username, "password": password}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.token = data.get("access_token")
                logger.info("Successfully authenticated with central platform as '%s'", username)
                return True
        except Exception as e:
            logger.error("Authentication failed against %s: %s", url, e)
            return False

    def resolve_hospital_id(self, hospital_code: str) -> Optional[str]:
        """Query platform hospitals and obtain canonical UUID for hospital_code."""
        if self.hospital_uuid:
            return self.hospital_uuid

        url = f"{self.base_url}/hospitals"
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        req = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                # Handle either list or paginated structure
                hospitals = res_data.get("items", res_data) if isinstance(res_data, dict) else res_data
                for h in hospitals:
                    if h.get("code") == hospital_code:
                        self.hospital_uuid = h.get("id")
                        logger.info("Resolved hospital code '%s' to UUID: %s", hospital_code, self.hospital_uuid)
                        return self.hospital_uuid
        except Exception as e:
            logger.error("Failed to resolve hospital ID: %s", e)

        return None

    def upload_patient(self, patient_payload: dict[str, Any]) -> dict[str, Any]:
        """Upload a normalized patient record to central API."""
        url = f"{self.base_url}/patients/"
        payload = json.dumps(patient_payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                logger.info(
                    "Successfully uploaded patient %s %s (Status: %s)",
                    patient_payload.get("first_name"),
                    patient_payload.get("last_name"),
                    resp.status,
                )
                return {"success": True, "data": result}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            logger.error("HTTP Error %s uploading patient: %s", e.code, err_body)
            return {"success": False, "error": f"HTTP {e.code}: {err_body}"}
        except Exception as e:
            logger.error("Network error uploading patient: %s", e)
            return {"success": False, "error": str(e)}
