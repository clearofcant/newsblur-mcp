from __future__ import annotations

import httpx


class NewsBlurClient:
    BASE_URL = "https://www.newsblur.com"

    def __init__(
        self,
        session_id: str | None = None,
        username: str | None = None,
        password: str | None = None,
    ):
        self._session_id = session_id
        self._username = username
        self._password = password
        self._client: httpx.AsyncClient | None = None

    async def _ensure_authenticated(self) -> None:
        if self._client is not None:
            return

        if self._session_id:
            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                cookies={"newsblur_sessionid": self._session_id},
            )
        elif self._username and self._password:
            self._client = httpx.AsyncClient(base_url=self.BASE_URL)
            response = await self._client.post(
                "/api/login",
                data={"username": self._username, "password": self._password},
            )
            response.raise_for_status()
        else:
            raise ValueError(
                "Authentication required. Set NEWSBLUR_SESSION_ID or both "
                "NEWSBLUR_USERNAME and NEWSBLUR_PASSWORD environment variables."
            )

    # ── Reading ──────────────────────────────────────────────────────

    async def get_feeds(self) -> dict:
        await self._ensure_authenticated()
        response = await self._client.get("/reader/feeds")
        response.raise_for_status()
        return response.json()

    async def get_feed_stories(
        self,
        feed_id: int,
        page: int = 1,
        order: str = "newest",
        read_filter: str = "all",
        include_content: bool = True,
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.get(
            f"/reader/feed/{feed_id}",
            params={
                "page": page,
                "order": order,
                "read_filter": read_filter,
                "include_story_content": include_content,
            },
        )
        response.raise_for_status()
        return response.json()

    async def get_river_stories(
        self,
        feeds: list[int] | None = None,
        page: int = 1,
        order: str = "newest",
        read_filter: str = "all",
        include_content: bool = True,
    ) -> dict:
        await self._ensure_authenticated()
        params: list[tuple[str, str | int | bool]] = [
            ("page", page),
            ("order", order),
            ("read_filter", read_filter),
            ("include_story_content", include_content),
        ]
        for feed_id in feeds or []:
            params.append(("feeds", feed_id))
        response = await self._client.get("/reader/river_stories", params=params)
        response.raise_for_status()
        return response.json()

    async def get_starred_stories(
        self,
        page: int = 1,
        tag: str | None = None,
    ) -> dict:
        await self._ensure_authenticated()
        params: dict[str, str | int] = {"page": page}
        if tag is not None:
            params["tag"] = tag
        response = await self._client.get("/reader/starred_stories", params=params)
        response.raise_for_status()
        return response.json()

    async def get_unread_story_hashes(
        self,
        feed_ids: list[int] | None = None,
    ) -> dict:
        await self._ensure_authenticated()
        params: list[tuple[str, int]] = []
        for fid in feed_ids or []:
            params.append(("feed_id", fid))
        response = await self._client.get("/reader/unread_story_hashes", params=params)
        response.raise_for_status()
        return response.json()

    async def get_original_text(self, story_hash: str) -> dict:
        await self._ensure_authenticated()
        response = await self._client.get(
            "/rss_feeds/original_text",
            params={"story_hash": story_hash},
        )
        response.raise_for_status()
        return response.json()

    async def search_stories(
        self,
        query: str,
        feed_id: int | None = None,
    ) -> dict:
        await self._ensure_authenticated()
        if feed_id is not None:
            response = await self._client.get(
                f"/reader/feed/{feed_id}",
                params={"query": query},
            )
        else:
            response = await self._client.get(
                "/reader/river_stories",
                params={"query": query},
            )
        response.raise_for_status()
        return response.json()

    # ── Story Actions ────────────────────────────────────────────────

    async def mark_stories_read(self, story_hashes: list[str]) -> dict:
        await self._ensure_authenticated()
        data: list[tuple[str, str]] = [
            ("story_hash", h) for h in story_hashes
        ]
        response = await self._client.post(
            "/reader/mark_story_hashes_as_read",
            data=data,
        )
        response.raise_for_status()
        return response.json()

    async def mark_story_unread(self, story_hash: str) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/mark_story_hash_as_unread",
            data={"story_hash": story_hash},
        )
        response.raise_for_status()
        return response.json()

    async def star_story(
        self,
        story_hash: str,
        user_tags: list[str] | None = None,
    ) -> dict:
        await self._ensure_authenticated()
        data: list[tuple[str, str]] = [("story_hash", story_hash)]
        for tag in user_tags or []:
            data.append(("user_tags", tag))
        response = await self._client.post(
            "/reader/mark_story_hash_as_starred",
            data=data,
        )
        response.raise_for_status()
        return response.json()

    async def unstar_story(self, story_hash: str) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/mark_story_hash_as_unstarred",
            data={"story_hash": story_hash},
        )
        response.raise_for_status()
        return response.json()

    async def mark_feed_read(self, feed_id: int) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/mark_feed_as_read",
            data={"feed_id": feed_id},
        )
        response.raise_for_status()
        return response.json()

    async def mark_all_read(self, days: int | None = None) -> dict:
        await self._ensure_authenticated()
        data: dict[str, int] = {}
        if days is not None:
            data["days"] = days
        response = await self._client.post(
            "/reader/mark_all_as_read",
            data=data,
        )
        response.raise_for_status()
        return response.json()

    # ── Feed Management ──────────────────────────────────────────────

    async def add_feed(self, url: str, folder: str | None = None) -> dict:
        await self._ensure_authenticated()
        data: dict[str, str] = {"url": url}
        if folder is not None:
            data["folder"] = folder
        response = await self._client.post("/reader/add_url", data=data)
        response.raise_for_status()
        return response.json()

    async def delete_feed(self, feed_id: int, folder: str | None = None) -> dict:
        await self._ensure_authenticated()
        data: dict[str, str | int] = {"feed_id": feed_id}
        if folder is not None:
            data["in_folder"] = folder
        response = await self._client.post("/reader/delete_feed", data=data)
        response.raise_for_status()
        return response.json()

    async def rename_feed(self, feed_id: int, title: str) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/rename_feed",
            data={"feed_id": feed_id, "feed_title": title},
        )
        response.raise_for_status()
        return response.json()

    async def move_feed(
        self,
        feed_id: int,
        from_folder: str,
        to_folder: str,
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/move_feed_to_folder",
            data={
                "feed_id": feed_id,
                "in_folder": from_folder,
                "to_folder": to_folder,
            },
        )
        response.raise_for_status()
        return response.json()

    async def discover_feeds(self, query: str) -> dict:
        await self._ensure_authenticated()
        search_resp = await self._client.get(
            "/rss_feeds/search_feed",
            params={"address_or_url": query},
        )
        search_resp.raise_for_status()
        search_data = search_resp.json()

        autocomplete_resp = await self._client.get(
            "/rss_feeds/feed_autocomplete",
            params={"term": query},
        )
        autocomplete_resp.raise_for_status()
        autocomplete_data = autocomplete_resp.json()

        return {
            "search": search_data,
            "autocomplete": autocomplete_data,
        }

    # ── Folder Management ────────────────────────────────────────────

    async def add_folder(
        self,
        folder_name: str,
        parent_folder: str = "",
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/add_folder",
            data={"folder": folder_name, "parent_folder": parent_folder},
        )
        response.raise_for_status()
        return response.json()

    async def delete_folder(
        self,
        folder_name: str,
        parent_folder: str = "",
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/delete_folder",
            data={"folder_name": folder_name, "in_folder": parent_folder},
        )
        response.raise_for_status()
        return response.json()

    async def rename_folder(
        self,
        folder_name: str,
        new_name: str,
        parent_folder: str = "",
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/rename_folder",
            data={
                "folder_name": folder_name,
                "new_folder_name": new_name,
                "in_folder": parent_folder,
            },
        )
        response.raise_for_status()
        return response.json()

    async def move_folder(
        self,
        folder_name: str,
        from_folder: str,
        to_folder: str,
    ) -> dict:
        await self._ensure_authenticated()
        response = await self._client.post(
            "/reader/move_folder_to_folder",
            data={
                "folder_name": folder_name,
                "in_folder": from_folder,
                "to_folder": to_folder,
            },
        )
        response.raise_for_status()
        return response.json()

    # ── Lifecycle ────────────────────────────────────────────────────

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
