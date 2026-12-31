#!/usr/bin/env python3
"""Draws the animated panels on this GitHub profile.

    python3 scripts/build_panels.py                    read GitHub, then redraw everything
    python3 scripts/build_panels.py --data file.json   redraw from a saved copy of the data

.github/workflows/refresh.yml runs this once a day. It only needs Python and the
GitHub CLI, and both are already installed on GitHub's runners.

To change a project card, edit its function near the bottom, and its alt text in README.md.
To change the colours, edit THEMES.
"""
import argparse
import datetime as dt
import json
import math
import pathlib
import re
import subprocess

LOGIN = "sourav0299"
NAME = "SOURAV KUMAR"
ROLE = "Full-stack software developer"
SHORT_ROLE = "Full-stack developer"  # shown on phones
ROOT = pathlib.Path(__file__).resolve().parent.parent

# One accent, GitHub's own blue, so the panels match the links around them.
# "years" and "levels" run from least to most.
THEMES = {
    "dark": {
        "ink": "#f0f6fc", "soft": "#9198a1", "line": "#3d444d", "panel": "#151b23", "empty": "#1b222b",
        "accent": "#4493f8", "flash": "#f0f6fc",
        "years": ["#1158c7", "#1f6feb", "#388bfd", "#79c0ff", "#cae8ff"],
        "levels": ["#0d419d", "#1f6feb", "#58a6ff", "#a5d6ff"],
    },
    "light": {
        "ink": "#1f2328", "soft": "#59636e", "line": "#d1d9e0", "panel": "#f6f8fa", "empty": "#e9edf1",
        "accent": "#0969da", "flash": "#0a3069",
        "years": ["#54aeff", "#218bff", "#0969da", "#0550ae", "#0a3069"],
        "levels": ["#54aeff", "#218bff", "#0550ae", "#0a3069"],
    },
}
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'


# --------------------------------------------------------------------------- data

def ask_github(query):
    done = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit("GitHub did not answer: " + done.stderr.strip())
    return json.loads(done.stdout)["data"]["user"]


def fetch():
    """Public data only: contribution counts by day, and languages in public repositories."""
    user = ask_github(
        'query{user(login:"%s"){createdAt repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC)'
        "{nodes{name languages(first:20){edges{size node{name}}}}}}}" % LOGIN)
    joined = dt.date.fromisoformat(user["createdAt"][:10])
    today = dt.datetime.now(dt.timezone.utc).date()
    calendars = ask_github('query{user(login:"%s"){%s}}' % (LOGIN, " ".join(
        'y%d:contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z")'
        "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}" % (y, y, y)
        for y in range(joined.year, today.year + 1))))
    days = {}
    for year in calendars.values():
        for week in year["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                if d["date"] <= today.isoformat():
                    days[d["date"]] = d["contributionCount"]
    languages = {}
    for repo in user["repositories"]["nodes"]:
        if repo["name"] == LOGIN:
            continue  # this repository, where the only code is this script
        for edge in repo["languages"]["edges"]:
            languages[edge["node"]["name"]] = languages.get(edge["node"]["name"], 0) + edge["size"]
    return {"joined": joined.isoformat(), "days": days, "languages": languages}


class History:
    """The numbers the panels need, worked out once."""

    def __init__(self, data):
        self.joined = dt.date.fromisoformat(data["joined"])
        self.today = dt.date.fromisoformat(max(data["days"]))
        count = (self.today - self.joined).days + 1
        self.dates = [self.joined + dt.timedelta(i) for i in range(count)]
        self.count = [data["days"].get(d.isoformat(), 0) for d in self.dates]
        self.on = dict(zip(self.dates, self.count))
        self.total = sum(self.count)
        self.last_year = sum(self.count[-365:])
        self.active = sum(1 for c in self.count[-365:] if c)
        self.streak = run = 0
        for c in self.count:
            run = run + 1 if c else 0
            self.streak = max(self.streak, run)
        self.weeks = [(self.dates[i], sum(self.count[i:i + 7])) for i in range(0, count, 7)]
        size = sum(data["languages"].values()) or 1
        self.language, most = max(data["languages"].items(), key=lambda kv: kv[1], default=("Code", 0))
        self.share = round(100 * most / size)


# --------------------------------------------------------------------------- lettering
# A single-stroke alphabet drawn for this page. Every line sits at 0, 45 or 90 degrees,
# like a circuit trace. Each glyph is (width, path) on a grid where capitals are 6 tall.

GLYPHS = {
    "A": (4, "M0 6V1.5L1.5 0H2.5L4 1.5V6M0 3.9H4"),
    "B": (4, "M0 3H3L4 2V1L3 0H0V6H3L4 5V4L3 3"),
    "C": (4, "M4 0H1L0 1V5L1 6H4"),
    "D": (4, "M0 0H2.5L4 1.5V4.5L2.5 6H0Z"),
    "E": (3.6, "M3.6 0H0V6H3.6M0 3H3"),
    "F": (3.6, "M3.6 0H0V6M0 3H3"),
    "G": (4, "M4 0H1L0 1V5L1 6H4V3.2H2.3"),
    "H": (4, "M0 0V6M4 0V6M0 3H4"),
    "I": (0, "M0 0V6"),
    "J": (3.4, "M3.4 0V5L2.4 6H0"),
    "K": (3.6, "M0 0V6M3.6 0L.6 3L3.6 6M0 3H.6"),
    "L": (3.4, "M0 0V6H3.4"),
    "M": (5, "M0 6V0L2.5 2.5L5 0V6"),
    "N": (4, "M0 6V0L3.7 3.7M4 0V6"),
    "O": (4, "M2 0H3L4 1V5L3 6H1L0 5V1L1 0Z"),
    "P": (4, "M0 6V0H3L4 1V2.6L3 3.6H0"),
    "Q": (4, "M1 0H3L4 1V5L3 6H1L0 5V1ZM2.4 4.4L4.4 6.4"),
    "R": (4, "M0 6V0H3L4 1V2.2L3 3.2H0M1.5 3.5L4 6"),
    "S": (4, "M4 0H1L0 1V2L1 3H3L4 4V5L3 6H0"),
    "T": (4, "M0 0H4M2 0V6"),
    "U": (4, "M0 0V5L1 6H3L4 5V0"),
    "V": (4, "M0 0V4L2 6L4 4V0"),
    "W": (5, "M0 0V6L2.5 3.5L5 6V0"),
    "X": (4, "M0 0V1L4 5V6M4 0V1L0 5V6"),
    "Y": (4, "M0 0V1L2 3L4 1V0M2 3V6"),
    "Z": (4, "M0 0H4V1L0 5V6H4"),
    "0": (4, "M1 0H3L4 1V5L3 6H1L0 5V1Z"),
    "1": (1.2, "M0 1.2L1.2 0V6"),
    "2": (4, "M0 0H3L4 1V2L0 6H4"),
    "3": (4, "M0 0H3L4 1V2L3 3H1M3 3L4 4V5L3 6H0"),
    "4": (4, "M3 6V0L0 3V4H4"),
    "5": (4, "M4 0H0V3H3L4 4V5L3 6H0"),
    "6": (4, "M4 0H1L0 1V5L1 6H3L4 5V4L3 3H0"),
    "7": (4, "M0 0H4V1L2 3V6"),
    "8": (4, "M1 3L0 2V1L1 0H3L4 1V2L3 3H1L0 4V5L1 6H3L4 5V4L3 3"),
    "9": (4, "M4 3H1L0 2V1L1 0H3L4 1V5L3 6H0"),
    ",": (.5, "M.5 5.7V6.1L0 6.6"),
    ".": (0, "M0 5.5V6.4"),
    "-": (2, "M0 3H2"),
    "%": (5.6, "M.2 5.6L5.4 .4M0 0H1.9V1.9H0ZM3.7 4.1H5.6V6H3.7Z"),
}


def num(v):
    s = "%.1f" % v
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def letters(text, x, top, unit, gap=1.95, space=3.7):
    """Place each character. Returns [(path data, left, right)] and the right-hand edge."""
    out, first = [], True
    for ch in text:
        if ch == " ":
            x += (space - gap) * unit
            continue
        width, path = GLYPHS[ch]
        x += 0 if first else gap * unit
        first = False

        def place(m):
            v = [float(p) for p in re.findall(r"-?\d*\.?\d+", m.group(2))]
            if m.group(1) == "H":
                return "H" + num(x + v[0] * unit)
            if m.group(1) == "V":
                return "V" + num(top + v[0] * unit)
            return m.group(1) + num(x + v[0] * unit) + " " + num(top + v[1] * unit)
        d = re.sub(r"Z", "Z", re.sub(r"([MLHV])([^MLHVZ]*)", place, path))
        out.append((d, x, x + width * unit))
        x += width * unit
    return out, x


def trimmed(paths, x, top, width, unit, weight, show="", drop=0.0):
    """Lettering inside its own window, which trims every stroke flat at the cap line and baseline."""
    pad, side = unit * weight / 2, unit * (weight / 2 + .35)
    w, h = width + 2 * side, 6 * unit + 2 * pad + drop
    return '<svg%s x="%s" y="%s" width="%s" height="%s" viewBox="%s %s %s %s">%s</svg>' % (
        ' class="%s"' % show if show else "", num(x - side), num(top - pad), num(w), num(h), num(-side), num(-pad), num(w), num(h), paths)


def lettering(text, x, top, unit, tone="", weight=.92, anchor="start", show=""):
    """One line of lettering as a single path."""
    placed, width = letters(text, 0, 0, unit)
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    path = '<path class="v %s" stroke-width="%s" d="%s"/>' % (tone, num(unit * weight), "".join(d for d, _, _ in placed))
    return trimmed(path, x, top, width, unit, weight, show, unit * 1.2 if "," in text else 0)


# --------------------------------------------------------------------------- drawing helpers

def words(x, y, size, text, cls="ink", extra=""):
    text = text.replace("&", "&amp;").replace("<", "&lt;")
    return '<text class="%s" x="%s" y="%s" font-size="%s"%s>%s</text>' % (cls, num(x), num(y), num(size), extra, text)


def cut_box(x, y, w, h, cut):
    """A rectangle with its top-left and bottom-right corners cut at 45 degrees."""
    return "M%s %sH%sV%sL%s %sH%sV%sZ" % tuple(num(v) for v in (
        x + cut, y, x + w, y + h - cut, x + w - cut, y + h, x, y + cut))


def frames(name, seconds, steps):
    """CSS keyframes written in seconds instead of percentages."""
    return "@keyframes %s{%s}" % (name, "".join(
        "%s%%{%s}" % (("%.2f" % (100 * t / seconds)).rstrip("0").rstrip("."), css) for t, css in steps))


def polyline_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def path_of(points):
    return "M" + "L".join(num(x) + " " + num(y) for x, y in points)


def svg(w, h, title, c, style, body, defs="", top=0):
    """A finished picture, w wide, running from "top" down to h."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {top} {w} {tall}" width="{w}" height="{tall}" role="img">'
        "<title>{title}</title>{defs}<style>"
        "text{{font-family:{sans}}}.ink{{fill:{ink}}}.soft{{fill:{soft}}}.accent{{fill:{accent}}}"
        ".v{{fill:none;stroke:{ink};stroke-linejoin:miter;stroke-linecap:square}}.v.dim{{stroke:{soft}}}.v.hue{{stroke:{accent}}}"
        ".small{{display:none}}@media (max-width:480px){{.small{{display:inline}}.big{{display:none}}}}"
        "{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n"
    ).format(w=w, top=top, tall=h - top, title=title, defs="<defs>%s</defs>" % defs if defs else "", sans=SANS,
             ink=c["ink"], soft=c["soft"], accent=c["accent"], style=style, body=body)


def blend(colors, count):
    """Stretch a short colour ramp to this many steps."""
    rgb = [[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in colors]
    out = []
    for k in range(count):
        t = k * (len(rgb) - 1) / (count - 1)
        i = min(int(t), len(rgb) - 2)
        out.append("#" + "".join("%02x" % round(a + (b - a) * (t - i)) for a, b in zip(rgb[i], rgb[i + 1])))
    return out


# --------------------------------------------------------------------------- the ring

def ring(h, c):
    """The name inside a ring of bars. One bar is one week on GitHub, oldest to newest, clockwise."""
    W, H, CX, CY = 846, 396, 423, 195
    PITCH, DIST, HALF = 23, 3.4, 370  # camera angle, camera distance, half the ring's width on screen
    TALL, WIDE, LIFT = .285, 520, 31  # tallest bar, width of the name, how far the name sits above the centre
    sp, cp = math.sin(math.radians(PITCH)), math.cos(math.radians(PITCH))

    def raw(angle, r=1.0, z=0.0):
        x, y = -math.sin(angle) * r, -math.cos(angle) * r
        depth = DIST + y * cp - z * sp
        return x / depth, -(y * sp + z * cp) / depth, depth
    zoom = HALF / max(raw(a / 100)[0] for a in range(628))

    def at(angle, r=1.0, z=0.0):
        x, y, depth = raw(angle, r, z)
        return CX + zoom * x, CY + zoom * y, depth

    gap, count = math.radians(20), len(h.weeks)
    span = 2 * math.pi - gap
    angle = lambda t: gap / 2 + t * span
    tallest = max(1, max(total for _, total in h.weeks))
    shades = blend(c["years"], 9)

    # Bars, furthest first so that nearer ones overlap them. Newer weeks are brighter.
    LAP, RUN, START = 13.0, 8.6, 2.5
    bars, taken = [], []
    for i, (_, total) in enumerate(h.weeks):
        if not total:
            continue
        t = (i + .5) / count
        a, half, z = angle(t), .31 * span / count, .008 + TALL * total / tallest
        quad = [at(a - half), at(a + half), at(a + half, z=z), at(a - half, z=z)]
        bars.append((quad[0][2], t, path_of([(x, y) for x, y, _ in quad]) + "Z"))
        taken.append((min(q[0] for q in quad), min(q[1] for q in quad), max(q[0] for q in quad), max(q[1] for q in quad)))
    bars.sort(key=lambda b: -b[0])
    body = '<path class="off" fill="%s" d="%s"/>' % (c["line"], "".join(d for _, _, d in bars))
    body += "".join('<path class="b y%d" style="animation-delay:%.2fs" d="%s"/>' % (int(t * len(shades)), .15 + 1.7 * t, d)
                   for _, t, d in bars)
    body += "".join('<path class="p" style="animation-delay:%.2fs" d="%s"/>' % (START + RUN * t, d) for _, t, d in bars)

    # The track the bars stand on, with a tick for every month. Ticks fade with distance.
    circle = lambda r: path_of([at(gap / 2 + span * k / 120, r)[:2] for k in range(121)])
    ticks, flags, labels = [""] * 4, "", ""
    edge = [at(gap / 2 + span * k / 240, r)[:2] for k in range(241) for r in (1, 1.055)]

    def free(x, y):
        """Can a year be centred on x, with its top at y, without touching the ring, a bar or another year?"""
        x0, y0, x1, y1 = x - 24, y - 3, x + 24, y + 14
        return (x0 >= 0 and x1 <= W and not any(x0 < px < x1 and y0 < py < y1 for px, py in edge)
                and not any(x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0 for bx0, by0, bx1, by1 in taken))
    total_days = (h.today - h.joined).days or 1
    d = dt.date(h.joined.year, h.joined.month, 1)
    while True:
        d = dt.date(d.year + d.month // 12, d.month % 12 + 1, 1)
        if d > h.today:
            break
        t = (d - h.joined).days / total_days
        a, new_year = angle(t), d.month == 1 and t < .95
        p, q = at(a, 1.03)[:2], at(a, 1.1 if new_year else 1.055)[:2]
        near = int(1.999 + 1.999 * math.cos(a))
        if near:
            ticks[near] += "M%s %sL%s %s" % tuple(num(v) for v in p + q)
        if not new_year:
            continue
        # A flag standing on the track, or a label below the tick when the year is on the near side.
        above = [(x, y - 17, (x, y)) for x, y, _ in (at(a, z=z / 100) for z in range(20, 42, 3))]
        below = [(min(max(x, 24), W - 24), y + 7, None) for x, y, _ in (at(a, r) for r in (1.1, 1.14, 1.18))]
        for x, y, pole in above + below if math.cos(a) < .2 else below + above:
            if free(x, y):
                labels += lettering(str(d.year), x, y, 1.8, "dim", weight=.86, anchor="middle")
                flags += path_of([at(a)[:2], pole]) if pole else ""
                taken.append((x - 24, y - 3, x + 24, y + 14))
                break
    # The ring opens at the front, where the first week meets this one.
    (sx, sy, _), (ex, ey, _) = at(angle(0), 1.015), at(angle(1), 1.015)
    labels += lettering(str(h.joined.year), sx + 14, sy - 5.4, 1.8, "dim", weight=.86)
    labels += lettering("NOW", ex - 14, ey - 5.4, 1.8, weight=.86, anchor="end")

    # The name, and the pulse that runs through the years and lights it up.
    unit, zoomed = WIDE / letters(NAME, 0, 0, 1)[1], 1.14
    top, left = CY - LIFT - 3 * unit, CX - WIDE / 2
    placed, _ = letters(NAME, 0, 0, unit)
    unlit = '<path class="v dim off" stroke-width="%s" d="%s"/>' % (num(unit * .94), "".join(d for d, _, _ in placed))
    name = trimmed(unlit + "".join(
        '<path class="v n" pathLength="1" stroke-width="%s" style="animation-delay:%.2fs,%.2fs" d="%s"/>' % (
            num(unit * .94), .25 + i * .06, START + RUN + .45 + abs((l + r - WIDE) / 2) * .0011, d)
        for i, (d, l, r) in enumerate(placed)), left, top, WIDE, unit, .94)
    role = lettering(ROLE.upper(), left, top + 6 * unit + 24, 2.5, weight=.86, show="big")
    role += words(CX - WIDE / 2 * zoomed - 5, top + 6 * unit + 64, 34, SHORT_ROLE, "ink small", ' font-weight="600"')
    head = []
    for k in range(41):
        x, y, depth = at(angle(k / 40))
        head.append((RUN * k / 40, "transform:translate(%spx,%spx) scale(%.2f);opacity:1" % (num(x), num(y), 2.6 / depth)))
    under = "transform:translate(%spx,%spx) scale(.8);opacity:" % (num(CX), num(top + 6 * unit + 12))
    head += [(RUN + .45, under + "1"), (RUN + .6, under + "0"), (LAP, "opacity:0")]
    style = (
        "".join(".y%d{fill:url(#g%d)}" % (i, i) for i in range(len(shades)))
        + ".b{transform-box:fill-box;transform-origin:50%% 100%%;animation:rise .9s cubic-bezier(.16,1,.3,1) both}"
          ".off{opacity:0;animation:off 2.6s linear both}"
          ".p{fill:%s;opacity:0;animation:pulse %ss linear infinite}"
          ".n{stroke-dasharray:1 1.1;animation:draw 1.1s cubic-bezier(.3,0,.2,1) both,surge %ss linear infinite}"
          ".h{fill:%s;opacity:0;animation:head %ss linear %ss infinite}"
          "@media (max-width:480px){.name{transform:translateY(16px) scale(%s);transform-origin:%spx %spx}}" % (
              c["flash"], num(LAP), num(LAP), c["flash"], num(LAP), num(START), zoomed, num(CX), num(top + 6 * unit))
        + "@keyframes off{0%,70%{opacity:.6}to{opacity:0}}@keyframes rise{from{transform:scaleY(0)}}@keyframes draw{from{stroke-dashoffset:1.05}to{stroke-dashoffset:0}}"
        + frames("pulse", LAP, [(0, "opacity:0"), (.08, "opacity:.95"), (1.5, "opacity:0"), (LAP, "opacity:0")])
        + frames("surge", LAP, [(0, "stroke:" + c["ink"]), (.12, "stroke:" + c["accent"]), (1.5, "stroke:" + c["ink"]), (LAP, "stroke:" + c["ink"])])
        + frames("head", LAP, head))
    defs = "".join(
        '<linearGradient id="g%d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
        '<stop offset="1" stop-color="%s" stop-opacity=".22"/></linearGradient>' % (i, col, col)
        for i, col in enumerate(shades))
    defs += ('<radialGradient id="floor"><stop offset="0" stop-color="{a}" stop-opacity=".16"/>'
             '<stop offset="1" stop-color="{a}" stop-opacity="0"/></radialGradient>').format(a=c["accent"])
    line = '<path%s fill="none" stroke="%s" stroke-width="1.2"%s d="%s"/>'
    body = (
        '<ellipse cx="%d" cy="%d" rx="340" ry="%d" fill="url(#floor)"/>' % (CX, CY + 20, 340 * sp * .92)
        + line % ("", c["line"], "", circle(1) + circle(1.03))
        + "".join(line % ("", c["soft"], ' opacity="%s"' % (i / 3 if i == 3 else (.0, .35, .7)[i]), t) for i, t in enumerate(ticks) if t)
        + (line % (' class="big"', c["soft"], "", flags) if flags else "")
        + body + role + '<g class="name">%s</g>' % name
        + '<path class="h" d="M0-5L5 0L0 5L-5 0Z"/>' + '<g class="big">%s</g>' % labels)
    title = "%s, %s. The name sits inside a ring of %d bars, one for each week on GitHub from %s to now. %s contributions in total." % (
        NAME.title(), ROLE.lower(), count, h.joined.strftime("%B %Y"), "{:,}".format(h.total))
    return svg(W, H, title, c, style, body, defs, math.floor(min(y0 for _, y0, _, _ in taken)) - 8)


# --------------------------------------------------------------------------- the board

def board(h, c):
    """Four numbers, then the last 26 weeks as a board that a light trail rides across."""
    W, H, TOP, STEP, SIZE, COLS = 846, 390, 156, 32.5, 26, 26
    sunday = h.today - dt.timedelta((h.today.weekday() + 1) % 7)
    start = sunday - dt.timedelta(weeks=COLS - 1)
    counts = {(col, row): h.on.get(start + dt.timedelta(col * 7 + row), 0)
              for col in range(COLS) for row in range(7) if start + dt.timedelta(col * 7 + row) <= h.today}
    ranked = sorted(n for n in counts.values() if n) or [1]
    steps = [ranked[len(ranked) * q // 4] for q in (1, 2, 3)]
    level = {spot: 1 + sum(n > s for s in steps) if n else 0 for spot, n in counts.items()}
    left = (W - (COLS * STEP - (STEP - SIZE))) / 2
    centre = lambda col, row: (left + col * STEP + SIZE / 2, TOP + row * STEP + SIZE / 2)

    # Ride up one week and down the next, turning at the last active day.
    active = [(col, rows[0], rows[-1]) for col in range(COLS)
              if (rows := [r for r in range(7) if level.get((col, r))])]
    if not active:
        active = [(0, 3, 3), (COLS - 1, 3, 3)]
    down, row = True, active[0][1]
    route = [(-2, row), (active[0][0], row)]
    for i, (col, hi, lo) in enumerate(active):
        nxt = active[i + 1] if i + 1 < len(active) else (col, hi, lo)
        row = max(lo, nxt[2]) if down else min(hi, nxt[1])
        route += [(col, row), (nxt[0], row)]
        down = not down
    route.append((COLS + 1, row))
    corners = [centre(*p) for p in route]
    corners = [p for i, p in enumerate(corners) if i == 0 or p != corners[i - 1]]
    turn, points = 9, [corners[0]]
    for a, b, z in zip(corners, corners[1:], corners[2:]):
        pull = lambda q: (b[0] + (q[0] - b[0]) * turn / math.dist(b, q), b[1] + (q[1] - b[1]) * turn / math.dist(b, q))
        straight = (a[0] == b[0] == z[0]) or (a[1] == b[1] == z[1])
        points += [b] if straight else [pull(a), pull(z)]
    points.append(corners[-1])

    def reached(x, y):
        """How far along the trail this square is."""
        best, gone = (1e9, 0), 0
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            seg = math.dist((ax, ay), (bx, by)) or 1
            t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / seg ** 2))
            best = min(best, (math.dist((x, y), (ax + t * (bx - ax), ay + t * (by - ay))), gone + t * seg))
            gone += seg
        return best[1]
    TAIL, SPEED, LAYERS = 320, 225, 14
    lap = (polyline_length(points) + TAIL) / SPEED
    cells = ""
    for (col, r), lv in level.items():
        x, y = centre(col, r)
        cells += '<use href="#c" x="%s" y="%s" class="l%d"%s/>' % (
            num(x - SIZE / 2), num(y - SIZE / 2), lv,
            ' style="animation-delay:%.2fs"' % ((reached(x, y) - 8) / SPEED) if lv else "")
    # The tail is a stack of dashes, each shorter and wider than the last, so it fades smoothly.
    trail = "".join('<use href="#r" style="stroke-width:%s;stroke-dasharray:0 %s %s 9999"/>' % (
        num(3 + 5 * i / LAYERS), num(TAIL - n), num(n)) for i in range(LAYERS) for n in [TAIL * (1 - i / LAYERS) ** 1.5])
    trail = '<g class="t">%s<use href="#r" class="tip" style="stroke-width:10;stroke-dasharray:0 %d 12 9999"/></g>' % (trail, TAIL - 12)

    firsts = [(col, day) for col in range(COLS - 1) if (day := start + dt.timedelta(col * 7 + 6)).day <= 7]
    if firsts[0][0] > 1:
        firsts.insert(0, (0, start))
    months = "".join(words(left + col * STEP, TOP - 12, 14, day.strftime("%b"), "soft big")
                     + words(left + col * STEP, TOP - 9, 30, day.strftime("%b"), "soft small") for col, day in firsts)

    # The numbers. On a phone the labels grow and shorten so they stay readable.
    stats = [("{:,}".format(h.last_year), "contributions in 12 months", "in 12 months"),
             (str(h.active), "active days in 12 months", "active days"),
             (str(h.streak), "days, longest streak", "days in a row"),
             (str(h.share) + "%", "%s in public code" % h.language, h.language)]
    numbers = ""
    for i, (value, long, short) in enumerate(stats):
        x = left + i * STEP * 6.65 + 3
        numbers += lettering(value, x, 6, 7.2, weight=.9)
        numbers += words(x - 4, 82, 15, long, "soft big") + words(x - 4, 93, 32, short, "soft small")

    style = (
        ".l0{fill:%s}" % c["empty"]
        + "".join(".l%d{fill:%s;animation:ride%d %.2fs linear infinite}" % (i, col, i, lap)
                  + frames("ride%d" % i, 100, [(0, "fill:" + c["flash"]), (2.5, "fill:" + c["empty"]), (8, "fill:" + c["empty"]), (30, "fill:" + col)])
                  for i, col in enumerate(c["levels"], 1))
        + ".t{fill:none;stroke:%s;stroke-dashoffset:%d;animation:ride %.2fs linear infinite}.t use{opacity:.15}.t .tip{opacity:1}" % (c["flash"], TAIL, lap)
        + "@keyframes ride{to{stroke-dashoffset:%s}}" % num(TAIL - lap * SPEED))
    defs = '<path id="c" d="%s"/><path id="r" d="%s"/>' % (cut_box(0, 0, SIZE, SIZE, 6), path_of(points))
    return svg(W, H, in_words(h), c, style, numbers + months + cells + trail, defs)


# --------------------------------------------------------------------------- projects
# One square is 100 KB of code, so a heavier project is a bigger block. The counts are from December
# 2026: the code of each private project, without pictures, libraries and generated files. The daily
# job cannot see private projects, so when one has grown, change its squares here.

TILE, GRID = 16, 20  # the side of a square, and the distance from one square to the next
ARROW = "M0 9.5L9 .5M1.6 0H9.5V7.9"


def squares(spots):
    """These squares as one shape."""
    return "".join(cut_box(x, y, TILE, TILE, 4) for x, y in spots)


def block(cols, rows, x, y, cut=0):
    """Squares in rows. "cut" takes away the squares at two corners, to match the cut corners of the panels."""
    return [(x + i * GRID, y + j * GRID) for j in range(rows) for i in range(cols)
            if i + j >= cut and cols + rows - 2 - i - j >= cut]


class Scene:
    """The picture on a project card. Everything that moves in it starts again after "loop" seconds."""

    def __init__(self, c, loop):
        self.loop, self.shapes, self.rules, self.count = loop, "", "", 0
        self.base, self.flash = "fill:" + c["levels"][1], "fill:" + c["flash"]

    def move(self, steps):
        """Turn (second, css) steps into an animation. Returns the style that plays it."""
        self.count += 1
        self.rules += frames("m%d" % self.count, self.loop, steps)
        return "animation:m%d %ss linear infinite" % (self.count, num(self.loop))

    def draw(self, kind, d, style=""):
        self.shapes += '<path class="%s"%s d="%s"/>' % (kind, ' style="%s"' % style if style else "", d)

    def wires(self, *lines):
        self.draw("wire", "".join(path_of(points) for points in lines))

    def label(self, x, y, text, small="", anchor="start"):
        """A label. "small" is the shorter, larger one for phones."""
        extra = ' text-anchor="%s"' % anchor
        self.shapes += words(x, y, 15, text, "soft big" if small else "soft", extra)
        self.shapes += words(x, y + 3, 30, small, "soft small", extra) if small else ""

    def light(self, points, start, seconds):
        """A light that runs along a wire."""
        at, end = "stroke-dashoffset:%s;opacity:%d", num(-polyline_length(points))
        self.draw("spark", path_of(points), self.move([
            (0, at % (24, 0)), (start, at % (24, 0)), (start + .01, at % (24, 1)),
            (start + seconds, at % (end, 1)), (start + seconds + .01, at % (end, 0)), (self.loop, at % (end, 0))]))

    def blink(self, spots, *moments, hold=0):
        """Squares that light up together at these moments."""
        steps = [(0, self.base)]
        for t in moments:
            steps += [(t - .01, self.base), (t, self.flash), (t + hold + .1, self.flash), (t + hold + .7, self.base)]
        self.draw("q", squares(spots), self.move(steps + [(self.loop, self.base)]))

    def wave(self, spots, x, y, start, step):
        """Squares that light up one after another, spreading out from a point."""
        rings = {}
        for spot in spots:
            rings.setdefault(round((abs(spot[0] - x) + abs(spot[1] - y)) / GRID), []).append(spot)
        play = self.move([(0, self.flash), (.6, self.base), (self.loop, self.base)])
        for far, ring_of in sorted(rings.items()):
            self.draw("q", squares(ring_of), play + ";animation-delay:%.2fs" % (start + step * far))


def shift(a, b):
    """The CSS that moves a square from a to b."""
    return "transform:translate(%spx,%spx)" % (num(b[0] - a[0]), num(b[1] - a[1]))


EASE = ";animation-timing-function:cubic-bezier(.4,0,.2,1)"


def card(w, h, edge, c, title, style, body):
    """A panel with cut corners. "edge" is clear space left and right, so cards line up when they sit side by side."""
    frame = '<path d="%s" fill="%s" stroke="%s"/>' % (cut_box(.5, .5, w - 2 * edge - 1, h - 1, 18), c["panel"], c["line"])
    base = (".q{fill:%s}.wire{fill:none;stroke:%s;stroke-width:1.6}.rule{fill:none;stroke:%s;stroke-width:1.6}"
            ".sheet{fill:%s;stroke:%s;stroke-width:1.6}.line{fill:none;stroke:%s;stroke-width:2.6}"
            ".spark{fill:none;stroke:%s;stroke-width:4;stroke-dasharray:24 9999;opacity:0}.arrow{fill:none;stroke:%s;stroke-width:2}") % (
                c["levels"][1], c["soft"], c["line"], c["panel"], c["soft"], c["ink"], c["ink"], c["accent"])
    return svg(w, h, title, c, base + style, '<g transform="translate(%d)">%s</g>' % (edge, frame + body))


def link(x, y, size, text, show=""):
    """An arrow, then the address."""
    k = size / 16
    return '<path class="arrow %s" transform="translate(%s %s) scale(%.2f)" d="%s"/>' % (
        show, num(x + k), num(y - 10.4 * k), k, ARROW) + words(x + 19 * k, y, size, text, "accent " + show, ' font-weight="600"')


def project(w, h, c, scene, name, unit, base, size, lines, tech, linked=False):
    """A project card: the picture on top, then the name and how it works. An arrow means the card opens a website."""
    left = 27
    body = scene.shapes + lettering(name.upper(), left + 3, base - 6 * unit, unit)
    body += "".join(words(left, base + size + 15 + i * round(size * 1.4), size, line) for i, line in enumerate(lines))
    body += words(left, h - 24, size - 2 if size < 19 else size - 3, tech, "soft")
    if linked:
        body += '<path class="arrow" transform="translate(%s %s) scale(1.4)" d="%s"/>' % (num(w - 47), num(base - 18.5), ARROW)
    return card(w, h, 3, c, "%s. %s" % (name, " ".join(lines)), scene.rules, body)


def haglox(c):
    """Someone bids on a phone. The server passes the bid to the live auction, and every screen shows it."""
    s = Scene(c, 10)
    web, server = block(14, 7, 38, 52, cut=2), block(11, 7, 370, 52, cut=2)  # 92 and 71 squares
    phone, auction = block(2, 4, 650, 52), block(2, 1, 650, 172)  # 8 and 2 squares
    ask = [(650, 80), (634, 80), (614, 100), (586, 100)]
    bid = [(586, 140), (606, 140), (646, 180), (650, 180)]
    to_web = [(668, 188), (668, 198), (658, 208), (216, 208), (206, 198), (206, 188)]
    to_phone = [(668, 172), (668, 128)]
    s.wires([(314, 120), (370, 120)], ask, bid, to_web, to_phone)
    s.blink(phone, .6, 3.6)
    s.light(ask, .9, .5)
    s.wave(server, 570, 92, 1.4, .055)
    s.light(bid, 1.95, .5)
    s.blink(auction, 2.45, hold=.4)
    s.light(to_web, 2.7, .9)
    s.light(to_phone, 3.2, .4)
    s.wave(web, 198, 172, 3.6, .06)
    s.label(38, 37, "Web app", "Web app")
    s.label(370, 37, "Server", "Server")
    s.label(698, 95, "Phone app", "Phone")
    s.label(698, 185, "Live auctions", "Bids")
    body = (
        s.shapes + lettering("HAGLOX", 41, 246, 7.4, show="big") + lettering("HAGLOX", 41, 236, 11.6, show="small")
        + link(657, 287, 19, "haglox.co.nz", "big") + link(552, 303, 33, "haglox.co.nz", "small")
        + words(38, 334, 21, "A New Zealand marketplace for cars, property and jobs, with iPhone and", "ink big")
        + words(38, 364, 21, "Android apps. In a live auction, each bid reaches every screen at once.", "ink big")
        + words(38, 402, 16, "Next.js, Java, Spring Boot, PostgreSQL, WebSocket, Flutter, Docker and AWS", "soft big")
        + words(36, 357, 35, "A New Zealand marketplace for cars,", "ink small")
        + words(36, 401, 35, "property and jobs, with live auctions.", "ink small"))
    return card(846, 432, 4, c, "HagloX. A New Zealand marketplace for cars, property and jobs. In a live auction, each bid reaches every screen at once.",
                s.rules, body)


def travel_bridge(c):
    """A booking crosses the bridge. It waits at each tower until the check there is done. 29 squares."""
    s = Scene(c, 9)
    deck = [(231 + i * GRID, 146) for i in range(19)]
    price, pay = ([(deck[i][0], 146 - k * GRID) for k in range(1, 6)] for i in (4, 14))
    road_in, road_out = [(0, 154), (231, 154)], [(607, 154), (838, 154)]
    s.wires(road_in, road_out,
            *([(x - high - 8, 154), (x, 146 - high), (x + high + 8, 154)] for x in (319, 519) for high in (100, 72, 44)))
    s.light(road_in, .6, .8)
    s.wave(deck[:5], *deck[0], 1.4, .06)
    s.wave(price, *deck[4], 1.7, .11)
    s.wave(deck[5:15], *deck[4], 2.4, .06)
    s.wave(pay, *deck[14], 3.05, .11)
    s.wave(deck[15:], *deck[14], 3.75, .06)
    s.light(road_out, 4.05, .8)
    s.label(38, 139, "Search", "Search")
    s.label(319, 34, "Price check", "Price check", anchor="middle")
    s.label(519, 34, "Payment", "Payment", anchor="middle")
    s.label(800, 139, "Booked", "Booked", anchor="end")
    body = (
        s.shapes + lettering("TRAVEL BRIDGE", 41, 196, 5.6, show="big") + lettering("TRAVEL BRIDGE", 41, 187, 9.6, show="small")
        + words(38, 267, 20, "Flights, hotels, cabs and holidays in one search. The price is", "ink big")
        + words(38, 296, 20, "checked again before payment. Refunds run from a back office.", "ink big")
        + words(38, 332, 16, "Java, Spring Boot, PostgreSQL, Next.js, Razorpay", "soft big")
        + words(36, 290, 35, "Flights, hotels, cabs and holidays in one", "ink small")
        + words(36, 334, 35, "search. Refunds run from a back office.", "ink small"))
    return card(846, 360, 4, c, "Travel Bridge. Flights, hotels, cabs and holidays in one search. The price is checked again before payment.",
                s.rules, body)


def whytera(c):
    """A task board. The last task of each column moves one column on, and a new task comes in. 13 squares."""
    s = Scene(c, 9)
    columns = [(65, 4), (155, 4), (245, 3), (335, 2)]
    s.draw("rule", "M118 20V132M208 20V132M298 20V132")
    for (x, _), name in zip(columns, ["To do", "Doing", "Review", "Done"]):
        s.label(x + 8, 34, name, anchor="middle")
    s.draw("q", squares([(x, 47 + j * GRID) for x, n in columns for j in range(n - 1)]))
    last = [(x, 47 + (n - 1) * GRID) for x, n in columns]
    for i, (here, there) in enumerate(zip(last, last[1:])):
        go = 1.5 + .75 * (2 - i)
        s.draw("q", squares([here]), s.move([
            (0, shift(here, here) + ";" + s.base), (go - .25, shift(here, here) + ";" + s.base), (go, shift(here, here) + ";" + s.flash + EASE),
            (go + .6, shift(here, there) + ";" + s.flash), (go + 1, shift(here, there) + ";" + s.base), (s.loop, shift(here, there) + ";" + s.base)]))
    done, new = last[3], last[0]
    s.draw("q", squares([done]), s.move([
        (0, shift(done, done) + ";opacity:1"), (.9, shift(done, done) + ";opacity:1"), (1.3, shift(done, done) + ";opacity:0"),
        (1.31, shift(done, new) + ";opacity:0"), (3.7, shift(done, new) + ";opacity:0"), (4.1, shift(done, new) + ";opacity:1"), (s.loop, shift(done, new) + ";opacity:1")]))
    return project(422, 318, c, s, "WHYTERA", 3.85, 182, 17,
                   ["A studio’s website, plus the back office", "behind it: staff, attendance, letters and", "a task board everyone can edit at once."],
                   "Next.js, MongoDB, Supabase, Yjs", linked=True)


def trading(c):
    """Profit goes up and down, the stop-loss only goes up. Where they meet, the trade is closed. 11 squares."""
    s = Scene(c, 9)
    profit = [0, 1, 2, 3, 2, 4, 5, 4, 6, 5, 4]
    spots = [(39 + i * 32, 100 - v * 12) for i, v in enumerate(profit)]
    line, reached = [], []
    for i, (x, _) in enumerate(spots):
        level = 132 - max(profit[:i + 1]) * 12
        if line and line[-1][1] > level:
            line.append((x + 8 - (line[-1][1] - level), line[-1][1]))
        line.append((x + 8, level))
        reached.append(polyline_length(line))
    when, whole, end = [.6 + i * .36 for i in range(len(spots))], reached[-1], s.loop - .6
    drawn = "stroke-dashoffset:%s;opacity:%s"
    s.draw("line", path_of(line), "stroke-dasharray:%s;" % num(whole) + s.move(
        [(0, drawn % (num(whole), 1)), (when[0], drawn % (num(whole), 1))] + [(t, drawn % (num(whole - r), 1)) for t, r in zip(when[1:], reached[1:])]
        + [(end, drawn % (0, 1)), (end + .4, drawn % (0, 0)), (end + .41, drawn % (num(whole), 0)), (s.loop, drawn % (num(whole), 0))]))
    for i, (spot, t) in enumerate(zip(spots, when)):
        after = s.flash if i == len(spots) - 1 else s.base
        s.draw("q", squares([spot]), s.move([
            (0, s.base + ";opacity:.3"), (t - .01, s.base + ";opacity:.3"), (t, s.flash + ";opacity:1"), (t + .5, after + ";opacity:1"),
            (end, after + ";opacity:1"), (end + .4, s.base + ";opacity:.3"), (s.loop, s.base + ";opacity:.3")]))
    s.label(39, 80, "Profit")
    s.label(375, 85, "Stop-loss", anchor="end")
    return project(422, 318, c, s, "Trading Dashboard", 3.85, 182, 17,
                   ["Live profit, open positions and option prices", "from two brokers. The stop-loss follows the", "profit up and closes the trade when it turns."],
                   "Next.js, MongoDB, Python, broker APIs")


def billing(c):
    """A photo of a sheet goes in, and the form comes out filled. 8 squares."""
    s = Scene(c, 11)
    photo = [(58, 38), (92, 34), (120, 46), (66, 66), (104, 72), (56, 98), (88, 106), (122, 96)]
    form = [(x, 34 + j * 26) for j in range(4) for x in (314, 338)]
    s.draw("sheet", cut_box(44, 22, 106, 116, 14))
    s.draw("rule", "M62 44H88M98 40H134M60 72H92M102 78H136M60 104H80M90 112H120M112 100H136")
    s.draw("sheet", cut_box(236, 22, 134, 116, 14), s.move([
        (0, "stroke:" + c["soft"]), (4.1, "stroke:" + c["soft"]), (4.3, "stroke:" + c["accent"]), (9.4, "stroke:" + c["accent"]), (9.8, "stroke:" + c["soft"]), (11, "stroke:" + c["soft"])]))
    s.wires([(150, 80), (236, 80)], *([(252, 42 + j * 26), (298, 42 + j * 26)] for j in range(4)))
    raw = "fill:" + c["soft"]
    for k, (a, b) in enumerate(zip(photo, form)):
        go, middle = .8 + .34 * k, (185, 72)
        s.draw("q", squares([b]), s.move([
            (0, shift(b, a) + ";opacity:1;" + raw), (go, shift(b, a) + ";opacity:1;" + raw + EASE), (go + .42, shift(b, middle) + ";opacity:1;" + raw),
            (go + .43, shift(b, middle) + ";opacity:1;" + s.flash + EASE), (go + .85, "transform:none;opacity:1;" + s.flash), (go + 1.3, "transform:none;opacity:1;" + s.base),
            (9.4, "transform:none;opacity:1;" + s.base), (9.8, "transform:none;opacity:0;" + s.base), (9.81, shift(b, a) + ";opacity:0;" + raw),
            (10.1, shift(b, a) + ";opacity:0;" + raw), (10.5, shift(b, a) + ";opacity:1;" + raw), (11, shift(b, a) + ";opacity:1;" + raw)]))
    s.draw("sheet", cut_box(174, 64, 38, 32, 9))
    s.shapes += lettering("AI", 193, 73.1, 2.3, anchor="middle")
    return project(422, 318, c, s, "Contractor Billing", 3.85, 182, 17,
                   ["Invoices, work orders and test reports for", "one contractor. AI reads a photo of a", "measurement sheet and fills in the form."],
                   "Next.js, MongoDB, Gemini, Cloudinary")


def worklens(c):
    """Programs wait in a line. Approved ones go through to the computer, the others are stopped. 7 squares."""
    s = Scene(c, 11)
    s.wires([(0, 71), (246, 71)], [(196, 26), (196, 54)], [(196, 88), (196, 138)], [(308, 114), (308, 130)], [(284, 130), (332, 130)])
    s.draw("sheet", cut_box(246, 28, 124, 86, 12))
    t, inside, outside, shut = .8, [(260 + i * GRID, 63) for i in range(5)], [(110, 112), (90, 112)], []
    for k in range(7):
        start, stopped = (142 - k * GRID, 63), k in (2, 5)
        end = (outside if stopped else inside).pop()
        full, hollow = ";fill-opacity:1;stroke-opacity:0;opacity:", ";fill-opacity:0;stroke-opacity:1;opacity:"
        steps = [(0, shift(end, start) + full + "1"), (t, shift(end, start) + full + "1" + EASE)]
        if stopped:
            shut += [(t + .2, "opacity:0"), (t + .3, "opacity:1"), (t + .8, "opacity:1"), (t + .9, "opacity:0")]
            steps += [(t + .35, shift(end, (174, 63)) + full + "1"), (t + .7, shift(end, (174, 63)) + hollow + "1" + EASE), (t + 1.15, "transform:none" + hollow + "1")]
        else:
            steps += [(t + .55, "transform:none" + full + "1")]
        after = hollow if stopped else full
        steps += [(9.6, "transform:none" + after + "1"), (10, "transform:none" + after + "0"), (10.01, shift(end, start) + full + "0"),
                  (10.2, shift(end, start) + full + "0"), (10.6, shift(end, start) + full + "1"), (11, shift(end, start) + full + "1")]
        s.draw("q no" if stopped else "q", squares([end]), s.move(steps))
        t += 1.1 if stopped else .5
    s.draw("line shut", "M196 54V88", s.move([(0, "opacity:0")] + shut + [(11, "opacity:0")]))
    s.rules += ".no{fill-opacity:0;stroke:%s;stroke-width:1.6}.shut{opacity:0}" % c["soft"]
    s.label(27, 125, "Blocked")
    return project(422, 318, c, s, "Worklens", 3.85, 182, 17,
                   ["One dashboard for a company’s computers.", "Only approved programs run, USB storage", "is blocked, and rules can be tested first."],
                   "Go, Next.js, MongoDB, PowerShell")


# Heaviest first. The names are the file names in assets/, and README.md shows them in the same order.
PROJECTS = {"haglox": haglox, "travel-bridge": travel_bridge, "whytera": whytera, "trading": trading,
            "billing": billing, "worklens": worklens}


# --------------------------------------------------------------------------- output

def caption(h):
    return "one bar for every week since %s, %s contributions so far" % (h.joined.strftime("%B %Y"), "{:,}".format(h.total))


def in_words(h):
    """The board for people who use a screen reader."""
    return ("%s contributions in the last 12 months, on %d active days. The longest streak is %d days. "
            "%d percent of the public code is %s. Below the numbers, a board of the last 26 weeks with one square for each day.") % (
                "{:,}".format(h.last_year), h.active, h.streak, h.share, h.language)


def main():
    parser = argparse.ArgumentParser(description="Redraw the profile panels.")
    parser.add_argument("--data", help="use this saved JSON file instead of asking GitHub")
    parser.add_argument("--save", help="also save the data to this file")
    args = parser.parse_args()
    data = json.loads(pathlib.Path(args.data).read_text()) if args.data else fetch()
    if args.save:
        pathlib.Path(args.save).write_text(json.dumps(data))
    h = History(data)
    if not h.total:
        raise SystemExit("GitHub sent no contributions, so the panels were left as they are.")
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        panels = {"ring": ring(h, c), "board": board(h, c)}
        panels.update((name, drawing(c)) for name, drawing in PROJECTS.items())
        for name, drawing in panels.items():
            (assets / ("%s-%s.svg" % (name, theme))).write_text(drawing, encoding="utf-8")
    readme = ROOT / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        text = re.sub(r"(<!-- caption:start -->).*?(<!-- caption:end -->)", lambda m: m.group(1) + caption(h) + m.group(2), text, flags=re.S)
        text = re.sub(r'(<img alt=")[^"]*(" src="assets/board-light\.svg")', lambda m: m.group(1) + in_words(h) + m.group(2), text)
        readme.write_text(text, encoding="utf-8")
    print("Drew %d panels. %s" % (len(THEMES) * len(panels), caption(h)))


if __name__ == "__main__":
    main()
