"""Spike: find where Flow maps an image's media id to its edit-view id (December 2026), at zero cost.

Usage:
    uv run python spikes/ui_edit_ids.py PROJECT_ID OUT_DIR [--profile NAME]

Saves the body of every batchexecute reply the project page and one tile click make. Nothing
is submitted.
"""

from __future__ import annotations

import argparse
import asyncio
import re
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright

from studiowright import paths
from studiowright.browser import attach

READY = ".settings-trigger-button"


async def run(project_id: str, out: Path, profile: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    async with async_playwright() as playwright:
        session = await attach(playwright, profile)
        page = (
            session.context.pages[0] if session.context.pages else await session.context.new_page()
        )

        async def keep(response: Any) -> None:
            nonlocal count
            rpc = re.search(r"rpcids=([^&]+)", response.url)
            if not rpc:
                return
            try:
                body = await response.text()
            except Exception:
                return
            count += 1
            (out / f"{count:02d}-{rpc.group(1)}.txt").write_text(body)

        page.on("response", keep)
        await page.goto(
            f"https://flow.google.com/project/{project_id}", wait_until="domcontentloaded"
        )
        await page.locator(READY).first.wait_for(state="visible", timeout=30_000)
        await page.wait_for_timeout(4000)
        tile = page.locator("img[data-media-id]").first
        if await tile.count():
            await tile.click()
            await page.wait_for_timeout(5000)
        print(page.url)
    print(f"saved {count} replies in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project_id")
    parser.add_argument("out", type=Path)
    parser.add_argument("--profile", default=paths.DEFAULT_PROFILE)
    args = parser.parse_args()
    asyncio.run(run(args.project_id, args.out, args.profile))
