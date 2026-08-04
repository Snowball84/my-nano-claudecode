import re


def slugify(text: str) -> str:
    """Convert a string into a URL-friendly slug.

    Lowercases the input, replaces runs of non-alphanumeric characters
    with a single hyphen, and strips leading/trailing hyphens.

    Args:
        text: The string to convert.

    Returns:
        The URL-friendly slug.
    """
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug
