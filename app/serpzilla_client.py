from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

import httpx

from app.schemas import ApiCredentials, LinkType


class SerpzillaApiError(RuntimeError):
    pass


class SerpzillaClient:
    def __init__(
        self,
        credentials: ApiCredentials,
        base_url: str = "https://app.serpzilla.com",
        timeout: float = 30.0,
    ) -> None:
        self.credentials = credentials
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._jwt: str | None = None
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout),
            headers={"Accept": "application/json"},
            follow_redirects=True,
        )

    async def __aenter__(self) -> "SerpzillaClient":
        await self.authenticate()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def authenticate(self) -> None:
        login_response = await self._client.post(
            "/login",
            json={
                "login": self.credentials.login,
                "apiToken": self.credentials.api_token,
            },
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        if login_response.status_code >= 400:
            raise SerpzillaApiError(f"Login failed: HTTP {login_response.status_code}.")

        auth_ticket = self._client.cookies.get("AUTH_TICKET")
        if not auth_ticket:
            raise SerpzillaApiError("Login succeeded, but AUTH_TICKET cookie was not returned.")

        auth_response = await self._client.get("/auth", headers={"Accept": "application/json"})
        if auth_response.status_code >= 400:
            raise SerpzillaApiError(f"JWT authentication failed: HTTP {auth_response.status_code}.")

        jwt = self._extract_token(auth_response)
        if not jwt:
            raise SerpzillaApiError("JWT authentication succeeded, but token was not returned.")

        self._jwt = jwt
        self._client.headers.update({"Authorization": f"Bearer {jwt}"})

    async def search_permanent(self, link_type: LinkType, site_url: str) -> dict[str, Any]:
        if not link_type.permanent_link_type:
            raise ValueError(f"{link_type.key} is not a permanent link type.")

        response = await self._client.post(
            f"/rest/SearchPermanent/projectId/{self.credentials.project_id}",
            params={
                "permanentLinkType": link_type.permanent_link_type,
                "projectId": self.credentials.project_id,
                "limit": 1000,
                "page": 1,
            },
            json={"siteUrl": site_url},
            headers={"Content-Type": "application/json"},
        )
        self._raise_for_status(response, f"{link_type.label} search failed")
        return self._json(response)

    async def search_rental(
        self,
        link_type: LinkType,
        site_url: str,
        poll_interval: float = 1.5,
        max_attempts: int = 20,
    ) -> dict[str, Any]:
        if not link_type.rent_start_path or not link_type.rent_result_path:
            raise ValueError(f"{link_type.key} is not a rental link type.")

        path = self._format_path(link_type.rent_start_path, meta_data="")
        response = await self._client.post(
            path,
            params={"limit": 250, "page": 1, "newSearch": 1},
            json={"siteUrl": site_url},
            headers={"Content-Type": "application/json"},
        )
        self._raise_for_status(response, f"{link_type.label} search failed")
        payload = self._json(response)

        job_handle_id = payload.get("jobHandleId")
        meta_data = payload.get("metaData")
        if not job_handle_id or not meta_data:
            raise SerpzillaApiError(
                f"{link_type.label} search did not return jobHandleId/metaData. "
                f"Message: {payload.get('message') or 'no message'}"
            )

        for _ in range(max_attempts):
            result_path = self._format_path(
                link_type.rent_result_path,
                job_handle_id=str(job_handle_id),
                meta_data=quote(str(meta_data), safe=""),
            )
            result_response = await self._client.get(result_path)
            self._raise_for_status(result_response, f"{link_type.label} result polling failed")
            result = self._json(result_response)

            if result.get("error"):
                raise SerpzillaApiError(
                    f"{link_type.label} search returned an error: {result.get('message') or 'no message'}"
                )

            if result.get("done"):
                return result

            await asyncio.sleep(poll_interval)

        raise SerpzillaApiError(f"{link_type.label} search timed out while waiting for results.")

    def _format_path(self, path_template: str, **extra: str) -> str:
        values = {
            "project_id": self.credentials.project_id,
            "url_id": self.credentials.url_id,
            "job_handle_id": extra.get("job_handle_id", ""),
            "meta_data": extra.get("meta_data", ""),
        }
        return path_template.format(**values)

    @staticmethod
    def _extract_token(response: httpx.Response) -> str | None:
        text = response.text.strip().strip('"')
        if text and not text.startswith("{"):
            return text

        try:
            data = response.json()
        except ValueError:
            return None

        if isinstance(data, str):
            return data
        if isinstance(data, dict):
            for key in ("token", "jwt", "accessToken", "access_token"):
                value = data.get(key)
                if isinstance(value, str) and value:
                    return value
        return None

    @staticmethod
    def _json(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError as exc:
            raise SerpzillaApiError("Serpzilla returned a non-JSON response.") from exc

        if not isinstance(payload, dict):
            raise SerpzillaApiError("Serpzilla returned an unexpected response shape.")
        return payload

    @staticmethod
    def _raise_for_status(response: httpx.Response, message: str) -> None:
        if response.status_code < 400:
            return

        detail = response.text.strip()
        if len(detail) > 500:
            detail = f"{detail[:500]}..."
        raise SerpzillaApiError(f"{message}: HTTP {response.status_code}. {detail}")
