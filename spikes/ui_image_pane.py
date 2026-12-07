"""Spike: map the image settings pane after Flow's December 2026 redesign, at zero cost.

Usage:
    uv run python spikes/ui_image_pane.py PROJECT_ID OUT_JSON [--profile NAME]

Opens the project's settings pane in image mode and dumps every control in it, then opens
each dropdown in turn and lists its entries. Nothing is submitted.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any

from playwright.async_api import async_playwright

from studiowright import paths
from studiowright.browser import attach

READY = ".settings-trigger-button"
OVERLAY = ".cdk-overlay-pane"

CONTROLS_JS = r"""
(scope) => {
  const root = scope || document;
  return [...root.querySelectorAll('button, [role], mat-select, input, mat-button-toggle')]
    .filter((el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
    .map((el) => ({
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute('role'),
      checked: el.getAttribute('aria-checked') ?? el.getAttribute('aria-pressed') ?? el.getAttribute('aria-selected'),
      icons: [...el.querySelectorAll('mat-icon')].map((i) => i.textContent.trim()).filter(Boolean),
      cls: (typeof el.className === 'string' ? el.className : '').split(' ').filter(Boolean).slice(0, 8),
      text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 60),
      host: (el.closest('[class*="flow-"], [class*="settings"], [class*="menu"]') || {}).className?.toString().slice(0, 80) ?? null,
    }));
}
"""


async def dump_overlays(page: Any) -> list[Any]:
    overlays = page.locator(OVERLAY)
    found = []
    for index in range(await overlays.count()):
        handle = await overlays.nth(index).element_handle()
        found.append(
            {
                "html_head": (await overlays.nth(index).inner_html())[:3000],
                "controls": await page.evaluate(CONTROLS_JS, handle),
            }
        )
    return found


async def open_pane(page: Any) -> None:
    await page.keyboard.press("Escape")
    await page.mouse.move(5, 5)
    await page.locator(READY).first.click()
    await page.wait_for_timeout(800)


async def run(project_id: str, out: str, profile: str) -> None:
    report: dict[str, Any] = {}
    async with async_playwright() as playwright:
        session = await attach(playwright, profile)
        context = session.context
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(
            f"https://flow.google.com/project/{project_id}", wait_until="domcontentloaded"
        )
        await page.locator(READY).first.wait_for(state="visible", timeout=30_000)
        report["chip"] = (await page.locator(READY).first.inner_text()).strip()
        await open_pane(page)
        image_tab = page.locator(f"{OVERLAY} [role='radio']:has(mat-icon:text-is('image'))")
        report["image_tab_count"] = await image_tab.count()
        if await image_tab.count():
            await image_tab.first.click()
            await page.wait_for_timeout(500)
        report["pane"] = await dump_overlays(page)
        dropdowns = page.locator(f"{OVERLAY} button:has(mat-icon:text-is('arrow_drop_down'))")
        count = await dropdowns.count()
        report["dropdowns"] = []
        for index in range(count):
            await open_pane(page)
            if await image_tab.count():
                await image_tab.first.click()
                await page.wait_for_timeout(300)
            button = page.locator(f"{OVERLAY} button:has(mat-icon:text-is('arrow_drop_down'))").nth(
                index
            )
            label = (await button.inner_text()).strip()
            await button.click()
            await page.wait_for_timeout(800)
            report["dropdowns"].append({"button": label, "overlays": await dump_overlays(page)})
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(300)
        await page.keyboard.press("Escape")
    with open(out, "w") as handle:
        json.dump(report, handle, indent=1)
    print(f"wrote {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project_id")
    parser.add_argument("out")
    parser.add_argument("--profile", default=paths.DEFAULT_PROFILE)
    args = parser.parse_args()
    asyncio.run(run(args.project_id, args.out, args.profile))
