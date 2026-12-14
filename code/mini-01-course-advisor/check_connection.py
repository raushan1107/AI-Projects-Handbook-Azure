"""
check_connection.py - prove your settings work before building the UI.

Run it with:  python check_connection.py
If this prints a reply, your endpoint, key and deployment name are all correct.
"""

import sys

from advisor import create_client, friendly_error, get_settings

# Some Windows terminals can't print emoji; replace what they can't show instead of crashing
sys.stdout.reconfigure(errors="replace")

try:
    settings = get_settings()
    client = create_client(settings)

    response = client.responses.create(
        model=settings["deployment"],
        input="Reply with exactly: Connection OK",
        max_output_tokens=20,
        store=False,
    )
    print("Model says :", response.output_text)
    print("Tokens used:", response.usage.total_tokens)
except Exception as exc:
    print(friendly_error(exc) if not isinstance(exc, RuntimeError) else exc)
