"""Everything the demo app shows about one report, in one place: parsed fields, T and N, which
criteria it meets, and the stretches of text that the decision came from.

Same rules as script 05 (criteria.row on the report, criteria.gdc_row on the GDC labels), so the
app and the README numbers cannot drift apart.
"""
import html

from .criteria import CRITERIA, INFO, extract_tnm, gdc_row, row
from .parse import parse


def evaluate(project, text):
    """{"parsed", "row", "tnm_pos", "met": {criterion: evidence}} for one report."""
    parsed = parse(text)
    r = row(project, parsed)
    _, _, pos = extract_tnm(parsed)
    met = {name: ev for name, fn in CRITERIA.items() if (ev := fn(r))}
    return dict(parsed=parsed, row=r, tnm_pos=pos, met=met)


def gdc_decision(name, g):
    """True/False from the GDC labels, or None if GDC cannot judge this patient (as script 05)."""
    _, project, needs = INFO[name]
    truth = gdc_row(g)
    if truth["project"] != project or any(truth[k] is None for k in needs):
        return None
    return bool(CRITERIA[name](truth))


def spans(text, result, evidence=None):
    """(start, end) stretches to highlight: the staging words the T came from, and each evidence value."""
    out = []
    pos = result["tnm_pos"]
    if pos is not None:
        end = text.find(". ", pos)
        out.append((pos, min(end if end > 0 else len(text), pos + 60)))
    for v in (evidence or {}).values():
        i = text.find(v) if isinstance(v, str) and len(v) > 2 else -1
        if i >= 0:
            out.append((i, i + len(v)))
    out.sort()
    merged = []
    for s, e in out:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(e, merged[-1][1]))
        else:
            merged.append((s, e))
    return merged


def highlight_html(text, marks):
    """Report text as HTML with <mark> around each span. Everything else is escaped."""
    parts, last = [], 0
    for s, e in marks:
        parts += [html.escape(text[last:s]), "<mark>", html.escape(text[s:e]), "</mark>"]
        last = e
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def excerpts_html(text, marks, context=160):
    """Only the highlighted stretches, each with some text around it, joined by an ellipsis.
    Real reports run to thousands of characters; this shows the reason without the scrolling."""
    if not marks:
        return ""
    windows = []
    for s, e in marks:
        a, b = max(0, s - context), min(len(text), e + context)
        if windows and a <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(b, windows[-1][1]))
        else:
            windows.append((a, b))
    parts = []
    for a, b in windows:
        inner = [(max(s, a) - a, min(e, b) - a) for s, e in marks if s < b and e > a]
        parts.append(("… " if a > 0 else "") + highlight_html(text[a:b], inner) + (" …" if b < len(text) else ""))
    return "<br><br>".join(parts)
