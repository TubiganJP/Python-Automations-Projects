"""Parsing helpers for page range / order text input."""

from __future__ import annotations

from .validators import ValidationError


def parse_page_groups(spec: str, total_pages: int) -> list[list[int]]:
    """Parse ``"1-3, 5, 7-"`` into 0-based page index groups.

    A trailing dash (``"7-"``) means "through the last page".
    Overlapping or duplicate groups are allowed (useful for extraction).
    """
    if total_pages < 1:
        raise ValidationError("The PDF has no pages.")

    cleaned = (spec or "").strip().replace(" ", "")
    if not cleaned:
        raise ValidationError("Enter at least one page or range (e.g. 1-3, 5).")

    groups: list[list[int]] = []
    for token in cleaned.split(","):
        if not token:
            continue
        try:
            if "-" in token:
                start_text, end_text = token.split("-", 1)
                start = int(start_text)
                end = int(end_text) if end_text else total_pages
            else:
                start = end = int(token)
        except ValueError as exc:
            raise ValidationError(f"Invalid page range: '{token}'.") from exc

        if start < 1 or end < 1 or start > total_pages or end > total_pages:
            raise ValidationError(
                f"Page range '{token}' is outside this PDF (1-{total_pages})."
            )
        if start > end:
            raise ValidationError(f"Page range '{token}' is reversed.")

        groups.append(list(range(start - 1, end)))

    if not groups:
        raise ValidationError("Enter at least one page or range (e.g. 1-3, 5).")
    return groups


def parse_page_indices(spec: str, total_pages: int, *, action: str = "pages") -> list[int]:
    """Parse page input into a flat, de-duplicated, ordered list of 0-based indices."""
    groups = parse_page_groups(spec, total_pages)
    indices: list[int] = []
    for group in groups:
        for index in group:
            if index not in indices:
                indices.append(index)
    if not indices:
        raise ValidationError(f"No {action} selected.")
    return indices


def parse_new_order(spec: str, total_pages: int) -> list[int]:
    """Parse a reorder spec like ``"3,1-2"`` into a full permutation of pages."""
    order = parse_page_groups(spec, total_pages)
    flat = [index for group in order for index in group]
    if len(flat) != len(set(flat)):
        raise ValidationError("The page order contains duplicate pages.")
    if len(flat) != total_pages or set(flat) != set(range(total_pages)):
        raise ValidationError(
            f"Page order must include every page from 1 to {total_pages} exactly once."
        )
    return flat
