"""Sources Kit — data source trace card rendering.

Renders HTML cards showing which ArcGIS datasets were queried,
their status (success/error/no_data), record counts, and links.

Usage::

    from detroit_kits.sources import render_sources_html

    html = render_sources_html(trace_entries)
"""

import html


def render_sources_html(trace_entries):
    """Render source trace entries as styled HTML cards.

    :param trace_entries: List of trace dicts from ``get_trace_turn_summary()``.
        Each dict has keys: dataset_id, dataset_name, source_url, status,
        where, out_fields, record_count, notes.
    :return: HTML string of source cards, or an empty-state message.
    """
    if not trace_entries:
        return (
            "<div class='panel-empty'>No data source tools were used in this turn. "
            "Ask a data-driven question to trigger source queries.</div>"
        )

    cards = []
    for row in trace_entries:
        status = html.escape(row.get("status", "unknown"))
        name = html.escape(row.get("dataset_name", row.get("dataset_id", "source")))
        where = html.escape(row.get("where", "1=1"))
        source_url = row.get("source_url", "")
        notes = row.get("notes", "")
        count = row.get("record_count", 0)

        # Only show notes for actual errors, not successful fallback retries
        notes_html = ""
        if notes and status == "error":
            notes_html = (
                "<div class='source-notes'>%s</div>" % html.escape(notes)
            )

        # Clickable link instead of raw URL
        link_html = ""
        if source_url:
            escaped_url = html.escape(source_url)
            link_html = (
                "<a class='source-link' href='%s' target='_blank' "
                "rel='noopener noreferrer'>View Data Source &#8599;</a>"
                % escaped_url
            )

        cards.append(
            """
            <div class="source-card status-{status}">
              <div class="source-title">{name}</div>
              <div class="source-meta">
                <span class="source-status-badge status-{status}">{status}</span>
                &nbsp;&middot;&nbsp; {count} records
                &nbsp;&middot;&nbsp; <code>{where}</code>
              </div>
              {link_html}
              {notes_html}
            </div>
            """.format(
                status=status,
                name=name,
                count=count,
                where=where,
                link_html=link_html,
                notes_html=notes_html,
            )
        )

    return "".join(cards)
