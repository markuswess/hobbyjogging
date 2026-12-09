"""Server-rendered pages for the brush: the queue and one item."""

from __future__ import annotations

import html
import json

from ..causes import item_context
from ..quality import (
    CONFLICT,
    CONSISTENCY,
    CREATE_ACTIVITY,
    REVIEW_CATEGORIES,
    WORKOUT_CLASSIFICATION,
)
from .routes import BATCH_ACTIONS

STYLE = """
body { font: 15px/1.45 system-ui, sans-serif; max-width: 60rem;
       margin: 2rem auto; padding: 0 1rem; color: #222; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: .3rem .5rem;
         border-bottom: 1px solid #ddd; vertical-align: top; }
a { color: #0645ad; text-decoration: none; }
.banner { background: #fff3cd; padding: .5rem 1rem; margin-bottom: 1rem; }
.flash { background: #d1e7dd; padding: .5rem 1rem; margin-bottom: 1rem; }
.card { border: 1px solid #ddd; border-radius: 6px; padding: 1rem;
        margin: 1rem 0; }
form.inline { display: inline-block; margin: .15rem .3rem .15rem 0; }
input, button, select { font: inherit; padding: .15rem .35rem; }
pre { background: #f6f6f6; padding: .75rem; overflow-x: auto; }
.muted { color: #666; }
"""


def _page(title: str, body: str, *, csrf: str, banner: str = "") -> str:
    banner_html = (
        f'<div class="banner">{html.escape(banner)}</div>' if banner else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>{STYLE}</style></head>
<body>
{banner_html}
{body}
</body>
</html>
"""


def queue_page(
    rows: list,
    filters: dict[str, str],
    *,
    csrf: str,
    banner: str = "",
    message: str = "",
) -> str:
    flash = (
        f'<div class="flash">{html.escape(message)}</div>' if message else ""
    )
    options = "".join(
        f'<option value="{html.escape(value)}"'
        f'{" selected" if filters.get("category") == value else ""}>'
        f"{html.escape(value)}</option>"
        for value in REVIEW_CATEGORIES
    )
    table_rows = "".join(
        "<tr>"
        f'<td><input type="checkbox" name="item_ids" value="{row["id"]}"></td>'
        f'<td><a href="/item/{row["id"]}">{row["id"]}</a></td>'
        f"<td>{html.escape(row['category'])}</td>"
        f"<td>{html.escape(row['severity'] or '')}</td>"
        f"<td>{html.escape(row['local_date'] or '')}</td>"
        f"<td>{html.escape(row['activity_name'] or '')}</td>"
        f"<td>{html.escape((row['detail'] or '')[:90])}</td>"
        "</tr>"
        for row in rows
    )
    batch_actions = "".join(
        f'<option value="{action}">{action}</option>'
        for action in BATCH_ACTIONS
    )
    body = f"""
{flash}
<h1>Review queue <span class="muted">({len(rows)} open)</span></h1>
<form method="get" action="/">
  <select name="category"><option value="">all categories</option>
    {options}</select>
  <input name="sport" placeholder="sport"
         value="{html.escape(filters.get('sport', ''))}">
  <input name="year" placeholder="year" size="5"
         value="{html.escape(filters.get('year', ''))}">
  <input name="q" placeholder="date or name"
         value="{html.escape(filters.get('q', ''))}">
  <button type="submit">filter</button>
  <a href="/">reset</a>
</form>
<form method="post" action="/batch/preview">
<input type="hidden" name="csrf" value="{csrf}">
<table>
<thead><tr><th></th><th>#</th><th>category</th><th>severity</th>
<th>date</th><th>activity</th><th>detail</th></tr></thead>
<tbody>{table_rows or '<tr><td colspan="7">nothing open</td></tr>'}</tbody>
</table>
<p class="muted">Batch:
  <select name="action">{batch_actions}</select>
  <input name="note" placeholder="note" size="24">
  <button type="submit">preview</button>
</p>
</form>
"""
    return _page("Review queue", body, csrf=csrf, banner=banner)


def batch_page(
    rows: list,
    action: str,
    note: str,
    *,
    csrf: str,
    banner: str = "",
) -> str:
    applicable = [row for row in rows if row["applies"]]
    hidden = "".join(
        f'<input type="hidden" name="item_ids" value="{row["item_id"]}">'
        for row in applicable
    )
    table_rows = "".join(
        "<tr>"
        f"<td>{'&#10003;' if row['applies'] else '&mdash;'}</td>"
        f'<td><a href="/item/{row["item_id"]}">{row["item_id"]}</a></td>'
        f"<td>{html.escape(row['category'])}</td>"
        f"<td>{html.escape(row['local_date'])}</td>"
        f"<td>{html.escape(row['activity_name'])}</td>"
        f"<td>{html.escape(row['detail'])}</td>"
        "</tr>"
        for row in rows
    )
    body = f"""
<p><a href="/">&larr; queue</a></p>
<h1>Batch preview: {html.escape(action)}</h1>
<p>{len(applicable)} of {len(rows)} selected item(s) will be written.
   Rows marked &mdash; are skipped.</p>
<table>
<thead><tr><th>will</th><th>#</th><th>category</th><th>date</th>
<th>activity</th><th>effect</th></tr></thead>
<tbody>{table_rows}</tbody>
</table>
<form method="post" action="/batch/apply">
<input type="hidden" name="csrf" value="{csrf}">
<input type="hidden" name="action" value="{html.escape(action)}">
<input type="hidden" name="note" value="{html.escape(note)}">
{hidden}
<p><button type="submit" {"disabled" if not applicable else ""}>
   apply {len(applicable)} item(s)</button>
   &nbsp; <a href="/">cancel</a></p>
</form>
<p class="muted">Confirming writes a JSON manifest next to the database
under <code>brush-manifests/</code>.</p>
"""
    return _page(f"Batch {action}", body, csrf=csrf, banner=banner)


def item_page(
    item,
    *,
    csrf: str,
    banner: str = "",
    message: str = "",
) -> str:
    context = item_context(item)
    flash = (
        f'<div class="flash">{html.escape(message)}</div>' if message else ""
    )
    body = f"""
{flash}
<p><a href="/">&larr; queue</a></p>
<h1>#{item['id']} {html.escape(item['category'])}</h1>
<p>{html.escape(item['detail'] or '')}</p>
<p class="muted">
  severity {html.escape(item['severity'] or '-')}
  · {html.escape(item['local_date'] or 'no date')}
  · {html.escape(item['activity_name'] or 'no activity')}
  · sport {html.escape(item['sport'] or '-')}
  · record {html.escape(item['record_source'] or '-')}
</p>
<div class="card">
{_action_forms(item, context, csrf)}
</div>
<h2>Context</h2>
<pre>{html.escape(json.dumps(context, indent=2, ensure_ascii=False))}</pre>
"""
    return _page(f"Item {item['id']}", body, csrf=csrf, banner=banner)


def _action_forms(item, context: dict, csrf: str) -> str:
    forms = [
        _form(item, csrf, "resolve", "resolve"),
        _form(item, csrf, "ignore", "ignore"),
    ]
    if item["activity_id"]:
        forms.append(_form(item, csrf, "exclude", "exclude activity"))
    if item["category"] == CONSISTENCY and context.get("suggested"):
        forms.append(
            _form(
                item,
                csrf,
                "accept",
                f"accept {context['suggested']}",
            )
        )
    if item["category"] == CONFLICT and context.get("field"):
        current = (context.get("current") or {}).get("value")
        incoming = (context.get("incoming") or {}).get("value")
        field = html.escape(str(context["field"]))
        forms.append(
            f'<form class="inline" method="post" '
            f'action="/item/{item["id"]}/pick">'
            f'<input type="hidden" name="csrf" value="{csrf}">'
            f'<input type="hidden" name="field" value="{field}">'
            f'<button name="choice" value="current">keep '
            f'{html.escape(str(current))}</button>'
            f'<button name="choice" value="incoming">take '
            f'{html.escape(str(incoming))}</button></form>'
        )
    candidates = context.get("candidates") or []
    for candidate in candidates:
        activity_id = str(candidate.get("activity_id") or "")
        if not activity_id:
            continue
        label = html.escape(
            f"link {candidate.get('name') or activity_id}"
        )
        forms.append(
            f'<form class="inline" method="post" '
            f'action="/item/{item["id"]}/link">'
            f'<input type="hidden" name="csrf" value="{csrf}">'
            f'<input type="hidden" name="activity_id" '
            f'value="{html.escape(activity_id)}">'
            f"<button>{label}</button></form>"
        )
    if item["record_source"] == "intervals":
        forms.append(
            _form(item, csrf, "trust", "trust Intervals")
        )
    if item["category"] == WORKOUT_CLASSIFICATION:
        forms.append(
            f'<form class="inline" method="post" '
            f'action="/item/{item["id"]}/classify">'
            f'<input type="hidden" name="csrf" value="{csrf}">'
            f'<input name="methods" placeholder="methods" size="16">'
            f'<input name="targets" placeholder="targets" size="16">'
            f"<button>classify</button></form>"
        )
    if item["category"] == CREATE_ACTIVITY:
        forms.append(_form(item, csrf, "create", "create activity"))
    return "\n".join(forms)


def _form(item, csrf: str, action: str, label: str) -> str:
    return (
        f'<form class="inline" method="post" '
        f'action="/item/{item["id"]}/{action}">'
        f'<input type="hidden" name="csrf" value="{csrf}">'
        f'<input name="note" placeholder="note" size="18">'
        f"<button>{label}</button></form>"
    )


def error_page(code: int, message: str, *, csrf: str = "") -> str:
    return _page(
        f"Error {code}",
        f"<h1>Error {code}</h1><p>{html.escape(message)}</p>"
        '<p><a href="/">&larr; queue</a></p>',
        csrf=csrf,
    )
