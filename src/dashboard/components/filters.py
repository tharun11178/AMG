"""Filter bar and form control builders."""

import html
from typing import Any, List, Optional, Sequence, Tuple


def render_select(name: str, label: str, options: Sequence[Tuple[str, str]], selected: str) -> str:
    opts = []
    for val, txt in options:
        sel = " selected" if str(val) == str(selected) else ""
        opts.append(f'<option value="{html.escape(str(val))}"{sel}>{html.escape(str(txt))}</option>')
    return (
        f'<label class="filter-field"><span>{html.escape(label)}</span>'
        f'<select name="{html.escape(name)}">{"".join(opts)}</select></label>'
    )


def render_filter_form(action: str, fields_html: Sequence[str], submit_label: str = "Apply Filter") -> str:
    return (
        f'<form class="filter-bar" method="get" action="{html.escape(action)}">'
        f'{"".join(fields_html)}'
        f'<button class="btn-primary" type="submit">{html.escape(submit_label)}</button>'
        f'</form>'
    )
