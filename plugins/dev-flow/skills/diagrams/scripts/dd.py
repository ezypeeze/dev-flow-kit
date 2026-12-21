"""Draw.io writer for an overview and for a repo's component diagrams in docs/diagrams/ (Python stdlib; the PNG export needs the
`drawio` CLI). Flows inside the docs are Mermaid (../references/mermaid.md). Write the texts in the org's language.docs, and pass
the same tag as Doc(lang=...) so the legend matches (en and pt are built in; any other tag falls back to en).

Every role has its own SHAPE and a provider-neutral icon badge (never vendor or cloud icons), so a page never reads as a wall of identical boxes:

    from dd import Doc, ref, grid
    d = Doc("P1 Overview", subtitle="repo @ sha, verified <date>", lang="en")
    d.lane("z1", x, y, w, h, "Cluster", color="k8s", icon="layers")
    d.box("b1", x, y, w, None, "orders-api", "POST /orders" + "<br>" + ref("Orders.cs:10"), kind="service")
    d.edge("b1", "b2", "1 publish", kind="async", sa="r", sb="l")    # a label starting with a digit becomes a step badge
    d.legend(x, y)                                                     # lists only the kinds used on the page
    d.save("docs/diagrams/<component>.drawio")                       # writes <component>-pN.png beside it

Kinds: service worker job ui queue broker db blob file external saas device idp actor webhook lib pipeline note decision
start end err (old names app/ext/msg still work). Edge kinds: sync async db err flow (flow is dashed: an internal step).
Keep node text short (title plus 2 or 3 short lines); long detail goes in a `note` or a table.
Text is ~6.2 px/char at 11px. Always open the PNG and look at every page.
save() runs check(): overlapping boxes, boxes on a zone header, edges through boxes or sharing a segment, gaps in the step numbers, a step badge hiding most of a short edge, a text on a zone header, more than MAX_NODES per page.
Texts are HTML-escaped except <br>, <b>, <i>, <font> (so `List<T>` shows as typed).

Routes and grid:
- Coordinates are px on a 10 px grid (the page has grid=1, gridSize=10, so a hand edit in draw.io snaps to 10). dd does not round: use multiples of 10 and grid(start, step, n) for columns and rows.
- An edge leaves and enters a box on a side: sa/sb = l r t b, at fa/fb (0..1, default 0.5) along that side. Two edges on the same side at the same fraction share a segment: change fa/fb.
- Routing is orthogonal with rounded corners. Without pts= draw.io picks the route and check() assumes the path anchor -> one corner -> anchor; with pts=[(x, y), ...] (absolute px) the route is anchor -> pts -> anchor, and check() tests every segment against the boxes. A bend that goes around a box needs pts.
- A zone's header is the top 28 px (HEADER): put boxes and texts below y + 28.
- A label that starts with a digit is a step badge, drawn at the middle of the edge. If it would hide 60% or more of a short edge, edge() moves it 16 px off the edge (dy=None, the default); dy=0 keeps it on the edge and check() then warns.
"""
import html, math, os, re, shutil, subprocess, sys

# Icons are provider-neutral glyphs drawn inline (GLYPHS). Never use vendor or cloud icons (azure, aws, gcp):
# a provider can change tomorrow, a broker stays a broker.
# mode: card = text inside the shape + icon badge; node = the shape is the node and the text sits below it;
# plain = text inside the shape, no badge.
KINDS = {
    "service": dict(mode="card", shape="rounded=1;arcSize=9;", fill="#e8f5e9", stroke="#2e7d32", icon="api", align="left", pad=8),
    "worker": dict(mode="card", shape="shape=hexagon;perimeter=hexagonPerimeter2;size=0.1;", fill="#e0f2f1", stroke="#00796b", icon="gear", align="center", pad=22, bdx=0.1),
    "job": dict(mode="card", shape="shape=mxgraph.flowchart.delay;", fill="#ede7f6", stroke="#5e35b1", icon="clock", align="center", pad=18),
    "ui": dict(minh=130, mode="plain", shape="shape=mxgraph.mockup.containers.browserWindow;mainText=;strokeColor2=#90a4ae;", fill="#ffffff", stroke="#455a64", align="center", pad=8, valign="top", top=106, legend="shape=internalStorage;dx=0;dy=7;"),
    "queue": dict(mode="card", shape="shape=mxgraph.flowchart.stored_data;", fill="#fff8e1", stroke="#f9a825", icon="queue", align="center", pad=20),
    "broker": dict(mode="card", shape="shape=cylinder3;direction=south;size=14;boundedLbl=1;", fill="#e3f2fd", stroke="#1976d2", icon="queue", align="center", pad=26, tr=True),
    "db": dict(mode="node", shape="shape=cylinder3;boundedLbl=1;size=12;", fill="#ffe0b2", stroke="#ef6c00", size=56),
    "blob": dict(mode="node", shape="shape=cube;boundedLbl=1;backgroundOutline=1;size=14;", fill="#fff3e0", stroke="#ef6c00", size=56),
    "file": dict(mode="card", shape="shape=document;boundedLbl=1;", fill="#fff3e0", stroke="#ef6c00", icon=None, align="center", pad=10),
    "external": dict(mode="card", shape="shape=cloud;", fill="#f3e5f5", stroke="#8e24aa", icon=None, align="center", pad=26, padr=0.13, noperim=True),
    "saas": dict(mode="card", shape="shape=cloud;", fill="#e3f2fd", stroke="#1565c0", icon=None, align="center", pad=26, padr=0.13, noperim=True),
    "device": dict(mode="card", shape="shape=card;size=18;", fill="#ffebee", stroke="#c62828", icon="device", align="left", pad=8),
    "idp": dict(mode="card", shape="rounded=1;arcSize=30;", fill="#fffde7", stroke="#827717", icon="key", align="center", pad=10),
    "actor": dict(mode="node", shape="shape=umlActor;", stroke="#455a64", fill="#eceff1", size=40),
    "webhook": dict(mode="plain", shape="shape=mxgraph.basic.flash;", fill="#ffebee", stroke="#c62828", align="center", pad=0),
    "module": dict(mode="card", shape="shape=component;jettyWidth=22;jettyHeight=10;", fill="#e8eaf6", stroke="#3949ab", icon="code", align="left", pad=24, top=20),
    "table": dict(mode="card", shape="shape=internalStorage;dx=0;dy=22;", fill="#fff3e0", stroke="#ef6c00", icon="grid", align="left", pad=10, top=28),
    "pipeline": dict(mode="card", shape="shape=step;perimeter=stepPerimeter;fixedSize=1;size=16;", fill="#eceff1", stroke="#37474f", icon="terminal", align="center", pad=24),
    "lib": dict(mode="card", shape="shape=folder;tabWidth=70;tabHeight=14;tabPosition=left;", fill="#eceff1", stroke="#546e7a", icon="files", align="left", pad=10, top=26),
    "note": dict(mode="plain", shape="shape=note;size=14;", fill="#fffde7", stroke="#c0a800", align="left", pad=8),
    "decision": dict(mode="plain", shape="rhombus;", fill="#fff8e1", stroke="#f9a825", align="center", pad=6, padr=0.17),
    "start": dict(mode="plain", shape="shape=mxgraph.flowchart.terminator;", fill="#eceff1", stroke="#546e7a", align="center", pad=6, padr=0.09),
    "end": dict(mode="plain", shape="shape=mxgraph.flowchart.terminator;", fill="#eceff1", stroke="#546e7a", align="center", pad=6, padr=0.09),
    "err": dict(mode="plain", shape="rounded=1;arcSize=9;dashed=1;", fill="#ffebee", stroke="#c62828", align="left", pad=8),
}
ALIAS = {"app": "service", "ext": "external", "msg": "queue", "topic": "broker"}


def _glyph_svg(name, c):
    import math as m
    teeth = "".join(f'<line x1="{12 + 7.5 * m.cos(k * m.pi / 4):.1f}" y1="{12 + 7.5 * m.sin(k * m.pi / 4):.1f}" x2="{12 + 10.5 * m.cos(k * m.pi / 4):.1f}" y2="{12 + 10.5 * m.sin(k * m.pi / 4):.1f}"/>' for k in range(8))
    body = {
        "api": '<path d="M4 8h16M16 4l4 4-4 4M20 16H4M8 12l-4 4 4 4"/>',
        "gear": f'<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7.5"/>{teeth}',
        "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
        "queue": '<path d="M3 7h13M3 12h13M3 17h13M18 8l3 4-3 4"/>',
        "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3"/>',
        "device": '<rect x="7" y="2" width="10" height="20" rx="2"/><circle cx="12" cy="18" r="1" fill="' + c + '"/>',
        "files": '<rect x="8" y="3" width="12" height="15" rx="2"/><path d="M4 7v14h11"/>',
        "layers": '<path d="M12 3l10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"/>',
        "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-5 4-7 8-7s8 2 8 7"/>',
        "code": '<path d="M8 6l-6 6 6 6M16 6l6 6-6 6"/>',
        "terminal": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 9l3 3-3 3M12 15h6"/>',
        "grid": '<rect x="3" y="4" width="18" height="16" rx="1"/><path d="M3 10h18M9 4v16"/>',
    }[name]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'


def _icon(name, color):
    """Inline neutral glyph (a name in GLYPHS) as a draw.io image value; a library path (a name with a /) is refused: no vendor icons."""
    if "/" in name:
        raise ValueError(f"icon {name!r}: library and vendor icons are not allowed, use a name from GLYPHS")
    import base64
    return "data:image/svg+xml," + base64.b64encode(_glyph_svg(name, color).encode()).decode()


NAMES = {
    "pt": {"service": "Serviço HTTP (API)", "worker": "Worker (consumidor)", "job": "Job agendado", "ui": "Interface web",
           "queue": "Fila", "broker": "Broker ou tópicos", "db": "Base de dados", "blob": "Armazenamento",
           "file": "Ficheiro", "external": "Sistema de outra equipa", "saas": "Plataforma SaaS", "device": "App de dispositivo", "idp": "Identidade (IdP)",
           "actor": "Pessoa", "webhook": "Webhook", "lib": "Pacote partilhado (NuGet, npm)", "pipeline": "Pipeline (CI, shell)", "module": "Componente de código (classe, módulo)", "table": "Tabela", "note": "Nota", "decision": "Decisão",
           "start": "Início, fim ou estado", "end": "Início, fim ou estado", "err": "Erro",
           "dim": "Não corre ou desativado", "sync": "REST síncrono", "async": "evento ou fila", "dbedge": "acesso a BD", "erredge": "erro / DLQ", "flow": "passo interno", "title": "Legenda"},
    "en": {"service": "HTTP service (API)", "worker": "Worker (consumer)", "job": "Scheduled job", "ui": "Web UI",
           "queue": "Queue", "broker": "Broker or topics", "db": "Database", "blob": "Storage",
           "file": "File", "external": "External system", "saas": "SaaS platform", "device": "Device app", "idp": "Identity (IdP)",
           "actor": "Person", "webhook": "Webhook", "lib": "Shared package (NuGet, npm)", "pipeline": "Pipeline (CI, shell)", "module": "Code component (class, module)", "table": "Table", "note": "Note", "decision": "Decision",
           "start": "Start, end or state", "end": "Start, end or state", "err": "Error",
           "dim": "Not running or disabled", "sync": "sync REST", "async": "event or queue", "dbedge": "DB access", "erredge": "error / DLQ", "flow": "internal step", "title": "Legend"},
}
ES = {"sync": ("#1976d2", ""), "async": ("#2e7d32", "dashed=1;dashPattern=8 4;flowAnimation=1;"),
      "db": ("#ef6c00", "dashed=1;dashPattern=2 3;"), "err": ("#c62828", "dashed=1;dashPattern=6 3;"), "flow": ("#37474f", "dashed=1;dashPattern=5 3;")}
ZONES = {"k8s": "#326ce5", "green": "#2e7d32", "teal": "#00796b", "orange": "#ef6c00", "purple": "#6a1b9a", "grey": "#607d8b", "red": "#c62828",
         "blue": "#1565c0", "yellow": "#f9a825"}
SIDE = {"l": (0, None), "r": (1, None), "t": (None, 0), "b": (None, 1)}
MAX_NODES = 25
HEADER = 28  # height of a zone's header band
SEAL_DY = 16  # px a step badge moves off a short edge
SEAL_COVER = 0.6  # a badge hiding this share of its edge is a warning
FONT = "fontFamily=Helvetica;"
LEGEND = ""
esc = lambda t: html.escape(t, quote=True)
_tags = re.compile(r"<[^>]+>")


def ref(t, n=34):
    """Small grey file:line reference to append inside a node body. A path longer than n characters keeps its last segments: `a/b/c/Orders.cs:10` -> `…/c/Orders.cs:10`."""
    if len(t) > n and "/" in t:
        parts, kept = t.split("/"), []
        while parts and len("…/" + "/".join([parts[-1]] + kept)) <= n:
            kept.insert(0, parts.pop())
        t = "…/" + "/".join(kept or [t.split("/")[-1]])
    return f'<font style="font-size:9px" color="#78909c">{safe(t)}</font>'


_ok_tag = re.compile(r"</?(?:br|b|i|font)(?:\s[^<>]*)?/?>", re.I)


def safe(t):
    """Escape the HTML in a text but keep <br>, <b>, <i>, <font> and entities already written (&amp;)."""
    out, last = [], 0
    for m in _ok_tag.finditer(t):
        out.append(_plain(t[last:m.start()]))
        out.append(m.group(0))
        last = m.end()
    out.append(_plain(t[last:]))
    return "".join(out)


def _plain(t):
    return re.sub(r"&(?!#?\w+;)", "&amp;", t).replace("<", "&lt;").replace(">", "&gt;")


def grid(start, step, n):
    """Column or row coordinates: grid(30, 230, 7) -> [30, 260, 490, ...]."""
    return [start + k * step for k in range(n)]


def _tint(hex_, f=0.88):
    r, g, b = (int(hex_[k:k + 2], 16) for k in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def auto_h(w, title, body="", pad=8, kind="service"):
    lines = [title] + (re.split(r"<br\s*/?>", body) if body else [])
    n = sum(max(1, math.ceil(len(html.unescape(_tags.sub("", l))) * 6.15 / max(40, w - 2 * pad - 8))) for l in lines)
    h = 24 + 15 * n
    return max(h + 40, 110) if kind == "decision" else max(h, 56)


class Doc:
    def __init__(s, title, subtitle="", pid=None, lang="en"):
        s.pages, s.cur, s.lang = [], None, (lang or "en").split("-")[0].lower()
        s.lang = s.lang if s.lang in NAMES else "en"  # a BCP 47 tag from language.docs: pt-PT -> pt
        s.page(title, subtitle, pid)

    def page(s, title, subtitle="", pid=None):
        s.cur = {"name": title, "id": pid or f"p{len(s.pages) + 1}", "cells": [], "w": 0, "h": 0, "geo": {}, "edges": [], "eids": set(), "kinds": [], "ekinds": [], "ids": [], "kindof": {}, "dim": False, "steps": [], "seals": {}}
        s.pages.append(s.cur)
        s.text(f"_title{len(s.pages)}", 30, 10, 1600, 30, title, 18, True)
        if subtitle:
            s.text(f"_sub{len(s.pages)}", 30, 42, 1600, 24, subtitle, 11)

    def _g(s, i): return s.cur["geo"][i][:4]
    def cx(s, i): x, y, w, h = s._g(i); return x + w // 2
    def cy(s, i): x, y, w, h = s._g(i); return y + h // 2
    def right(s, i): x, y, w, h = s._g(i); return x + w
    def bottom(s, i): x, y, w, h = s._g(i); return y + h

    def _b(s, i, x, y, w, h, role):
        s.cur["w"] = max(s.cur["w"], x + w + 60)
        s.cur["h"] = max(s.cur["h"], y + h + 60)
        s.cur["geo"][i] = (x, y, w, h, role)

    def _cell(s, i, v, style, x, y, w, h):
        s.cur["ids"].append(i)
        s.cur["cells"].append(f'<mxCell id="{i}" value="{esc(v)}" style="{style}" vertex="1" parent="1">'
                              f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def text(s, i, x, y, w, h, t, size=12, bold=False, color="#263238"):
        s._b(i, x, y, w, h, "text")
        s._cell(i, safe(t), f'text;html=1;{FONT}fontSize={size};fontColor={color};{"fontStyle=1;" if bold else ""}align=left;verticalAlign=top;whiteSpace=wrap;', x, y, w, h)

    def lane(s, i, x, y, w, h, label, color="grey", icon=None):
        """A zone: coloured header band plus a light tint. color is a name in ZONES or a #hex."""
        hc = ZONES.get(color, color if color.startswith("#") else "#607d8b")
        s._b(i, x, y, w, h, "lane")
        pad = 34 if icon else 10
        s._cell(i, safe(label), f"swimlane;startSize=28;rounded=1;arcSize=6;html=1;{FONT}fontSize=12;fontStyle=1;fontColor=#ffffff;fillColor={hc};strokeColor={hc};"
                          f"swimlaneFillColor={_tint(hc)};swimlaneLine=1;align=left;spacingLeft={pad};collapsible=0;whiteSpace=wrap;", x, y, w, h)
        if icon:
            s._cell(f"{i}-ic", "", f"shape=image;html=1;aspect=fixed;image={_icon(icon, '#ffffff')};", x + 6, y + 3, 22, 22)

    def box(s, i, x, y, w, h, title, body="", kind="service", dim=False):
        """dim=True greys the node and dashes its border: not deployed or not running."""
        kind = ALIAS.get(kind, kind)
        k = dict(KINDS[kind])
        if dim:
            k.update(fill="#f5f5f5", stroke="#9e9e9e")
            s.cur["dim"] = True
        s.cur["kinds"].append(kind)
        s.cur.setdefault("kindof", {})[i] = kind
        title, body = safe(title), safe(body)
        v = f"<b>{title}</b>" + (f"<br>{body}" if body else "")
        if k["mode"] == "node":
            return s._node(i, x, y, w, h, title, body, kind, k)
        pad = k["pad"]
        if "padr" in k:  # text area of diamonds, clouds and terminators is a fraction of the box
            pad = max(pad, int(w * k["padr"]))
        h = h or max(auto_h(w, title, body, pad, kind), k.get('minh', 0))
        if kind == "ui":
            h = max(h, auto_h(w, title, body, pad, kind) + 112)
        s._b(i, x, y, w, h, "box")
        al = k["align"]
        top = k.get("top", 0)
        st = (f"{k['shape']}whiteSpace=wrap;html=1;{FONT}fontSize=11;fontColor=#263238;fillColor={k['fill']};strokeColor={k['stroke']};strokeWidth=1.5;shadow=1;"
              f"align={al};verticalAlign={k.get('valign') or ('top' if al == 'left' else 'middle')};spacingLeft={pad + (4 if k.get('icon') and al == 'left' else 0)};spacingRight={pad};"
              f"spacingTop={top or (20 if (al == 'left' and k.get('icon')) else 6 if al == 'left' else 2)};spacingBottom=4;")
        if kind == "decision":
            st += "shadow=0;"
        if dim:
            st += "dashed=1;shadow=0;"
        s._cell(i, v, st, x, y, w, h)
        if k.get("icon"):
            # Icon badge straddling the top-left corner: the same signature on every shape.
            s._cell(f"{i}-ic", "", f"shape=label;rounded=1;arcSize=50;html=1;fillColor=#ffffff;strokeColor={k['stroke']};strokeWidth=2;image={_icon(k['icon'], k['stroke'])};"
                                   f"imageWidth=20;imageHeight=20;imageAlign=center;imageVerticalAlign=middle;", x - 10 + int(k.get("bdx", 0) * w), y - 10, 32, 32)
        return h

    def _node(s, i, x, y, w, h, title, body, kind, k):
        sz = k["size"]
        v = f"<b>{title}</b>" + (f"<br>{body}" if body else "")
        nx, ny = x + (w - sz) // 2, y
        s._b(i, nx, ny, sz, sz, "box")
        s._cell(i, "", f"{k['shape']}fillColor={k['fill']};strokeColor={k['stroke']};strokeWidth=1.5;shadow=1;html=1;", nx, ny, sz, sz)
        th = h - sz - 2 if h else 44
        s._b(f"{i}-t", x, ny + sz + 2, w, max(th, 30), "text")
        s._cell(f"{i}-t", v, f"text;html=1;whiteSpace=wrap;align=center;verticalAlign=top;{FONT}fontSize=11;fontColor=#263238;", x, ny + sz + 2, w, max(th, 30))
        return (h or sz + 46)

    def edge(s, a, b, label="", kind="flow", pts=None, ex=None, ey=None, tx=None, ty=None, sa=None, sb=None, fa=0.5, fb=0.5, dy=None):
        """dy: perpendicular offset of the label in px. Default None: a step badge that would hide most of a short edge moves SEAL_DY off the edge; dy=0 keeps it on the edge."""
        if sa: ex, ey = (SIDE[sa][0] if SIDE[sa][0] is not None else fa), (SIDE[sa][1] if SIDE[sa][1] is not None else fa)
        if sb: tx, ty = (SIDE[sb][0] if SIDE[sb][0] is not None else fb), (SIDE[sb][1] if SIDE[sb][1] is not None else fb)
        base = eid = f"e-{a}-{b}"
        k = 2
        while eid in s.cur["eids"]:
            eid = f"{base}-{k}"; k += 1
        s.cur["eids"].add(eid)
        s.cur["ekinds"].append(kind)
        num = re.match(r"^(\d+)[\s.:)]", label + " ")
        if num:
            s.cur["steps"].append(int(num.group(1)))
        c, extra = ES[kind]
        step = bool(re.match(r"^\d+[\s.:)]", label + " "))
        lab = (f"fontStyle=1;fontColor=#ffffff;labelBackgroundColor={c};labelBorderColor={c};" if step else f"fontColor={c};labelBackgroundColor=#ffffff;")
        st = (f"edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;{FONT}fontSize=10;strokeColor={c};strokeWidth=2;"
              f"endArrow=block;endFill=1;endSize=6;{extra}{lab}")
        sw = lambda i, u, v: (v, round(1 - u, 3)) if KINDS[s.cur.get("kindof", {}).get(i, "service")].get("tr") else (u, v)  # direction=south rotates the anchors 90 degrees: real (x, y) -> (y, 1 - x)
        if ex is not None:
            fx, fy = sw(a, ex, ey); st += f"exitX={fx};exitY={fy};exitDx=0;exitDy=0;"
            if KINDS[s.cur.get("kindof", {}).get(a, "service")].get("noperim"):
                st += "exitPerimeter=0;"
        if tx is not None:
            fx, fy = sw(b, tx, ty); st += f"entryX={fx};entryY={fy};entryDx=0;entryDy=0;"
            if KINDS[s.cur.get("kindof", {}).get(b, "service")].get("noperim"):
                st += "entryPerimeter=0;"  # a cloud's perimeter is an ellipse: an explicit anchor lands exactly where asked
        g = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in (pts or []))
        if step:
            ends = {i: v[:4] for i, v in s.cur["geo"].items() if v[4] in ("box", "lane")}
            if dy is None:
                dy = 0
                if a in ends and b in ends:
                    path = [_anchor(ends[a], ex, ey)] + list(pts or []) + [_anchor(ends[b], tx, ty)]
                    dy = -SEAL_DY if _seal_cover(path, label, 0) >= SEAL_COVER else 0
            s.cur["seals"][eid] = (label, dy)
        at = f' y="{dy}"' if step and dy else ""
        geo = f'<mxGeometry{at} relative="1" as="geometry"><Array as="points">{g}</Array></mxGeometry>' if pts else f'<mxGeometry{at} relative="1" as="geometry"/>'
        s.cur["cells"].append(f'<mxCell id="{eid}" value="{esc(safe(label))}" style="{st}" edge="1" parent="1" source="{a}" target="{b}">{geo}</mxCell>')
        s.cur["edges"].append((eid, a, b, ex, ey, tx, ty, list(pts or [])))

    def legend(s, x, y, w=300, cols=1):
        """Legend panel with one sample of each kind and edge used on the current page. Call it AFTER the edges are declared."""
        n = NAMES[s.lang]
        kinds = list(dict.fromkeys("start" if k == "end" else k for k in s.cur["kinds"]))
        ekinds = list(dict.fromkeys(s.cur["ekinds"]))
        items = [("k", k) for k in kinds] + [("e", k) for k in ekinds] + ([("d", "dim")] if s.cur.get("dim") else [])
        names = [n[k] if t_ in ("k", "d") else n["dbedge" if k == "db" else "erredge" if k == "err" else k] for t_, k in items]
        w = max(w, int(max([len(x) for x in names] or [0]) * 6.4) + 76)
        per = math.ceil(len(items) / cols)
        W, H = w * cols, 34 + 34 * per
        s._b("lg", x, y, W, H, "lane")
        s._cell("lg", n["title"], f"swimlane;startSize=26;rounded=1;arcSize=6;html=1;{FONT}fontSize=12;fontStyle=1;fontColor=#ffffff;fillColor=#607d8b;strokeColor=#607d8b;swimlaneFillColor=#ffffff;collapsible=0;", x, y, W, H)
        for r, (typ, kd) in enumerate(items):
            cx0, yy = x + (r // per) * w, y + 34 + (r % per) * 34
            if typ == "d":
                s._cell(f"lg-dim", "", "rounded=1;arcSize=12;dashed=1;fillColor=#f5f5f5;strokeColor=#9e9e9e;strokeWidth=1.5;html=1;", cx0 + 10, yy + 2, 40, 24)
                label = n["dim"]
            elif typ == "k":
                k = KINDS[kd]
                if k["mode"] == "node":
                    s._cell(f"lg-{kd}", "", f"{k['shape']}fillColor={k['fill']};strokeColor={k['stroke']};html=1;", cx0 + 14, yy, 28, 28)
                else:
                    s._cell(f"lg-{kd}", "", f"{k.get('legend') or k['shape']}fillColor={k['fill']};strokeColor={k['stroke']};strokeWidth=1.5;whiteSpace=wrap;html=1;", cx0 + 10, yy + 2, 40, 24)
                    if k.get("icon"):
                        s._cell(f"lg-{kd}-ic", "", f"shape=label;rounded=1;arcSize=50;html=1;fillColor=#ffffff;strokeColor={k['stroke']};strokeWidth=1.5;image={_icon(k['icon'], k['stroke'])};imageWidth=12;imageHeight=12;imageAlign=center;imageVerticalAlign=middle;", cx0 + 3, yy - 4, 18, 18)
                label = n[kd]
            else:
                c, extra = ES[kd]
                s.cur["cells"].append(f'<mxCell id="lg-e-{kd}" style="endArrow=block;endFill=1;html=1;strokeColor={c};strokeWidth=2;{extra}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                                      f'<mxPoint x="{cx0 + 10}" y="{yy + 14}" as="sourcePoint"/><mxPoint x="{cx0 + 50}" y="{yy + 14}" as="targetPoint"/></mxGeometry></mxCell>')
                label = n["dbedge" if kd == "db" else "erredge" if kd == "err" else kd]
            s._cell(f"lg-t-{typ}{kd}", label, f"text;html=1;{FONT}fontSize=11;fontColor=#263238;align=left;verticalAlign=middle;", cx0 + 60, yy, w - 66, 28)
        return H

    def check(s):
        """Layout warnings: overlapping boxes, edges through other boxes, too many nodes."""
        out = []
        for p in s.pages:
            seen = set()
            for i in p["ids"]:
                if i in seen:
                    out.append(f"[{p['name']}] duplicate id {i}: the later cell silently replaces the earlier one in draw.io")
                seen.add(i)
            boxes = {i: g[:4] for i, g in p["geo"].items() if g[4] == "box"}
            if len(boxes) > MAX_NODES:
                out.append(f"[{p['name']}] {len(boxes)} boxes > {MAX_NODES}: split the page")
            ids = sorted(boxes)
            for n, a in enumerate(ids):
                for b in ids[n + 1:]:
                    if _overlap(boxes[a], boxes[b], 0):
                        out.append(f"[{p['name']}] boxes overlap: {a} / {b}")
            lanes = {i: g[:4] for i, g in p["geo"].items() if g[4] == "lane"}
            for i, g in p["geo"].items():
                if g[4] not in ("box", "text") or i.startswith("_") or i.endswith("-t"):
                    continue
                for lane, (lx, ly, lw, lh) in lanes.items():
                    if lane != "lg" and _overlap(g[:4], (lx, ly, lw, HEADER), 0) and g[1] + g[3] > ly + HEADER and g[1] < ly + HEADER:
                        out.append(f"[{p['name']}] {i} sits on the header of zone {lane}: the band hides it, move it below y={ly + HEADER}")
            for i, g in p["geo"].items():
                if g[4] != "text" or i.startswith("_"):
                    continue
                for lane, (lx, ly, lw, lh) in lanes.items():
                    if lane != "lg" and _overlap(g[:4], (lx, ly, lw, HEADER), 0) and not (g[1] + g[3] > ly + HEADER and g[1] < ly + HEADER):
                        out.append(f"[{p['name']}] text {i} touches the header (tab) of zone {lane}: move it below y={ly + HEADER}")
            steps = sorted(set(p["steps"]))
            gaps = [n for n in range(steps[0], steps[-1]) if n not in steps] if steps else []
            if gaps:
                out.append(f"[{p['name']}] step numbers have gaps: missing {', '.join(map(str, gaps))} between {steps[0]} and {steps[-1]}")
            paths = {}
            ends = {i: g[:4] for i, g in p["geo"].items() if g[4] in ("box", "lane")}
            for eid, a, b, ex, ey, tx, ty, pts in p["edges"]:
                if a not in ends or b not in ends:
                    out.append(f"[{p['name']}] {eid}: endpoint is not a box or lane on this page"); continue
                path = [_anchor(ends[a], ex, ey)] + pts + [_anchor(ends[b], tx, ty)]
                for i, r in boxes.items():
                    if i in (a, b): continue
                    if any(_seg_hits(path[k], path[k + 1], r) for k in range(len(path) - 1)):
                        out.append(f"[{p['name']}] {eid} crosses box {i}: add waypoints (pts=) or move it")
                if eid in p["seals"]:
                    label, sdy = p["seals"][eid]
                    cover = _seal_cover(path, label, sdy)
                    if cover >= SEAL_COVER:
                        out.append(f"[{p['name']}] step badge on {eid} covers {int(cover * 100)}% of its edge: lengthen the edge or leave dy= unset so the badge moves off it")
                paths[eid] = _segments(path)
            names = sorted(paths)
            for n, e1 in enumerate(names):
                for e2 in names[n + 1:]:
                    if any(_collinear(u, v) for u in paths[e1] for v in paths[e2]):
                        out.append(f"[{p['name']}] {e1} and {e2} run on the same segment: move an anchor (fa=, fb=) or add waypoints (pts=)")
        return out

    def save(s, path, png_dir=None, strict=False, png=True):
        warns = s.check()
        if warns and strict:
            raise ValueError("\n".join(warns))
        for w in warns:
            print("dd warning:", w, file=sys.stderr)
        dg = "".join(f'<diagram name="{esc(p["name"][:60])}" id="{p["id"]}"><mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" page="1" pageWidth="{max(p["w"], 1200)}" pageHeight="{max(p["h"], 800)}" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(p["cells"])}</root></mxGraphModel></diagram>' for p in s.pages)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            f.write(f'<mxfile host="app.diagrams.net">\n{dg}\n</mxfile>\n'.replace("</mxCell>", "</mxCell>\n"))
        if not png:
            return []
        base = os.path.splitext(os.path.basename(path))[0]
        outdir = png_dir or os.path.dirname(os.path.abspath(path))
        os.makedirs(outdir, exist_ok=True)
        exe = os.environ.get("DRAWIO") or shutil.which("drawio") or next((a for a in ("/Applications/draw.io.app/Contents/MacOS/draw.io",) if os.path.exists(a)), None)
        if not exe:
            raise RuntimeError(f"saved {path}, but no drawio CLI to render it: install the draw.io desktop app (or set DRAWIO to its binary), or export with the drawio plugin")
        done = []
        for k in range(len(s.pages)):
            name = f"{base}-p{k + 1}.png" if (png_dir or len(s.pages) > 1 or base != "overview") else f"{base}.png"
            out = os.path.join(outdir, name)
            r = subprocess.run([exe, "-x", "-f", "png", "-s", "1", "-p", str(k + 1), "-o", out, path], capture_output=True, text=True)
            if r.returncode or not os.path.exists(out):
                raise RuntimeError(f"drawio export failed for page {k + 1}: {r.stderr.strip()[:300]}")
            done.append(out)
        return done


def _anchor(r, fx, fy):
    x, y, w, h = r
    return (x + w * (0.5 if fx is None else fx), y + h * (0.5 if fy is None else fy))


def _seal_cover(path, label, dy):
    """Share (0..1) of the edge length hidden by its step badge: the label sits at the middle of the path, dy px off it."""
    segs = _segments(path)
    total = sum(abs(q[0] - p[0]) + abs(q[1] - p[1]) for p, q in segs)
    if not total:
        return 1.0
    half, mx, my, horiz = total / 2, 0, 0, True
    for p, q in segs:
        n = abs(q[0] - p[0]) + abs(q[1] - p[1])
        if half <= n:
            t = half / n if n else 0
            mx, my, horiz = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[1] == q[1]
            break
        half -= n
    w, h = len(html.unescape(_tags.sub("", label))) * 6.2 + 8, 18
    cx, cy = (mx, my + abs(dy)) if horiz else (mx + abs(dy), my)
    r = (cx - w / 2 - 1, cy - h / 2 - 1, w + 2, h + 2)
    hit = 0
    for p, q in segs:
        x0, x1 = sorted((p[0], q[0])); y0, y1 = sorted((p[1], q[1]))
        hit += max(0, min(x1, r[0] + r[2]) - max(x0, r[0])) if y0 == y1 and r[1] <= y0 <= r[1] + r[3] else 0
        hit += max(0, min(y1, r[1] + r[3]) - max(y0, r[1])) if x0 == x1 and r[0] <= x0 <= r[0] + r[2] else 0
    return hit / total


def _overlap(r1, r2, pad):
    return r1[0] + pad < r2[0] + r2[2] and r2[0] + pad < r1[0] + r1[2] and r1[1] + pad < r2[1] + r2[3] and r2[1] + pad < r1[1] + r1[3]


def _segments(path):
    """The orthogonal segments of a path: a diagonal step is split in two at its corner, as _seg_hits does."""
    out = []
    for p, q in zip(path, path[1:]):
        if p[0] != q[0] and p[1] != q[1]:
            m = (q[0], p[1])
            out += [(p, m), (m, q)]
        else:
            out.append((p, q))
    return out


def _collinear(u, v, min_len=12):
    """Two segments on the same line that share more than min_len px."""
    if u[0][1] == u[1][1] == v[0][1] == v[1][1]:
        a, b = sorted((u[0][0], u[1][0])), sorted((v[0][0], v[1][0]))
    elif u[0][0] == u[1][0] == v[0][0] == v[1][0]:
        a, b = sorted((u[0][1], u[1][1])), sorted((v[0][1], v[1][1]))
    else:
        return False
    return min(a[1], b[1]) - max(a[0], b[0]) > min_len


def _seg_hits(p, q, r):
    if p[0] != q[0] and p[1] != q[1]:
        m = (q[0], p[1])
        return _seg_hits(p, m, r) or _seg_hits(m, q, r)
    x0, x1 = sorted((p[0], q[0])); y0, y1 = sorted((p[1], q[1]))
    return _overlap((x0, y0, max(x1 - x0, 1), max(y1 - y0, 1)), r, 2)


def _sample():
    d = Doc("kinds sample", "every kind and edge, to look at")
    d.lane("z", 20, 80, 1250, 930, "Example zone (cluster)", color="k8s", icon="layers")
    xs, ys = grid(50, 250, 4), grid(130, 185, 5)
    names = ["service", "worker", "job", "ui", "queue", "broker", "db", "blob", "file", "external", "saas", "device", "idp", "actor", "lib", "module", "table", "note", "pipeline"]
    for n, kd in enumerate(names):
        d.box(f"b{n}", xs[n % 4], ys[n // 4], 220, 100 if kd not in ("db", "blob", "actor") else 110, kd, "short line 1<br>short line 2", kind=kd)
    d.box("dc", 1060, 140, 150, 110, "Decision?", "", kind="decision")
    d.box("wh", 1080, 300, 100, 70, "", "", kind="webhook")
    d.edge("b0", "b1", "1 publish", kind="async", sa="r", sb="l")
    d.edge("b1", "b2", "2 calls", kind="sync", sa="r", sb="l")
    d.edge("b2", "b3", "3", kind="flow", sa="r", sb="l")
    d.edge("b0", "b4", "reads", kind="db", sa="b", sb="t")
    d.edge("b5", "b6", "error", kind="err", sa="r", sb="l")
    d.legend(1280, 80)
    return d


def _self_check():
    d = Doc("self-check")
    d.box("a", 30, 100, 200, None, "A", "x")
    d.box("b", 500, 100, 200, None, "B")
    d.box("c", 260, 100, 200, None, "C")  # sits between a and b
    d.edge("a", "b", "1", sa="r", sb="l")
    d.box("o", 40, 110, 50, 30, "O")  # overlaps a
    w = d.check()
    assert any("crosses box c" in x for x in w), w
    assert any("overlap: a / o" in x for x in w), w
    d.edge("a", "b", "2", sa="b", sb="b", pts=[(130, 300), (600, 300)])
    assert sum("crosses" in x for x in d.check()) == 1 and "e-a-b-2" in d.cur["eids"]
    d.box("a", 900, 400, 100, 60, "dup")
    assert any("duplicate id a" in x for x in d.check()), d.check()
    d.box("s", 900, 600, 120, 60, "go", kind="start")
    d.box("e", 900, 700, 120, 60, "stop", kind="end")
    d.edge("s", "e", "x", kind="async", sa="b", sb="t")
    d.legend(1100, 100)
    cells = "".join(d.cur["cells"])
    assert cells.count('id="lg-start"') == 1 and 'id="lg-end"' not in cells, "terminator must be listed once"
    assert 'id="lg-e-async"' in cells and 'id="lg-e-flow"' in cells, "legend must list the edge kinds used"


def _self_check_more():
    d = Doc("more")
    d.lane("z", 20, 100, 600, 400, "Zone")
    d.box("h", 40, 110, 200, 60, "On the header")            # starts inside the 28px band
    d.box("a", 40, 200, 160, 60, "A")
    d.box("b", 300, 200, 160, 60, "B")
    d.box("c", 300, 320, 160, 60, "C")
    d.edge("a", "b", "1 first", sa="r", sb="l")
    d.edge("a", "c", "3 third", sa="r", sb="l")             # same exit point and run as the first
    w = d.check()
    assert any("header of zone z" in x for x in w), w
    assert any("e-a-b and e-a-c run on the same segment" in x for x in w), w
    assert any("missing 2" in x for x in w), w
    t = Doc("esc")
    t.box("x", 30, 100, 220, None, "List<T> & co", "a<b>c" + "<br>" + ref("src/very/long/path/to/the/deep/folder/Orders.cs:10"), kind="pipeline")
    cells = "".join(t.cur["cells"])
    assert "List&lt;T&gt; &amp; co" in cells.replace("&amp;lt;", "&lt;").replace("&amp;gt;", "&gt;").replace("&amp;amp;", "&amp;"), cells
    assert ref("a/b.cs:1") == '<font style="font-size:9px" color="#78909c">a/b.cs:1</font>'
    assert ">…/" in ref("src/very/long/path/to/the/deep/folder/Orders.cs:10") and "Orders.cs:10<" in ref("src/very/long/path/to/the/deep/folder/Orders.cs:10") and "src/very" not in ref("src/very/long/path/to/the/deep/folder/Orders.cs:10") and len(ref("x/" * 30 + "F.cs:1")) < 120
    assert safe("a &amp; b <b>x</b> <i>") == "a &amp; b <b>x</b> <i>" and safe("1 < 2 & 3") == "1 &lt; 2 &amp; 3"
    assert "dashed=1" in ES["flow"][1] and "pipeline" in KINDS


def _self_check_seal():
    d = Doc("seal")
    d.lane("z", 20, 100, 600, 300, "Zone")
    d.text("tx", 30, 105, 120, 18, "on the tab")
    d.box("a", 40, 200, 100, 60, "A")
    d.box("b", 180, 200, 100, 60, "B")   # 40 px between the boxes
    d.box("c", 40, 290, 100, 60, "C")   # 30 px below A
    d.box("e", 380, 290, 100, 60, "E")   # 240 px between
    d.edge("a", "b", "1 publish", sa="r", sb="l")
    d.edge("c", "e", "2 publish", sa="r", sb="l")
    d.edge("a", "c", "3 stay", sa="b", sb="t", dy=0)
    w = d.check()
    assert any('id="e-a-b"' in c and 'y="-16"' in c for c in d.cur["cells"]) and not any('id="e-c-e"' in c and 'y="-16"' in c for c in d.cur["cells"]), "only the short seal moves off its edge"
    assert not any("e-a-b" in x and "badge" in x for x in w) and not any("e-c-e" in x and "badge" in x for x in w), w
    assert any("e-a-c" in x and "badge" in x for x in w), w
    assert any("text tx touches the header" in x for x in w), w


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
    elif len(sys.argv) > 1:
        _sample().save(sys.argv[1])
        print("saved", sys.argv[1])
    else:
        _self_check()
        _self_check_more()
        _self_check_seal()
        print("dd self-check ok")
