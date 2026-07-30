# API Documentation — AI-Powered Centralized Healthcare Platform

## Overview

The AI Centralized Healthcare Platform exposes versioned RESTful APIs (`/api/v1`) using FastAPI. All API responses adhere to strict JSON contracts, standardized HTTP status codes, and global error specifications.

---

## 🔐 Authentication & Authorization

All endpoints (except public health probes and authentication login routes) require a valid **Bearer JWT Access Token** passed in the `Authorization` HTTP header:

```http
Authorization: Bearer <your_jwt_access_token>
```

### Authentication Lifecycle

1. **Login (`POST /api/v1/auth/login`)**: Validates user credentials (`email`, `password`) and returns an `access_token` (15-minute lifespan) and a `refresh_token` (7-day lifespan).
2. **Refresh Token (`POST /api/v1/auth/refresh`)**: Rotates the current refresh token and issues a fresh token pair.
3. **Current Profile (`GET /api/v1/auth/me`)**: Returns profile details, assigned roles, and flattened `resource:action` permissions.
4. **Logout (`POST /api/v1/auth/logout`)**: Revokes the active refresh token in the database.

---

## 🛡️ Standard Error Specification

All application, HTTP, and validation errors return a uniform JSON structure:

```json
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Invalid email or password",
    "details": [],
    "timestamp": "2026-07-30T21:00:00.000Z",
    "correlation_id": "8f3b7c21-4d1e-450a-912b-6c7e8f9a0b1c"
  }
}
```

### Standard Error Codes

| HTTP Status | Error Code | Description |
| :--- | :--- | :--- |
| `400` | `BAD_REQUEST` | Malformed request parameters or syntax |
| `401` | `UNAUTHORIZED` | Missing or invalid authentication token |
| `403` | `FORBIDDEN` | Insufficient role or permission privileges |
| `404` | `NOT_FOUND` | Target entity does not exist |
| `409` | `CONFLICT` | State conflict (e.g., duplicate email address) |
| `422` | `VALIDATION_ERROR` | Request body field validation failure |
| `429` | `TOO_MANY_REQUESTS` | Rate limit exceeded |
| `500` | `INTERNAL_SERVER_ERROR` | Unhandled internal application error |
| `503` | `SERVICE_UNAVAILABLE` | Core dependency (e.g., Database) unreachable |

---

## 📖 OpenAPI Interactive Specifications

FastAPI automatically generates interactive documentation:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON Schema**: `http://localhost:8000/openapi.json`
