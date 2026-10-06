# Hospital Edge Integration Agent

Autonomous on-premises edge service deployed on hospital networks to extract, normalize, validate, and securely transmit clinical data feeds to the **Centralized Healthcare Platform**.

---

## Directory Structure

```text
hospital-agent/
├── agent.py               # Main CLI runtime and orchestration loop
├── config.json            # Hospital identification, API endpoint, and privacy rules
├── connectors/            # Source feed extraction (Local JSON, CSV, HL7v2)
│   ├── __init__.py
│   └── feed_connector.py
├── transformers/          # Schema normalization and edge privacy filters
│   ├── __init__.py
│   └── normalizer.py
├── validators/            # Clinical data structural and type validators
│   ├── __init__.py
│   └── validator.py
├── uploader/              # Encrypted JWT-authenticated transport client
│   ├── __init__.py
│   └── central_client.py
├── sample_data/           # Synthetic local hospital feed fixtures
│   └── hospital_patients_feed.json
├── logs/                  # Edge synchronization audit log
│   └── agent.log
└── README.md
```

---

## Workflow

```text
Local Hospital Feed (Synthetic)
       ↓
[connectors/feed_connector.py]
       ↓ (Extract)
[transformers/normalizer.py]  (Map schema & apply privacy rules: mask Aadhaar, strip internal billing)
       ↓ (Normalize)
[validators/validator.py]     (Verify required demographics, format check)
       ↓ (Validate)
[uploader/central_client.py]  (JWT Auth via /auth/login → POST /api/v1/patients/ with HTTPS transport)
       ↓ (Transmit)
Central Healthcare Database & Audit Log
```

---

## Running the Agent

### Single Synchronization Run
```bash
python agent.py --run-once
```

### Dry-Run Mode (Extract and validate without network transmission)
```bash
python agent.py --run-once --dry-run
```

### Continuous Daemon Mode (Periodic background polling)
```bash
python agent.py --config config.json
```
