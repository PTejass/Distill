import logging
from typing import Any
from uuid import UUID

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


class DatabaseUnavailableError(RuntimeError):
    """Raised when the Supabase PostgREST API cannot serve a request."""


class SupabaseRestClient:
    """Async HTTPX client for Supabase PostgREST (/rest/v1/*)."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    def _headers(self, *, prefer: str | None = None, range_header: str | None = None) -> tuple[str, dict[str, str]]:
        base_url = self._settings.SUPABASE_URL.strip().rstrip("/")
        key = (
            self._settings.SUPABASE_SERVICE_ROLE_KEY.strip()
            or self._settings.SUPABASE_ANON_KEY.strip()
        )
        if not base_url or not key:
            raise DatabaseUnavailableError("Supabase REST API is not configured")

        headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        if range_header:
            headers["Range-Unit"] = "items"
            headers["Range"] = range_header
        return base_url, headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any | None = None,
        prefer: str | None = None,
        range_header: str | None = None,
    ) -> httpx.Response:
        base_url, headers = self._headers(prefer=prefer, range_header=range_header)
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=10.0) as client:
                response = await client.request(
                    method,
                    f"{base_url}/rest/v1/{path.lstrip('/')}",
                    params=params,
                    headers=headers,
                    json=json_body,
                )
        except httpx.HTTPError as exc:
            logger.warning("Supabase REST %s %s failed: %r", method, path, exc)
            raise DatabaseUnavailableError("Database service is unavailable") from exc

        if not response.is_success:
            logger.warning(
                "Supabase REST %s %s returned %s: %s",
                method,
                path,
                response.status_code,
                response.text[:200],
            )
            raise DatabaseUnavailableError("Database request failed")
        return response

    async def upsert_user(self, user_id: UUID, email: str) -> dict[str, Any]:
        """Insert or update a user row in public.users."""
        response = await self._request(
            "POST",
            "users",
            params={"on_conflict": "id"},
            json_body={"id": str(user_id), "email": email.strip().lower()},
            prefer="resolution=merge-duplicates,return=representation",
        )
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
        if isinstance(rows, dict):
            return rows
        raise DatabaseUnavailableError("Unexpected response when syncing user")

    async def update_username(self, user_id: UUID, username: str) -> dict[str, Any]:
        """Update username on public.users and return the updated row."""
        response = await self._request(
            "PATCH",
            "users",
            params={"id": f"eq.{user_id}"},
            json_body={"username": username.strip()},
            prefer="return=representation",
        )
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
        if isinstance(rows, dict):
            return rows
        raise DatabaseUnavailableError("Unexpected response when updating username")

    async def find_cached_analysis(self, content_hash: str) -> dict[str, Any] | None:
        """Return latest {title, analysis_text, model_used} matching content_hash, if any."""
        response = await self._request(
            "GET",
            "submissions",
            params={
                "select": "analyses(title,genre,analysis_text,model_used,created_at)",
                "content_hash": f"eq.{content_hash}",
                "order": "created_at.desc",
                "limit": "1",
            },
        )
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            return None
        analyses = rows[0].get("analyses")
        if isinstance(analyses, list):
            return analyses[0] if analyses else None
        if isinstance(analyses, dict):
            return analyses
        return None

    async def create_submission_rpc(
        self,
        *,
        user_id: UUID,
        content_hash: str,
        items: list[dict[str, Any]],
        title: str | None,
        genre: str,
        analysis_text: str,
        word_count: int,
        model_used: str,
    ) -> dict[str, Any]:
        """Atomically insert submission, 10 items, and analysis via Postgres RPC."""
        response = await self._request(
            "POST",
            "rpc/create_submission_with_analysis",
            json_body={
                "p_user_id": str(user_id),
                "p_content_hash": content_hash,
                "p_items": items,
                "p_title": title,
                "p_genre": genre,
                "p_analysis_text": analysis_text,
                "p_word_count": word_count,
                "p_model_used": model_used,
            },
        )
        data = response.json()
        if not isinstance(data, dict):
            raise DatabaseUnavailableError("Unexpected RPC response")
        return data

    async def list_submissions(
        self,
        user_id: UUID,
        *,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Return paginated submissions (newest first) and total count."""
        range_end = offset + max(1, limit) - 1
        response = await self._request(
            "GET",
            "submissions",
            params={
                "select": "id,created_at,analysis:analyses(id,title,genre,analysis_text,word_count,model_used,created_at)",
                "user_id": f"eq.{user_id}",
                "order": "created_at.desc",
                "limit": str(limit),
                "offset": str(offset),
            },
            prefer="count=exact",
            range_header=f"{offset}-{range_end}",
        )
        rows = response.json()
        if not isinstance(rows, list):
            rows = []

        total = len(rows)
        content_range = response.headers.get("Content-Range", "")
        if "/" in content_range:
            raw_total = content_range.rsplit("/", 1)[-1].strip()
            if raw_total.isdigit():
                total = int(raw_total)

        normalized_rows: list[dict[str, Any]] = []
        for row in rows:
            analysis = row.get("analysis")
            if isinstance(analysis, list):
                analysis = analysis[0] if analysis else None
            if analysis is None:
                continue
            normalized_rows.append(
                {
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "analysis": analysis,
                }
            )
        return normalized_rows, total

    async def get_submission(self, user_id: UUID, submission_id: UUID) -> dict[str, Any] | None:
        """Return a single user-owned submission with ordered items and analysis, or None."""
        response = await self._request(
            "GET",
            "submissions",
            params={
                "select": "id,created_at,analysis:analyses(id,title,genre,analysis_text,word_count,model_used,created_at),items:submission_items(position,content,word_count)",
                "id": f"eq.{submission_id}",
                "user_id": f"eq.{user_id}",
                "limit": "1",
            },
        )
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[0]
        analysis = row.get("analysis")
        if isinstance(analysis, list):
            analysis = analysis[0] if analysis else None
        if analysis is None:
            return None
        items = row.get("items") or []
        items_sorted = sorted(items, key=lambda item: int(item.get("position", 0)))
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "analysis": analysis,
            "items": items_sorted,
        }

    async def delete_submission(self, user_id: UUID, submission_id: UUID) -> bool:
        """Delete a user-owned submission (cascades items & analysis). Return True if deleted."""
        response = await self._request(
            "DELETE",
            "submissions",
            params={"id": f"eq.{submission_id}", "user_id": f"eq.{user_id}"},
            prefer="return=representation",
        )
        rows = response.json()
        return isinstance(rows, list) and len(rows) > 0

    async def get_genre_stats(self, user_id: UUID) -> dict[str, int]:
        """Return per-genre run counts for user_id across the 5 genres."""
        counts = {
            "general": 0,
            "contradictory": 0,
            "philosophical": 0,
            "fictional": 0,
            "biographical": 0,
        }
        response = await self._request(
            "GET",
            "submissions",
            params={
                "select": "analysis:analyses(genre)",
                "user_id": f"eq.{user_id}",
                "limit": "1000",
            },
        )
        rows = response.json()
        if not isinstance(rows, list):
            return counts
        for row in rows:
            analysis = row.get("analysis")
            if isinstance(analysis, list):
                analysis = analysis[0] if analysis else None
            if not isinstance(analysis, dict):
                continue
            genre = str(analysis.get("genre") or "general").strip().lower()
            if genre in counts:
                counts[genre] += 1
            else:
                counts["general"] += 1
        return counts
