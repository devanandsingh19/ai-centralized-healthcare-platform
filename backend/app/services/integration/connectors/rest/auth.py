"""
Authentication Strategy handlers for REST API Connectors.
Supports Basic Auth, Bearer Token, API Key, and OAuth2 Client Credentials/Refresh Token flows.
"""

from __future__ import annotations

import base64
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from app.services.integration.connectors.rest.config import RestAuthType

logger = logging.getLogger(__name__)


class RestAuthStrategy(ABC):
    """Abstract interface for REST authentication strategies."""

    @abstractmethod
    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        """
        Inject authentication credentials into headers or query params.

        :param headers: Request headers dictionary.
        :param params: Request query parameters dictionary.
        :return: Updated (headers, params) tuple.
        """
        pass

    async def authenticate(self, client: httpx.AsyncClient) -> None:
        """Hook to perform async authentication handshake (e.g. OAuth2 token exchange)."""
        pass


class NoAuthStrategy(RestAuthStrategy):
    """No authentication applied."""

    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        return headers, params


class BasicAuthStrategy(RestAuthStrategy):
    """HTTP Basic Authentication Handler."""

    def __init__(self, username: str, password: str) -> None:
        self.username = username
        self.password = password

    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        credentials = f"{self.username}:{self.password}"
        encoded = base64.b64encode(credentials.encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {encoded}"
        return headers, params


class BearerTokenStrategy(RestAuthStrategy):
    """HTTP Bearer Token Authentication Handler."""

    def __init__(self, token: str) -> None:
        self.token = token

    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        headers["Authorization"] = f"Bearer {self.token}"
        return headers, params


class ApiKeyStrategy(RestAuthStrategy):
    """API Key Authentication Handler (Header or Query Parameter)."""

    def __init__(
        self,
        api_key: str,
        header_name: str = "X-API-Key",
        in_query: bool = False,
        query_param_name: str = "api_key",
    ) -> None:
        self.api_key = api_key
        self.header_name = header_name
        self.in_query = in_query
        self.query_param_name = query_param_name

    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        if self.in_query:
            params[self.query_param_name] = self.api_key
        else:
            headers[self.header_name] = self.api_key
        return headers, params


class OAuth2Strategy(RestAuthStrategy):
    """OAuth2 Client Credentials & Token Exchange Authentication Handler."""

    def __init__(
        self,
        token_url: str,
        client_id: str,
        client_secret: str,
        scope: Optional[str] = None,
    ) -> None:
        self.token_url = token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.scope = scope
        self._access_token: Optional[str] = None

    async def authenticate(self, client: httpx.AsyncClient) -> None:
        """Perform OAuth2 Client Credentials token exchange."""
        logger.info("Executing OAuth2 token exchange against %s", self.token_url)
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        if self.scope:
            payload["scope"] = self.scope

        response = await client.post(self.token_url, data=payload)
        response.raise_for_status()
        data = response.json()
        self._access_token = data.get("access_token")
        if not self._access_token:
            raise ValueError("OAuth2 token response did not contain 'access_token'")
        logger.info("OAuth2 token exchange successful")

    async def apply_auth(
        self,
        headers: dict[str, str],
        params: dict[str, Any],
    ) -> tuple[dict[str, str], dict[str, Any]]:
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers, params


def create_auth_strategy(auth_type: RestAuthType, config: dict[str, Any]) -> RestAuthStrategy:
    """Factory helper to build RestAuthStrategy instance from configuration."""
    if auth_type == RestAuthType.BASIC:
        return BasicAuthStrategy(
            username=config.get("username", ""),
            password=config.get("password", ""),
        )
    elif auth_type == RestAuthType.BEARER:
        return BearerTokenStrategy(token=config.get("token", ""))
    elif auth_type == RestAuthType.API_KEY:
        return ApiKeyStrategy(
            api_key=config.get("api_key", ""),
            header_name=config.get("header_name", "X-API-Key"),
            in_query=config.get("in_query", False),
            query_param_name=config.get("query_param_name", "api_key"),
        )
    elif auth_type == RestAuthType.OAUTH2:
        return OAuth2Strategy(
            token_url=config.get("token_url", ""),
            client_id=config.get("client_id", ""),
            client_secret=config.get("client_secret", ""),
            scope=config.get("scope"),
        )
    return NoAuthStrategy()
