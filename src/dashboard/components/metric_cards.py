"""Metric summary card grid with explicit status labels and units."""

import html
from typing import Any, Dict, List


def render_metric_cards(cards: List[Dict[str, Any]]) -> str:
    items = []
    for c in cards:
        tone = str(c.get("tone", "neutral"))
        tone_class = f"card metric-card tone-{html.escape(tone)}"
        badge = f'<span class="metric-tag">{html.escape(str(c["tag"]))}</span>' if c.get("tag") else ""
        sub = f'<div class="metric-sub">{html.escape(str(c["sub"]))}</div>' if c.get("sub") else ""
        items.append(
            f'<div class="{tone_class}">'
            f'<div class="metric-label">{html.escape(str(c["label"]))} {badge}</div>'
            f'<div class="metric-value">{html.escape(str(c["value"]))}</div>'
            f'{sub}</div>'
        )
    return f'<div class="metric-grid">{"".join(items)}</div>'
