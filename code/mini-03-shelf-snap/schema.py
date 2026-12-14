"""
schema.py - what ShopNest wants to know about every product photo.

Same idea as M2: the schema fixes the SHAPE of the model's answer, and
check_tags() applies the shop's rules afterwards.
"""

from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["Cookware", "Storage", "Tableware", "Home decor", "Cleaning"]


class ImageTags(BaseModel):
    """Catalogue information extracted from one product photo."""

    product_type: str = Field(description="What the product is, in 2-5 words, e.g. 'glass storage jar'.")
    category: Category = Field(description="The single best-matching store category.")
    colours: list[str] = Field(description="Main visible colours of the product itself (not the background), simple names.")
    materials: list[str] = Field(description="Materials that are clearly visible or printed on the label. Empty list if unsure.")
    visible_text: list[str] = Field(description="Every line of text printed on the product or its label, copied exactly. Empty list if none.")
    search_tags: list[str] = Field(description="5 to 10 lowercase search tags a shopper might use.")
    alt_text: str = Field(description="One sentence describing the product for screen-reader users, under 125 characters. Don't start with 'Image of'.")
    photo_issues: list[str] = Field(description="Problems that make this a weak catalogue photo, e.g. blurry, too dark, cluttered background, product cut off. Empty list if none.")


def check_tags(tags: ImageTags) -> list[str]:
    """Return rule violations; an empty list means the tags can go straight to the catalogue."""
    issues = []
    if len(tags.alt_text) > 125:
        issues.append(f"Alt text is {len(tags.alt_text)} characters (max 125).")
    if tags.alt_text.lower().startswith(("image of", "picture of", "photo of")):
        issues.append("Alt text starts with 'image of' (screen readers already say it's an image).")
    if not 5 <= len(tags.search_tags) <= 10:
        issues.append(f"{len(tags.search_tags)} search tags (need 5-10).")
    if tags.photo_issues:
        issues.append("Photo needs reshooting: " + ", ".join(tags.photo_issues))
    return issues
