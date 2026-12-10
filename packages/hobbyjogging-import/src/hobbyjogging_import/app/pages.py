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
from .routes import BATCH_ACTIONS, REVIEW_STATUSES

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
    status = filters.get("status") or "open"
    if status not in REVIEW_STATUSES:
        status = "open"
    is_open = status == "open"
    category_options = "".join(
        f'<option value="{html.escape(value)}"'
        f'{" selected" if filters.get("category") == value else ""}>'
        f"{html.escape(value)}</option>"
        for value in REVIEW_CATEGORIES
    )
    status_options = "".join(
        f'<option value="{html.escape(value)}"'
        f'{" selected" if status == value else ""}>{html.escape(value)}'
        "</option>"
        for value in REVIEW_STATUSES
    )
    table_rows = "".join(
        "<tr>"
        + (
            f'<td><input type="checkbox" name="item_ids" '
            f'value="{row["id"]}"></td>'
            if is_open
            else ""
        )
        + f'<td><a href="/item/{row["id"]}">{row["id"]}</a></td>'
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
    checkbox_header = "<th></th>" if is_open else ""
    columns = 7 if is_open else 6
    empty_row = (
        f'<tr><td colspan="{columns}">nothing {status}</td></tr>'
    )
    table = f"""
<table>
<thead><tr>{checkbox_header}<th>#</th><th>category</th><th>severity</th>
<th>date</th><th>activity</th><th>detail</th></tr></thead>
<tbody>{table_rows or empty_row}
</tbody>
</table>
"""
    if is_open:
        batch = f"""
<form method="post" action="/batch/preview">
<input type="hidden" name="csrf" value="{csrf}">
{table}
<p class="muted">Batch:
  <select name="action">{batch_actions}</select>
  <input name="note" placeholder="note" size="24">
  <button type="submit">preview</button>
</p>
</form>
"""
    else:
        batch = table
    count_label = "items" if status == "all" else status
    body = f"""
{flash}
<h1>Review queue <span class="muted">({len(rows)} {count_label})</span>
  · <a href="/health">health</a></h1>
<form method="get" action="/">
  <select name="status">{status_options}</select>
  <select name="category"><option value="">all categories</option>
    {category_options}</select>
  <input name="sport" placeholder="sport"
         value="{html.escape(filters.get('sport', ''))}">
  <input name="year" placeholder="year" size="5"
         value="{html.escape(filters.get('year', ''))}">
  <input name="q" placeholder="date or name"
         value="{html.escape(filters.get('q', ''))}">
  <button type="submit">filter</button>
  <a href="/">reset</a>
</form>
{batch}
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
    links: list[tuple[str, str]] | None = None,
    csrf: str,
    banner: str = "",
    message: str = "",
) -> str:
    context = item_context(item)
    flash = (
        f'<div class="flash">{html.escape(message)}</div>' if message else ""
    )
    link_html = " · ".join(
        f'<a href="{html.escape(url)}">{html.escape(label)}</a>'
        for label, url in (links or [])
    )
    source_line = f"<p>source: {link_html}</p>" if link_html else ""
    body = f"""
{flash}
<p><a href="/">&larr; queue</a></p>
<h1>#{item['id']} {html.escape(item['category'])}</h1>
<p>{html.escape(item['detail'] or '')}</p>
<p class="muted">
  status {html.escape(item['status'])}
  · severity {html.escape(item['severity'] or '-')}
  · {html.escape(item['local_date'] or 'no date')}
  · {_activity_link(item)}
  · sport {html.escape(item['sport'] or '-')}
  · record {html.escape(item['record_source'] or '-')}
</p>
{source_line}
{_item_card(item, context, csrf)}
<h2>Context</h2>
<pre>{html.escape(json.dumps(context, indent=2, ensure_ascii=False))}</pre>
"""
    return _page(f"Item {item['id']}", body, csrf=csrf, banner=banner)


def _item_card(item, context: dict, csrf: str) -> str:
    if item["status"] == "open":
        return (
            '<div class="card">'
            f"{_action_forms(item, context, csrf)}"
            "</div>"
        )
    resolved = item["resolved_at"] or ""
    note = item["resolved_note"] or ""
    detail = f"status {html.escape(item['status'])}"
    if resolved:
        detail += f" · resolved {html.escape(resolved)}"
    if note:
        detail += f" · {html.escape(note)}"
    reopen = (
        f'<form class="inline" method="post" '
        f'action="/item/{item["id"]}/reopen">'
        f'<input type="hidden" name="csrf" value="{csrf}">'
        f'<input name="note" placeholder="note" size="18">'
        "<button>reopen</button></form>"
    )
    return f'<div class="card"><p class="muted">{detail}</p>{reopen}</div>'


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


def _activity_link(item) -> str:
    name = item["activity_name"] or "no activity"
    activity_id = item["activity_id"]
    if not activity_id:
        return html.escape(name)
    return (
        f'<a href="/activity/{html.escape(activity_id)}">'
        f"{html.escape(name)}</a>"
    )


def dossier_page(
    activity_id: str,
    dossier: dict,
    *,
    csrf: str,
    banner: str = "",
) -> str:
    activity = dossier["activity"]
    owners = "".join(
        "<tr>"
        f"<td>{html.escape(row['field_name'])}</td>"
        f"<td>{html.escape(row['source'])}"
        f"{' (manual)' if row['is_manual'] else ''}</td>"
        f"<td>{html.escape(_short(row['value_json']))}</td>"
        "</tr>"
        for row in dossier["owners"]
    )
    manual = "".join(
        "<tr>"
        f"<td>{html.escape(row['field_name'])}</td>"
        f"<td>{html.escape(row['value_json'] or '')}</td>"
        f"<td>{html.escape(row['owner_source'] or '')}</td>"
        "</tr>"
        for row in dossier["manual"]
    )
    sources = "".join(
        "<tr>"
        f"<td>{html.escape(row['source'])}</td>"
        f"<td>{html.escape(row['record_type'] or '')}</td>"
        f"<td>{html.escape(str(row['external_id'] or ''))}</td>"
        f"<td>{html.escape(row['match_method'] or '')}</td>"
        f"<td>{html.escape(row['fetched_at'] or '')}</td>"
        f"</tr><tr><td colspan=\"5\"><details><summary>payload"
        f"</summary><pre>{html.escape(_short(row['payload_json'], 2000))}"
        "</pre></details></td></tr>"
        for row in dossier["sources"]
    )
    tags = ", ".join(
        f"{html.escape(row['tag'])} [{html.escape(row['source'])}"
        f"{', manual' if row['is_manual'] else ''}]"
        for row in dossier["tags"]
    ) or '<span class="muted">none</span>'
    gear = "".join(
        "<tr>"
        f"<td>{html.escape(row['role'])}</td>"
        f"<td>{html.escape(row['name'])}</td>"
        f"<td>{html.escape(row['type'])}</td>"
        f"<td>{html.escape(row['source'])}</td>"
        "</tr>"
        for row in dossier["gear"]
    )
    race = dossier["race"]
    race_html = (
        f"<p>official {race['official_distance_m']} m in "
        f"{race['official_time_s']} s, place {race['place_total'] or '-'}</p>"
        if race is not None
        else '<p class="muted">none</p>'
    )
    items = "".join(
        "<tr>"
        f'<td><a href="/item/{row["id"]}">{row["id"]}</a></td>'
        f"<td>{html.escape(row['category'])}</td>"
        f"<td>{html.escape(row['status'])}</td>"
        f"<td>{html.escape((row['detail'] or '')[:80])}</td>"
        "</tr>"
        for row in dossier["items"]
    )
    edits = "".join(
        "<tr>"
        f"<td>{html.escape(row['created_at'])}</td>"
        f"<td>{html.escape(row['source'])}</td>"
        f"<td>{html.escape(row['field'])}</td>"
        f"<td>{html.escape(_short(row['old_json'], 60))}</td>"
        f"<td>{html.escape(_short(row['new_json'], 60))}</td>"
        f"<td>{html.escape(row['note'] or '')}</td>"
        "</tr>"
        for row in dossier["edits"]
    )
    body = f"""
<p><a href="/">&larr; queue</a></p>
<h1>{html.escape(activity['local_date'] or '')}
  {html.escape(activity['name'] or '(unnamed)')}</h1>
<p class="muted">activity {html.escape(activity_id)}
  · {html.escape(activity['sport'] or '')}
  · {html.escape(str(activity['duration_s'] or ''))} s /
  {html.escape(str(activity['distance_m'] or ''))} m
  {"· excluded" if activity["excluded_at"] else ""}
</p>
<h2>Field owners</h2>
<table><thead><tr><th>field</th><th>owner</th>
<th>value</th></tr></thead>
<tbody>{owners or '<tr><td colspan="3">none</td></tr>'}</tbody></table>
<h2>Manual inputs</h2>
<table><thead><tr><th>field</th><th>value</th><th>owner</th></tr></thead>
<tbody>{manual or '<tr><td colspan="3">none</td></tr>'}</tbody></table>
<h2>Sources</h2>
<table><thead><tr><th>source</th><th>record</th><th>external id</th>
<th>matched by</th><th>fetched</th></tr></thead>
<tbody>{sources or '<tr><td colspan="5">none</td></tr>'}</tbody></table>
<h2>Tags</h2><p>{tags}</p>
<h2>Gear</h2>
<table><thead><tr><th>role</th><th>name</th>
<th>type</th><th>source</th></tr></thead>
<tbody>{gear or '<tr><td colspan="4">none</td></tr>'}</tbody></table>
<h2>Race result</h2>{race_html}
<h2>Review items</h2>
<table><thead><tr><th>#</th><th>category</th>
<th>status</th><th>detail</th></tr>
</thead><tbody>{items or '<tr><td colspan="4">none</td></tr>'}</tbody></table>
<h2>Edit history</h2>
<table><thead><tr><th>when</th><th>source</th><th>field</th><th>old</th>
<th>new</th><th>note</th></tr></thead>
<tbody>{edits or '<tr><td colspan="6">none</td></tr>'}</tbody></table>
"""
    return _page(
        f"Activity {activity_id}",
        body,
        csrf=csrf,
        banner=banner,
    )


def health_page(
    health: dict,
    *,
    csrf: str,
    banner: str = "",
) -> str:
    sections = "".join(
        "<tr>"
        f"<td>{html.escape(section['title'])}</td>"
        f"<td>{section['count']}</td>"
        "<td>"
        + ", ".join(
            f'<a href="/activity/{html.escape(row["id"])}">'
            f"{html.escape(row['local_date'] or '')}</a>"
            for row in section["examples"]
        )
        + "</td></tr>"
        for section in health["sections"]
    )
    queue = "".join(
        "<tr>"
        f'<td><a href="/?category={html.escape(row["category"])}">'
        f"{html.escape(row['category'])}</a></td>"
        f"<td>{row['n']}</td>"
        "</tr>"
        for row in health["queue"]
    )
    freshness = "".join(
        "<tr>"
        f"<td>{html.escape(row['source'])}</td>"
        f"<td>{html.escape(row['last_finished'] or 'never')}</td>"
        "</tr>"
        for row in health["freshness"]
    )
    body = f"""
<p><a href="/">&larr; queue</a></p>
<h1>Health</h1>
<p>{health['total']} active activities.</p>
<h2>Coverage gaps</h2>
<table><thead><tr><th>gap</th><th>activities</th><th>examples</th>
</tr></thead><tbody>{sections}</tbody></table>
<h2>Open review items</h2>
<table><thead><tr><th>category</th><th>open</th></tr></thead>
<tbody>{queue or '<tr><td colspan="2">none</td></tr>'}</tbody></table>
<h2>Source freshness</h2>
<table><thead><tr><th>source</th><th>last finished run</th></tr></thead>
<tbody>{freshness or '<tr><td colspan="2">none</td></tr>'}</tbody></table>
"""
    return _page("Health", body, csrf=csrf, banner=banner)


def _short(value: object, limit: int = 120) -> str:
    text = str(value or "")
    return text if len(text) <= limit else text[:limit] + "…"


def error_page(code: int, message: str, *, csrf: str = "") -> str:
    return _page(
        f"Error {code}",
        f"<h1>Error {code}</h1><p>{html.escape(message)}</p>"
        '<p><a href="/">&larr; queue</a></p>',
        csrf=csrf,
    )
