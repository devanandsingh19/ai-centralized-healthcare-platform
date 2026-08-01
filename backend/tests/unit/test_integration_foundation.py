"""Unit tests for Sprint 3 Integration Foundation models (Hospital, Department, ConnectorType) and Pydantic schemas."""

import uuid
from datetime import datetime, timezone

from app.models.integration import (
    ConnectorType,
    Department,
    Hospital,
    Organization,
)
from app.schemas.integration import (
    ConnectorTypeCreate,
    ConnectorTypeRead,
    DepartmentCreate,
    DepartmentRead,
    HospitalCreate,
    HospitalRead,
    OrganizationCreate,
)


def test_connector_type_orm_instantiation():
    """Verify ConnectorType ORM model table structure, schema, and field values."""
    assert ConnectorType.__tablename__ == "connector_types"
    assert ConnectorType.__table_args__[1]["schema"] == "integration"

    ct = ConnectorType(
        name="rest_api",
        display_name="REST API Connector",
        description="Standard REST API connector endpoint",
        category="rest_api",
        config_schema={"type": "object", "properties": {"base_url": {"type": "string"}}},
        icon="api",
    )
    assert ct.name == "rest_api"
    assert ct.display_name == "REST API Connector"
    assert ct.category == "rest_api"
    assert ct.config_schema == {"type": "object", "properties": {"base_url": {"type": "string"}}}
    assert ct.icon == "api"


def test_hospital_and_organization_orm_parity():
    """Verify Hospital and Organization models are identical and properly configured."""
    assert Hospital is Organization
    assert Hospital.__tablename__ == "hospitals"
    assert Hospital.__table_args__["schema"] == "integration"

    hosp = Hospital(
        name="St. Jude Children's Research Hospital",
        code="STJUDE-01",
        type="research",
        email="contact@stjude.org",
        phone="+1-800-822-6344",
        address_line_1="262 Danny Thomas Place",
        city="Memphis",
        state="TN",
        country="USA",
        postal_code="38105",
        timezone="America/Chicago",
        onboarding_status="active",
    )
    assert hosp.name == "St. Jude Children's Research Hospital"
    assert hosp.code == "STJUDE-01"
    assert hosp.type == "research"


def test_department_orm_structure_and_relationships():
    """Verify Department model table config and UUID fields."""
    assert Department.__tablename__ == "departments"
    assert Department.__table_args__[1]["schema"] == "integration"

    hosp_id = uuid.uuid4()
    dept = Department(
        hospital_id=hosp_id,
        name="Radiology",
        code="RAD",
        description="Medical Imaging and Radiology Department",
        floor="2nd Floor",
        phone_extension="5500",
        is_active=True,
    )
    assert dept.hospital_id == hosp_id
    assert dept.name == "Radiology"
    assert dept.code == "RAD"
    assert dept.is_active is True


def test_connector_type_pydantic_schemas():
    """Verify ConnectorType Pydantic create and read schemas."""
    create_dto = ConnectorTypeCreate(
        name="fhir_r4",
        display_name="HL7 FHIR R4",
        description="FHIR R4 API Interoperability",
        category="fhir",
        config_schema={"type": "object", "properties": {"fhir_server_url": {"type": "string"}}},
        icon="activity",
    )
    assert create_dto.name == "fhir_r4"
    assert create_dto.category == "fhir"

    read_dto = ConnectorTypeRead(
        id=uuid.uuid4(),
        name="fhir_r4",
        display_name="HL7 FHIR R4",
        description="FHIR R4 API Interoperability",
        category="fhir",
        config_schema={"type": "object", "properties": {"fhir_server_url": {"type": "string"}}},
        icon="activity",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert isinstance(read_dto.id, uuid.UUID)
    assert read_dto.is_deleted is False


def test_hospital_pydantic_schemas():
    """Verify Hospital Pydantic create and read DTO schemas."""
    h_create = HospitalCreate(
        name="General Hospital",
        code="GH-100",
        type="government",
        email="info@gh.gov",
        phone="+10000000000",
        address_line_1="100 Main St",
        city="Capitol City",
        state="CC",
        country="USA",
        postal_code="00000",
    )
    assert h_create.name == "General Hospital"
    assert h_create.code == "GH-100"

    h_read = HospitalRead(
        id=uuid.uuid4(),
        name="General Hospital",
        code="GH-100",
        type="government",
        email="info@gh.gov",
        phone="+10000000000",
        address_line_1="100 Main St",
        city="Capitol City",
        state="CC",
        country="USA",
        postal_code="00000",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert isinstance(h_read.id, uuid.UUID)
    assert h_read.type == "government"


def test_department_pydantic_schemas():
    """Verify Department Pydantic DTO schemas."""
    h_id = uuid.uuid4()
    d_create = DepartmentCreate(
        hospital_id=h_id,
        name="Emergency",
        code="ER",
        description="Emergency Room",
        floor="1st Floor",
        phone_extension="9110",
        is_active=True,
    )
    assert d_create.hospital_id == h_id
    assert d_create.code == "ER"

    d_read = DepartmentRead(
        id=uuid.uuid4(),
        hospital_id=h_id,
        name="Emergency",
        code="ER",
        description="Emergency Room",
        floor="1st Floor",
        phone_extension="9110",
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        is_deleted=False,
    )
    assert isinstance(d_read.id, uuid.UUID)
    assert d_read.hospital_id == h_id
