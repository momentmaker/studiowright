"""Reading Flow's image model menu: each entry's name and the caption beside it.

Flow writes a model's retirement date as a caption beside its name ("removed on 5 Dec"); older
menus have no separate label element, so the caption is cut from the entry's whole text. Flow
prefixes model labels with a decorative emoji, which is dropped.
"""

from studiowright.flow.page import ModelEntry, model_entry


def test_entry_with_a_label_element():
    assert model_entry("Nano Banana 2.1", None, "Nano Banana 2.1") == ModelEntry(
        "Nano Banana 2.1", ""
    )


def test_entry_with_a_caption():
    assert model_entry(
        " Omni 1.1 Flash ", "Removed on 5 Dec", "Omni 1.1 Flash Removed on 5 Dec"
    ) == (ModelEntry("Omni 1.1 Flash", "Removed on 5 Dec"))


def test_older_menu_without_a_label_element():
    assert model_entry(None, "Removed on 5 Dec", "Veo 3.1 Fast  Removed on 5 Dec") == (
        ModelEntry("Veo 3.1 Fast", "Removed on 5 Dec")
    )


def test_leading_emoji_is_dropped_from_a_label():
    assert model_entry("🍌 Nano Banana 2.1", None, "🍌 Nano Banana 2.1") == (
        ModelEntry("Nano Banana 2.1", "")
    )


def test_leading_emoji_is_dropped_without_a_label_element():
    assert model_entry(None, "Removed on 5 Dec", "🍌 Veo 3.1 Fast Removed on 5 Dec") == (
        ModelEntry("Veo 3.1 Fast", "Removed on 5 Dec")
    )
