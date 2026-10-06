"""
Default Roles, Permissions, and System RBAC Mappings.

Contains pre-configured system roles and granular permissions aligned with the platform architecture.
"""

from __future__ import annotations

from typing import Any

# ── Default System Roles ──────────────────────────────────────
DEFAULT_ROLES: list[dict[str, Any]] = [
    {
        "name": "super_admin",
        "display_name": "Super Administrator",
        "description": "Full platform administration across all hospitals and modules",
        "is_system_role": True,
        "hierarchy_level": 100,
    },
    {
        "name": "hospital_admin",
        "display_name": "Hospital Administrator",
        "description": "Hospital-level administration, user management, and connector configuration",
        "is_system_role": True,
        "hierarchy_level": 80,
    },
    {
        "name": "doctor",
        "display_name": "Attending Physician / Doctor",
        "description": "Clinical access for diagnoses, prescriptions, encounters, and AI predictions",
        "is_system_role": True,
        "hierarchy_level": 60,
    },
    {
        "name": "nurse",
        "display_name": "Registered Nurse",
        "description": "Patient care access, vital observation recording, and encounter management",
        "is_system_role": True,
        "hierarchy_level": 50,
    },
    {
        "name": "lab_technician",
        "display_name": "Laboratory Technician",
        "description": "Access to view lab orders and record lab test results",
        "is_system_role": True,
        "hierarchy_level": 40,
    },
    {
        "name": "pharmacist",
        "display_name": "Clinical Pharmacist",
        "description": "Access to review, approve, and dispense prescriptions",
        "is_system_role": True,
        "hierarchy_level": 40,
    },
    {
        "name": "patient",
        "display_name": "Patient",
        "description": "Self-service access to personal health records and AI chat assistant",
        "is_system_role": True,
        "hierarchy_level": 10,
    },
    {
        "name": "researcher",
        "display_name": "Clinical Researcher",
        "description": "Access to anonymized research datasets and consent verification",
        "is_system_role": True,
        "hierarchy_level": 20,
    },
]

# ── Default Granular Permissions ──────────────────────────────
DEFAULT_PERMISSIONS: list[dict[str, str]] = [
    # ── Security & Administration ──
    {
        "module": "security",
        "resource": "user",
        "action": "create",
        "description": "Create new platform users",
    },
    {
        "module": "security",
        "resource": "user",
        "action": "read",
        "description": "View user profiles and status",
    },
    {
        "module": "security",
        "resource": "user",
        "action": "update",
        "description": "Update user details",
    },
    {
        "module": "security",
        "resource": "user",
        "action": "delete",
        "description": "Deactivate or delete users",
    },
    {
        "module": "security",
        "resource": "user",
        "action": "manage",
        "description": "Full user management",
    },
    {
        "module": "security",
        "resource": "role",
        "action": "read",
        "description": "View system roles",
    },
    {
        "module": "security",
        "resource": "role",
        "action": "manage",
        "description": "Manage system roles and permissions",
    },
    {
        "module": "security",
        "resource": "permission",
        "action": "read",
        "description": "View system permissions",
    },
    # ── Hospital Integration ──
    {
        "module": "integration",
        "resource": "hospital",
        "action": "create",
        "description": "Register new hospitals",
    },
    {
        "module": "integration",
        "resource": "hospital",
        "action": "read",
        "description": "View hospital profiles",
    },
    {
        "module": "integration",
        "resource": "hospital",
        "action": "update",
        "description": "Update hospital configuration",
    },
    {
        "module": "integration",
        "resource": "hospital",
        "action": "manage",
        "description": "Manage hospital integration settings",
    },
    {
        "module": "integration",
        "resource": "connector",
        "action": "read",
        "description": "View connector status",
    },
    {
        "module": "integration",
        "resource": "connector",
        "action": "manage",
        "description": "Configure database/REST connectors",
    },
    {
        "module": "integration",
        "resource": "sync_job",
        "action": "read",
        "description": "View sync job logs",
    },
    {
        "module": "integration",
        "resource": "sync_job",
        "action": "manage",
        "description": "Trigger manual sync jobs",
    },
    # ── Core Clinical Data ──
    {
        "module": "core",
        "resource": "patient",
        "action": "create",
        "description": "Create patient record",
    },
    {
        "module": "core",
        "resource": "patient",
        "action": "read",
        "description": "View patient health records",
    },
    {
        "module": "core",
        "resource": "patient",
        "action": "update",
        "description": "Update patient demographic information",
    },
    {
        "module": "core",
        "resource": "patient",
        "action": "export",
        "description": "Export patient health summary",
    },
    {
        "module": "core",
        "resource": "patient",
        "action": "manage",
        "description": "Full patient record management",
    },
    {
        "module": "core",
        "resource": "encounter",
        "action": "create",
        "description": "Record medical encounter",
    },
    {
        "module": "core",
        "resource": "encounter",
        "action": "read",
        "description": "View medical encounters",
    },
    {
        "module": "core",
        "resource": "encounter",
        "action": "update",
        "description": "Update encounter details",
    },
    {
        "module": "core",
        "resource": "diagnosis",
        "action": "create",
        "description": "Add medical diagnosis",
    },
    {
        "module": "core",
        "resource": "diagnosis",
        "action": "read",
        "description": "View diagnoses history",
    },
    {
        "module": "core",
        "resource": "prescription",
        "action": "create",
        "description": "Issue medical prescription",
    },
    {
        "module": "core",
        "resource": "prescription",
        "action": "read",
        "description": "View active prescriptions",
    },
    {
        "module": "core",
        "resource": "prescription",
        "action": "approve",
        "description": "Approve and dispense prescription",
    },
    {
        "module": "core",
        "resource": "lab_result",
        "action": "create",
        "description": "Record lab result",
    },
    {
        "module": "core",
        "resource": "lab_result",
        "action": "read",
        "description": "View lab test results",
    },
    {
        "module": "core",
        "resource": "observation",
        "action": "create",
        "description": "Record vital signs and observations",
    },
    {
        "module": "core",
        "resource": "observation",
        "action": "read",
        "description": "View patient observations",
    },
    # ── AI Services ──
    {
        "module": "ai",
        "resource": "prediction",
        "action": "create",
        "description": "Generate AI risk predictions",
    },
    {
        "module": "ai",
        "resource": "prediction",
        "action": "read",
        "description": "View AI clinical predictions",
    },
    {
        "module": "ai",
        "resource": "ai_assistant",
        "action": "read",
        "description": "Access AI clinical chat assistant",
    },
    # ── Document Intelligence ──
    {
        "module": "document",
        "resource": "document",
        "action": "create",
        "description": "Upload medical documents",
    },
    {
        "module": "document",
        "resource": "document",
        "action": "read",
        "description": "View uploaded documents and OCR text",
    },
    # ── Research Platform ──
    {
        "module": "research",
        "resource": "consent",
        "action": "read",
        "description": "View patient research consent",
    },
    {
        "module": "research",
        "resource": "consent",
        "action": "update",
        "description": "Update research consent preferences",
    },
    {
        "module": "research",
        "resource": "dataset",
        "action": "read",
        "description": "Access anonymized research datasets",
    },
    {
        "module": "research",
        "resource": "dataset",
        "action": "export",
        "description": "Export research data",
    },
    # ── System Settings & Audit ──
    {
        "module": "system",
        "resource": "audit_log",
        "action": "read",
        "description": "View system audit logs",
    },
    {
        "module": "system",
        "resource": "audit_log",
        "action": "export",
        "description": "Export audit log records",
    },
    {
        "module": "system",
        "resource": "setting",
        "action": "read",
        "description": "View system settings",
    },
    {
        "module": "system",
        "resource": "setting",
        "action": "manage",
        "description": "Modify system settings",
    },
    # ── Laboratory & Pharmacy Subsystems ──
    {
        "module": "laboratory",
        "resource": "laboratory",
        "action": "create",
        "description": "Create lab facility, catalog test, or record lab result",
    },
    {
        "module": "laboratory",
        "resource": "laboratory",
        "action": "read",
        "description": "View lab facilities, catalog, orders, and results",
    },
    {
        "module": "laboratory",
        "resource": "laboratory",
        "action": "update",
        "description": "Update lab facility, catalog, or order status",
    },
    {
        "module": "pharmacy",
        "resource": "medication",
        "action": "create",
        "description": "Create medication catalog entry or dispensation",
    },
    {
        "module": "pharmacy",
        "resource": "medication",
        "action": "read",
        "description": "View medication catalog and pharmacy records",
    },
    {
        "module": "pharmacy",
        "resource": "medication",
        "action": "update",
        "description": "Update medication catalog or dispensations",
    },
]

# ── Initial Role-Permission Mappings ──────────────────────────
# Mappings using (resource, action) tuples for role assignment.
ROLE_PERMISSIONS_MAP: dict[str, list[tuple[str, str]]] = {
    "super_admin": [(p["resource"], p["action"]) for p in DEFAULT_PERMISSIONS],
    "hospital_admin": [
        ("user", "create"),
        ("user", "read"),
        ("user", "update"),
        ("role", "read"),
        ("hospital", "read"),
        ("hospital", "update"),
        ("connector", "read"),
        ("connector", "manage"),
        ("sync_job", "read"),
        ("sync_job", "manage"),
        ("patient", "read"),
        ("audit_log", "read"),
    ],
    "doctor": [
        ("patient", "create"),
        ("patient", "read"),
        ("patient", "update"),
        ("patient", "export"),
        ("encounter", "create"),
        ("encounter", "read"),
        ("encounter", "update"),
        ("diagnosis", "create"),
        ("diagnosis", "read"),
        ("prescription", "create"),
        ("prescription", "read"),
        ("lab_result", "read"),
        ("observation", "create"),
        ("observation", "read"),
        ("prediction", "create"),
        ("prediction", "read"),
        ("ai_assistant", "read"),
        ("document", "create"),
        ("document", "read"),
        ("laboratory", "read"),
        ("medication", "read"),
    ],
    "nurse": [
        ("patient", "read"),
        ("patient", "update"),
        ("encounter", "read"),
        ("encounter", "update"),
        ("diagnosis", "read"),
        ("prescription", "read"),
        ("lab_result", "read"),
        ("observation", "create"),
        ("observation", "read"),
        ("document", "read"),
    ],
    "lab_technician": [
        ("patient", "read"),
        ("lab_result", "create"),
        ("lab_result", "read"),
        ("laboratory", "create"),
        ("laboratory", "read"),
        ("laboratory", "update"),
        ("document", "read"),
    ],
    "pharmacist": [
        ("patient", "read"),
        ("prescription", "read"),
        ("prescription", "approve"),
        ("medication", "create"),
        ("medication", "read"),
        ("medication", "update"),
    ],
    "patient": [
        ("patient", "read"),
        ("encounter", "read"),
        ("diagnosis", "read"),
        ("prescription", "read"),
        ("lab_result", "read"),
        ("ai_assistant", "read"),
        ("consent", "read"),
        ("consent", "update"),
    ],
    "researcher": [
        ("consent", "read"),
        ("dataset", "read"),
        ("dataset", "export"),
    ],
}
