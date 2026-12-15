"""
setup_blocklist.py - create BrightPath's custom blocklist in Content Safety.

Run once:  python setup_blocklist.py      (re-running just updates it)
Changes take up to 5 minutes to apply.

The harm categories can't know BrightPath's own rules. A blocklist adds exact terms we always
stop, whatever the model thinks. Note what is NOT here: words like "ragging" or "bullying".
A learner reporting a problem uses the same words as the problem; blocking them would silence victims.
"""

import sys

from azure.ai.contentsafety.models import AddOrUpdateTextBlocklistItemsOptions, TextBlocklist, TextBlocklistItem

from pipeline import friendly_error
from settings import blocklist_client, get_settings

TERMS = [
    "quiz answers",
    "answer key",
    "leaked paper",
    "do my assignment",
    "write my capstone",
]


def main() -> None:
    settings = get_settings()
    client = blocklist_client(settings)
    name = settings["blocklist"]
    client.create_or_update_text_blocklist(
        blocklist_name=name,
        options=TextBlocklist(blocklist_name=name, description="BrightPath academic integrity terms"),
    )
    result = client.add_or_update_blocklist_items(
        blocklist_name=name,
        options=AddOrUpdateTextBlocklistItemsOptions(blocklist_items=[TextBlocklistItem(text=t) for t in TERMS]),
    )
    for item in result.blocklist_items:
        print(f"  {item.text}")
    print(f"Blocklist '{name}' has {len(result.blocklist_items)} terms. Allow up to 5 minutes before testing.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(friendly_error(exc))
