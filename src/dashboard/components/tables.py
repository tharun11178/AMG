"""Clean HTML data table renderer with safe escaping and empty-state protection."""

import html
from typing import Any, Dict, List, Optional, Sequence

from src.dashboard.components.notifications import render_empty_state


def render_table(
    rows: Sequence[Dict[str, Any]],
    columns: Optional[Sequence[tuple[str, str]]] = None,
    max_rows: int = 100,
    empty_title: str = "No Records",
    empty_message: str = "No rows match the current filter or dataset state.",
) -> str:
    """Render structured table; columns is optional list of (key, display_header)."""
    if not rows:
        return render_empty_state(empty_title, empty_message)

    if columns is None:
        cols = [(str(k), str(k).replace("_", " ").title()) for k in rows[0].keys()]
    else:
        cols = [(str(k), str(lbl)) for k, lbl in columns]

    ths = "".join(f"<th>{html.escape(lbl)}</th>" for _, lbl in cols)
    trs = []
    for row in rows[:max_rows]:
        tds = []
        for key, _ in cols:
            val = row.get(key, "")
            txt = "Unavailable" if val is None or val == "" else str(val)
            tds.append(f"<td>{html.escape(txt)}</td>")
        trs.append(f"<tr>{''.join(tds)}</tr>")

    trunc_note = (
        f'<div class="table-note">Showing top {max_rows} of {len(rows)} rows.</div>'
        if len(rows) > max_rows
        else f'<div class="table-note">{len(rows)} rows shown.</div>'
    )
    return f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>{trunc_note}</div>'
