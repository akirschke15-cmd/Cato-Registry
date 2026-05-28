import base64
from typing import Any

import httpx

from app.models.asset import Asset


async def sync_from_github(asset: Asset) -> dict[str, Any]:
    if not asset.github:
        raise ValueError("no_github_repo")
    base = f"https://api.github.com/repos/{asset.github}"
    async with httpx.AsyncClient(
        timeout=15, headers={"Accept": "application/vnd.github+json"}
    ) as http:
        meta = (await http.get(base)).raise_for_status().json()
        readme_resp = (await http.get(f"{base}/contents/README.md")).raise_for_status().json()
        tags = (await http.get(f"{base}/tags")).raise_for_status().json()
    readme = base64.b64decode(readme_resp["content"]).decode("utf-8")
    version = tags[0]["name"].lstrip("v") if tags else asset.version
    return {"readme": readme, "version": version, "size_kb": int(meta.get("size", 0))}
