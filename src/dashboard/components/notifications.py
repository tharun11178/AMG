"""Accessible status alerts, warnings, error messages, and empty-state banners."""

import html


def render_alert(kind: str, title: str, message: str) -> str:
    """Render an accessible alert box combining icon text, border, and subtle background."""
    styles = {
        "success": ("#dcfce7", "#166534", "[OK]"),
        "warning": ("#fef3c7", "#92400e", "[WARN]"),
        "error": ("#fee2e2", "#991b1b", "[ERR]"),
        "info": ("#dbeafe", "#1e3a8a", "[INFO]"),
    }
    bg, fg, icon = styles.get(kind, ("#f1f5f9", "#334155", "[INFO]"))
    return (
        f'<div class="alert" role="status" style="background:{bg};color:{fg};border-left:4px solid {fg};">'
        f'<strong>{icon} {html.escape(title)}</strong><p>{html.escape(message)}</p></div>'
    )


def render_empty_state(title: str, detail: str) -> str:
    return render_alert("warning", f"Unavailable / Empty State — {title}", detail)
