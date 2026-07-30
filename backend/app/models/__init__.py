"""
Database models package.

Contains SQLAlchemy ORM models organized by schema:
- core/       — patients, encounters, diagnoses, prescriptions, labs, imaging
- integration/ — hospitals, connectors, mappings, sync jobs
- ai/         — predictions, model registry, RAG, chat
- document/   — OCR, extraction, classification
- research/   — consent, anonymization, datasets
- security/   — users, roles, permissions, audit
- system/     — settings, geography, feature flags
"""
