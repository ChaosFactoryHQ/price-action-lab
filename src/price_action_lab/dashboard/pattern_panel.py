"""Dashboard interaction for detector overlays and versioned manual review."""

import sqlite3
from collections import Counter
from datetime import datetime

from .pattern_store import ACTIONS, STANDARD_LABELS, PatternStore
from .pattern_view import EXTRA_LAYERS, PatternRun, export, summary

QUALIFICATIONS = {
    "Bullish pullback": "bull_pullback",
    "Bearish pullback": "bear_pullback",
    "Trading-range bottom": "range_bottom",
    "Trading-range top": "range_top",
    "Neutral / unqualified": None,
}
WORKSPACES = ("Inspect", "Qualify context", "Verify", "Summary & export")


def pattern_controls(st, target):
    with target.popover("Pattern overlays", width="stretch"):
        labels = st.multiselect("Numbered labels", STANDARD_LABELS, default=list(STANDARD_LABELS))
        layers = st.multiselect(
            "Additional layers",
            list(EXTRA_LAYERS),
            default=["ambiguity", "data_quality_reset"],
            format_func=EXTRA_LAYERS.__getitem__,
        )
        pick = st.toggle("Pick candles on chart", value=False)
        if pick:
            st.caption(
                "Click a candle’s blue selection dot. The timestamp selector remains available."
            )
    return labels, layers, pick


def format_slot(value: str) -> str:
    return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M UTC")


def describe(row: dict) -> str:
    if row["label"] or row["raw_label"]:
        return row["label"] or f"{row['raw_label']} (extended)"
    return {
        "Candidate": "Candidate signal",
        "EntryEvidence": "Entry evidence",
        "Ambiguity": "Ambiguous outside bar",
        "Boundary": "Reset",
    }.get(row["kind"], row["kind"])


def selected_candle(st, closes, rows, chart_response, key):
    options = [close.isoformat() for close in closes]
    selected = chart_response.get("selection", {}).get("points", []) if chart_response else []
    if selected:
        value = selected[-1].get("customdata")
        if isinstance(value, list) and value:
            picked = value[0]
            if picked in options and st.session_state.get(f"{key}-pick") != picked:
                st.session_state[f"{key}-pick"] = picked
                st.session_state[key] = picked
    recently_annotated = next(
        (row["slot_id"] for row in reversed(rows) if row["kind"] == "Attempt"), options[-1]
    )
    return st.selectbox(
        "Inspection candle",
        options,
        index=0 if key in st.session_state else options.index(recently_annotated),
        format_func=format_slot,
        key=key,
    )


def render_workspace(
    st,
    workspace: str,
    run: PatternRun,
    rows: tuple[dict, ...],
    closes,
    chart_response,
    series: str,
    store: PatternStore,
    edits: list[dict],
    reviews: list[dict],
    retrospective: bool,
    chart_revision: str,
):
    notice = st.session_state.pop("pattern_notice", None)
    if notice:
        st.success(notice)
    if workspace == "Summary & export":
        render_summary(st, rows, reviews)
        return
    slot = selected_candle(st, closes, rows, chart_response, f"pattern-slot-{chart_revision}")
    at_slot = [row for row in rows if row["slot_id"] == slot]
    if workspace == "Inspect":
        render_inspector(st, at_slot, run)
    elif workspace == "Qualify context":
        render_context(st, run, slot, closes, series, store, edits, retrospective)
    else:
        render_verification(st, run, slot, at_slot, series, store, reviews)


def render_inspector(st, rows, run):
    if not rows:
        st.info("This candle has no pattern events in the selected context.")
        return
    index = st.selectbox(
        "Event on candle",
        list(range(len(rows))),
        format_func=lambda i: f"{describe(rows[i])} · {rows[i].get('status') or rows[i]['kind']}",
        index=next((i for i, row in enumerate(rows) if row["kind"] == "Attempt"), 0),
        key=f"inspect-event-{run.run_id}-{rows[0]['slot_id']}",
    )
    row = rows[index]
    previous = row.get("previous") or {}
    signal = row.get("signal_slot_id") or (
        row["slot_id"] if row["kind"] == "Candidate" else row.get("reference_slot_id")
    )
    fields = {
        "Classification": describe(row),
        "Evidence type": row["kind"],
        "Correction identifier": row["correction_id"],
        "Candidate / reference candle": format_slot(signal) if signal else None,
        "Event candle": format_slot(row["slot_id"]),
        "Threshold": row.get("threshold"),
        "Observed extreme": row.get("extreme"),
        "Previous attempt candle": (
            format_slot(previous["slot_id"]) if "slot_id" in previous else None
        ),
        "Previous attempt price": previous.get("extreme"),
        "Previous trigger threshold": previous.get("threshold"),
        "Observed price difference": previous.get("extreme_change"),
        "Threshold difference": previous.get("threshold_change"),
        "Bars elapsed": previous.get("elapsed_slots"),
        "Time elapsed (seconds)": previous.get("elapsed_time"),
        "Context classification": row["context"],
        "Context mode": run.scope["context_mode"],
        "Context version": run.scope["context_version"],
        "Available at": row["available_at"],
        "Availability quality": row.get("availability"),
        "Detector version": run.scope["detector_version"],
        "Policy version": run.scope["policy_version"],
        "Effective boundary time": row.get("effective_at"),
        "Opening price at trigger": row.get("opening_price"),
        "Reason / status": row.get("reason") or row.get("status"),
    }
    st.table(
        [
            {"Field": name, "Value": str(value)}
            for name, value in fields.items()
            if value is not None
        ]
    )
    st.caption("Structural counts and eligible trigger observations describe different events.")


def render_context(st, run, slot, closes, series, store, edits, retrospective):
    st.subheader("Manual retrospective context")
    st.caption(
        "A range starts at the opening of the selected candle. Saving a range creates a new "
        "correction boundary. Manual context is applied retrospectively, with no historical "
        "eligibility claim."
    )
    end_options = [None] + [close.isoformat() for close in closes if close.isoformat() >= slot]
    with st.form("context-edit", clear_on_submit=True):
        choice = st.selectbox("Qualification", list(QUALIFICATIONS))
        end = st.selectbox(
            "Last candle in range",
            end_options,
            format_func=lambda value: format_slot(value) if value else "Through end of dataset",
        )
        note = st.text_input("Context note")
        submitted = st.form_submit_button("Save context boundary")
    if submitted:
        try:
            store.save_context(
                series,
                start=slot,
                end=end,
                qualification=QUALIFICATIONS[choice],
                note=note,
                scope=run.scope,
            )
        except (OSError, ValueError, sqlite3.Error) as error:
            st.error(str(error))
        else:
            st.session_state["open_manual_context"] = True
            st.session_state["pattern_notice"] = "Retrospective context boundary saved."
            st.rerun()
    if edits:
        st.dataframe(
            [
                {
                    "First candle": format_slot(item["start"]),
                    "Last candle": format_slot(item["end"]) if item["end"] else "End of dataset",
                    "Qualification": item["qualification"] or "Neutral / unqualified",
                    "Note": item["note"],
                    "Recorded at": item["recorded_at"],
                }
                for item in reversed(edits)
            ],
            hide_index=True,
        )
    if not retrospective and edits:
        st.caption("Select Manual retrospective in the context menu to apply saved ranges.")


def render_verification(st, run, slot, rows, series, store, reviews):
    st.subheader("Pattern verification")
    proposals = [row for row in rows if row["layer"] in ("structure", "trigger", "ambiguity")]
    options = {row["event_id"]: row for row in proposals}
    proposal_id = st.selectbox(
        "Generated proposal",
        [*options, None],
        format_func=lambda key: (
            f"{describe(options[key])} · {options[key].get('status') or options[key]['kind']}"
            if key
            else "No generated proposal"
        ),
    )
    proposal = options.get(proposal_id)
    actions = [
        action
        for action in ACTIONS
        if (
            action != "Add missed pattern"
            if proposal
            else action in ("Add missed pattern", "Mark ambiguous", "Add note")
        )
    ]
    if proposal and proposal["kind"] == "EntryEvidence":
        actions.remove("Correct")
    with st.form(f"review-{run.run_id}-{slot}-{proposal_id}", clear_on_submit=True):
        action = st.selectbox("Review decision", actions)
        correction = st.selectbox(
            "Manual classification (for corrections and missed patterns)", STANDARD_LABELS
        )
        note = st.text_area("Review note")
        submitted = st.form_submit_button("Save review")
    if submitted:
        try:
            store.save_review(
                series,
                scope=run.scope,
                slot=slot,
                run_id=run.run_id,
                action=action,
                note=note,
                proposal=proposal,
                classification=correction if action in ("Correct", "Add missed pattern") else None,
            )
        except (OSError, ValueError, sqlite3.Error) as error:
            st.error(str(error))
        else:
            st.session_state["pattern_notice"] = "Review saved to local history."
            st.rerun()
    st.caption("Reviews are stored separately from generated events.")
    history = [record for record in reversed(reviews) if record["slot_id"] == slot]
    if history:
        st.dataframe(
            [
                {
                    "Decision": record["action"],
                    "Manual label": record["classification"],
                    "Original": describe(record["proposal"]) if record["proposal"] else None,
                    "Note": record["note"],
                    "Recorded at": record["recorded_at"],
                    "Run": "Current" if record["run_id"] == run.run_id else "Earlier",
                }
                for record in history
            ],
            hide_index=True,
        )


def render_summary(st, rows, reviews):
    counts, verified = summary(rows, reviews)
    proposals = sum(row["layer"] in ("structure", "trigger", "ambiguity") for row in rows)
    st.subheader("Pattern summary")
    st.caption(f"{verified} of {proposals} visible proposals reviewed")
    cols = st.columns(3)
    cols[0].table([{"High count": label, "Events": counts[label]} for label in STANDARD_LABELS[:4]])
    cols[1].table([{"Low count": label, "Events": counts[label]} for label in STANDARD_LABELS[4:]])
    cols[2].table(
        [
            {"Other events": label, "Events": count}
            for label, count in counts.items()
            if label not in STANDARD_LABELS
        ]
    )
    if reviews:
        decisions = Counter(record["action"] for record in reviews)
        st.caption(
            "Local review history · "
            + " · ".join(f"{action}: {count}" for action, count in sorted(decisions.items()))
        )
    format_ = st.radio("Export format", ("CSV", "JSON"), horizontal=True)
    suffix = format_.lower()
    mime = "text/csv" if format_ == "CSV" else "application/json"
    buttons = st.columns(2)
    buttons[0].download_button(
        "Export visible events",
        export(rows, format_),
        f"pattern-events.{suffix}",
        mime,
        on_click="ignore",
    )
    buttons[1].download_button(
        "Export series review history",
        export(reviews, format_),
        f"pattern-reviews.{suffix}",
        mime,
        on_click="ignore",
    )
