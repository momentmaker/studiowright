"""Finishing a choice in the prompt box's media picker.

Since Flow's December 2026 redesign, clicking a picker item sometimes attaches the medium
on its own and removes the Add button while it is being clicked; other times the Add button
is still needed. These fakes model only the prompt box's attachment count and that button.
"""

from __future__ import annotations

from playwright.async_api import TimeoutError as PlaywrightTimeout

from studiowright.flow import selectors as s
from studiowright.flow.page import FlowPage


class FakeLocator:
    def __init__(self, page: FakePage, selector: str) -> None:
        self._page = page
        self._selector = selector

    @property
    def first(self) -> FakeLocator:
        return self

    async def count(self) -> int:
        return self._page.count(self._selector)

    async def click(self, timeout: float | None = None) -> None:
        await self._page.click(self._selector)


class FakePage:
    def __init__(self, attached: int, add_visible: bool, add_detaches: bool = False) -> None:
        self.attached = attached
        self.add_visible = add_visible
        self.add_detaches = add_detaches
        self.add_clicks = 0

    def locator(self, selector: str) -> FakeLocator:
        return FakeLocator(self, selector)

    def count(self, selector: str) -> int:
        if selector == s.BOUND_CHIP:
            return self.attached
        if selector == s.PICKER_ADD:
            return int(self.add_visible)
        return 0

    async def click(self, selector: str) -> None:
        assert selector == s.PICKER_ADD
        self.add_clicks += 1
        if self.add_detaches:
            # Flow attaches the medium itself and drops the button mid-click.
            self.attached += 1
            self.add_visible = False
            raise PlaywrightTimeout("element was detached from the DOM")
        self.attached += 1


def flow_on(page: FakePage) -> FlowPage:
    return FlowPage(page, "project")  # type: ignore[arg-type]


async def test_item_click_that_already_attached_does_not_click_add() -> None:
    page = FakePage(attached=2, add_visible=True)

    await flow_on(page)._confirm_pick(before=1)

    assert page.add_clicks == 0


async def test_add_button_is_clicked_when_the_item_click_did_not_attach() -> None:
    page = FakePage(attached=1, add_visible=True)

    await flow_on(page)._confirm_pick(before=1)

    assert page.attached == 2


async def test_add_button_vanishing_mid_click_is_not_an_error() -> None:
    page = FakePage(attached=1, add_visible=True, add_detaches=True)

    await flow_on(page)._confirm_pick(before=1)

    assert page.attached == 2
