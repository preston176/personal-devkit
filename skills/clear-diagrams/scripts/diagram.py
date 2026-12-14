"""Clear diagrams in one house style: maroon outlines, numbered badges, short plain labels.

Import this file (sys.path.insert to this folder) and use:
    Canvas            freeform drawing for overview / architecture diagrams
    sequence(...)     a numbered sequence diagram from a list of steps
    chain([...])      a vertical flowchart mixing steps and yes/no checks (decision_chain() is a shorthand)
    render(canvas, out_png)   -> PNG (via headless Chrome) + SVG next to it

Run `python3 diagram.py` to regenerate the examples in ../examples.
"""
import html
import os
import shutil
import subprocess
import tempfile

# ---- style tokens (keep in sync with SKILL.md) ----
MAROON = "#7B1E2B"      # outlines, titles, badges
FILL = "#F6E9EA"        # people / outside parties
PANEL = "#FBF8F7"       # the system being explained
INK = "#1F1F1F"         # main text
SUB = "#4A4A4A"         # subtitles, arrow labels
LINE = "#3A3A3A"        # arrows
GRAY = "#D9D9D9"        # inner boxes, "nothing happens" outcomes
FONT = 'font-family="Arial, Helvetica, sans-serif"'
KINDS = {"person": FILL, "system": PANEL, "store": "#FFFFFF", "quiet": PANEL}


class Canvas:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    # text: a string or list of lines; anchor "start" | "middle" | "end"
    def text(self, x, y, lines, size=13, color=SUB, bold=False, anchor="middle", gap=4):
        if isinstance(lines, str):
            lines = [lines]
        b = ' font-weight="bold"' if bold else ""
        for i, t in enumerate(lines):
            self.o.append(f'<text x="{x}" y="{y + i * (size + gap)}" {FONT} font-size="{size}"{b} '
                          f'fill="{color}" text-anchor="{anchor}">{html.escape(t)}</text>')

    def box(self, x, y, w, h, title=None, sub=(), kind="store", rx=10, title_y=None, title_size=15):
        """kind: person (filled), system (panel), store (white), quiet (gray outline: a no-op outcome)."""
        stroke, sw = (GRAY, 1.4) if kind == "quiet" else (MAROON, 1.6)
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{KINDS[kind]}" '
                      f'stroke="{stroke}" stroke-width="{sw}"/>')
        if title:
            sub = [sub] if isinstance(sub, str) else list(sub)
            ty = title_y if title_y is not None else y + h / 2 - len(sub) * 9 + 5
            self.text(x + w / 2, ty, title, size=title_size, color=MAROON, bold=True)
            if sub:
                self.text(x + w / 2, ty + 22, sub, size=13, color=SUB)

    def inner(self, x, y, w, h, title, sub=()):
        """A part inside a system box (gray outline, smaller title)."""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#FFFFFF" stroke="{GRAY}" stroke-width="1.2"/>')
        sub = [sub] if isinstance(sub, str) else list(sub)
        ty = y + h / 2 - len(sub) * 9 + 5
        self.text(x + w / 2, ty, title, size=13.5, color=MAROON, bold=True)
        if sub:
            self.text(x + w / 2, ty + 21, sub, size=12.5, color=SUB)

    def diamond(self, cx, cy, hw, hh, lines):
        self.o.append(f'<polygon points="{cx},{cy-hh} {cx+hw},{cy} {cx},{cy+hh} {cx-hw},{cy}" fill="#FFFFFF" '
                      f'stroke="{MAROON}" stroke-width="1.6"/>')
        lines = [lines] if isinstance(lines, str) else lines
        self.text(cx, cy - (len(lines) - 1) * 8.5 + 5, lines, size=13.5, color=INK, bold=True)

    def arrow(self, points, dashed=False):
        """Right-angle polyline; arrowhead at the last point. Dashed = later, optional or a reply."""
        d = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="6,5"' if dashed else ""
        self.o.append(f'<polyline points="{d}" fill="none" stroke="{LINE}" stroke-width="1.6"{dash} marker-end="url(#arrow)"/>')

    def badge(self, x, y, n):
        """Numbered step marker. Put it ON the arrow it numbers, away from labels."""
        self.o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{MAROON}"/>')
        self.text(x, y + 4.5, str(n), size=12.5 if n < 10 else 11.5, color="#FFFFFF", bold=True)

    def band(self, y, text, x=20, w=None):
        """Full-width divider, e.g. 'one business day later'."""
        w = w or self.w - 2 * x
        self.o.append(f'<rect x="{x}" y="{y-16}" width="{w}" height="30" rx="6" fill="{PANEL}" stroke="{GRAY}"/>')
        self.text(x + w / 2, y + 4, text, color=MAROON, bold=True)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
                f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker></defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>' + "".join(self.o) + "</svg>")


def sequence(lanes, steps, gap=162, margin=85):
    """lanes: [("Customer", "person"), ("Mailbox Listener", "system"), ...]
    steps, numbered automatically in order:
        ("msg", from_lane, to_lane, "label")            solid arrow (an action)
        ("reply", from_lane, to_lane, "label")          dashed arrow (an answer / return)
        ("self", lane, "label")                          a lane doing something internally
        ("band", "one business day later")               full-width time divider (not numbered)
        ("group", "if still missing", [steps...])        dashed frame around alternative steps
    Lane names in steps must match `lanes`. Keep labels under ~30 characters."""
    idx = {name: i for i, (name, _) in enumerate(lanes)}
    X = [margin + i * gap for i in range(len(lanes))]
    c = Canvas(2 * margin + (len(lanes) - 1) * gap, 0)
    for (name, kind), x in zip(lanes, X):
        c.box(x - 72, 15, 144, 46, name, kind=kind, title_size=14)
    back = len(c.o)  # frames and lifelines are inserted here, behind everything else
    state = {"y": 100, "n": 0}

    def run(items):
        for s in items:
            y = state["y"]
            if s[0] in ("msg", "reply"):
                a, b = X[idx[s[1]]], X[idx[s[2]]]
                sgn = 1 if b > a else -1
                state["n"] += 1
                c.arrow([(a + sgn * 3, y), (b - sgn * 4, y)], dashed=s[0] == "reply")
                c.badge(a + sgn * 16, y, state["n"])
                c.text(a + sgn * 34, y - 7, s[3], color=INK, anchor="start" if sgn > 0 else "end")
                state["y"] += 46
            elif s[0] == "self":
                x = X[idx[s[1]]]
                state["n"] += 1
                c.arrow([(x + 3, y - 10), (x + 50, y - 10), (x + 50, y + 12), (x + 6, y + 12)])
                c.badge(x + 16, y - 10, state["n"])
                c.text(x + 58, y + 5, s[2], color=INK, anchor="start")
                state["y"] += 52
            elif s[0] == "band":
                c.band(y, s[1])
                state["y"] += 52
            elif s[0] == "group":
                top = y - 14
                state["y"] += 34
                run(s[2])
                used = [X[idx[t[1]]] for t in s[2]] + [X[idx[t[2]]] for t in s[2] if t[0] in ("msg", "reply")]
                lo, hi = min(used) - 60, max(used) + 60
                c.o.insert(back, f'<rect x="{lo}" y="{top}" width="{hi - lo}" height="{state["y"] - top - 18}" rx="6" '
                                 f'fill="#FFFFFF" stroke="{GRAY}" stroke-dasharray="4,3"/>')
                c.text(lo + 10, top + 16, s[1], size=12, color=MAROON, bold=True, anchor="start")
                state["y"] += 8

    run(steps)
    c.h = state["y"] + 5
    for x in X:
        c.o.insert(back, f'<line x1="{x}" y1="61" x2="{x}" y2="{c.h - 10}" stroke="#BDBDBD" stroke-width="1.2" stroke-dasharray="4,4"/>')
    return c


def chain(nodes):
    """A straight vertical flowchart. Each node is a dict, drawn top to bottom:
        {"start": "New email arrives", "sub": "in info@ or support@"}       entry point, no badge
        {"step": "Alert posted", "sub": "in Teams", "kind": "person"}      numbered step (kind default "store")
        {"check": ["Already a contact", "in HubSpot?"], "exit": "Skip", "exit_sub": "nothing to do"}
            numbered yes/no question: "yes" leaves right into a quiet box, "no" continues down
        any node may add "via": "one business day later" to label the arrow coming into it."""
    cx, sx, w = 190, 620, 755
    c, y, n, prev_check = Canvas(w, 0), 20, 0, False
    for i, nd in enumerate(nodes):
        if i:
            c.arrow([(cx, y), (cx, y + 34)])
            if prev_check:
                c.text(cx + 12, y + 22, "no", anchor="start", bold=True)
            if nd.get("via"):
                c.text(cx - 12 if prev_check else cx + 12, y + 22, nd["via"], anchor="end" if prev_check else "start",
                       color=MAROON, bold=True)
            y += 34
        if "check" in nd:
            n += 1
            cy = y + 50
            c.diamond(cx, cy, 150, 50, nd["check"]); c.badge(cx - 124, cy - 31, n)
            c.arrow([(cx + 150, cy), (sx - 115, cy)]); c.text((cx + 150 + sx - 115) / 2, cy - 8, "yes", bold=True)
            c.box(sx - 115, cy - 32, 230, 64, nd.get("exit", "Skip"), nd.get("exit_sub", ()), kind="quiet")
            y += 100
        else:
            is_start = "start" in nd
            c.box(cx - 170, y, 340, 62, nd["start"] if is_start else nd["step"], nd.get("sub", ()),
                  kind="person" if is_start else nd.get("kind", "store"))
            if not is_start:
                n += 1
                c.badge(cx - 170, y, n)
            y += 62
        prev_check = "check" in nd
    c.h = y + 20
    return c


def decision_chain(start, first, checks, ends):
    """Shorthand for chain(): start -> first step -> yes/no checks -> end steps."""
    return chain([{"start": start[0], "sub": start[1]}, {"step": first[0], "sub": first[1]}]
                 + [{"check": q, "exit": t, "exit_sub": s} for q, t, s in checks]
                 + [{"step": t, "sub": s, "kind": "person"} for t, s in ends])


CHROME = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chrome"]


def render(canvas, out_png, scale=3):
    """Write <out>.svg and a crisp <out>.png (scale x). PNG needs Chrome; SVG always works."""
    svg = canvas.svg()
    out_png = os.path.abspath(out_png)
    with open(out_png[:-4] + ".svg", "w") as f:
        f.write(svg)
    chrome = next((p for p in CHROME if os.path.exists(p) or shutil.which(p)), None)
    if not chrome:
        raise SystemExit("No Chrome found: SVG written, convert it to PNG another way.")
    with tempfile.TemporaryDirectory() as tmp:
        page = os.path.join(tmp, "d.html")
        with open(page, "w") as f:
            f.write(f'<html><body style="margin:0">{svg}</body></html>')
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/p",
                        f"--force-device-scale-factor={scale}", f"--window-size={canvas.w},{canvas.h}",
                        f"--screenshot={out_png}", f"file://{page}"], check=True, capture_output=True, timeout=60)
    return out_png


if __name__ == "__main__":  # regenerate examples
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples")
    seq = sequence(
        [("Customer", "person"), ("Shared inbox", "store"), ("Mailbox Listener", "system"),
         ("HubSpot", "store"), ("Teams channel", "person"), ("Team member", "person")],
        [("msg", "Customer", "Shared inbox", "sends an email"),
         ("msg", "Mailbox Listener", "Shared inbox", "checks for new emails"),
         ("reply", "Shared inbox", "Mailbox Listener", "sender, subject, time only"),
         ("self", "Mailbox Listener", "applies the skip rules"),
         ("msg", "Mailbox Listener", "HubSpot", "is this a contact?"),
         ("reply", "HubSpot", "Mailbox Listener", "not found"),
         ("msg", "Mailbox Listener", "Teams channel", "posts the alert"),
         ("msg", "Team member", "HubSpot", "adds the contact"),
         ("band", "one business day later"),
         ("msg", "Mailbox Listener", "HubSpot", "is the sender a contact now?"),
         ("group", "if still missing", [("reply", "HubSpot", "Mailbox Listener", "not found"),
                                         ("msg", "Mailbox Listener", "Teams channel", "one reminder")])])
    flow = decision_chain(
        ("New email arrives", "in info@ or support@"), ("The Listener checks", "both inboxes every 5 minutes"),
        [(["From a colleague?"], "Skip", "internal email"),
         (["Already a contact", "in HubSpot?"], "Skip", "nothing to do")],
        [("Alert posted", "in the Teams channel")])
    for name, cv in (("sequence", seq), ("flowchart", flow)):
        print(render(cv, os.path.join(here, f"{name}.png")))
