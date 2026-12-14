"""
generate_all.py - command-line batch export, no UI needed.

Run with:  python generate_all.py
Writes output/listings.json - the file ShopNest's website team imports.
This is how AI features usually run in real companies: as a scheduled job.
"""

import json
import sys
from pathlib import Path

from copywriter import create_client, friendly_error, generate_listing, get_settings, load_products
from schema import check_listing

sys.stdout.reconfigure(errors="replace")  # some Windows terminals can't print emoji

settings = get_settings()
client = create_client(settings)
results, total_tokens = [], 0

for product in load_products():
    try:
        listing, tokens = generate_listing(client, settings["deployment"], product)
        total_tokens += tokens
        issues = check_listing(listing, product)
        results.append({"sku": product["sku"], "listing": listing.model_dump(), "issues": issues})
        print(f"{product['sku']}  {'READY ' if not issues else 'CHECK '}  {listing.title}")
    except Exception as exc:
        results.append({"sku": product["sku"], "error": friendly_error(exc)})
        print(f"{product['sku']}  ERROR   {friendly_error(exc)}")

out = Path(__file__).parent / "output" / "listings.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved {len(results)} listings to {out} · {total_tokens} tokens in total")
