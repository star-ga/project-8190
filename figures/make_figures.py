"""Draw the figures of the README from the stored results. Standard library only; the same input gives the same file.

Usage: python3 figures/make_figures.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(os.path.dirname(HERE), "experiments")
PAPER, TILE, INK, SOFT, LINE = "#faf5ea", "#f0e7d3", "#2b2620", "#6b6252", "#ddd1b8"
ORANGE, GREEN, GREY = "#c2491d", "#00806a", "#b9ad95"
SANS = "font-family='Helvetica, Arial, sans-serif'"
MONO = "font-family='Menlo, Consolas, DejaVu Sans Mono, monospace'"


def load(rel):
    with open(os.path.join(EXP, rel), encoding="ascii") as fh:
        return json.load(fh)


def text(x, y, s, size=15, fill=INK, anchor="start", weight=400, font=SANS):
    s = str(s).replace("&", "&amp;").replace("<", "&lt;")
    return f"<text x='{x:g}' y='{y:g}' {font} font-size='{size}' fill='{fill}' text-anchor='{anchor}' font-weight='{weight}'>{s}</text>"


def rect(x, y, w, h, fill, r=0):
    return f"<rect x='{x:g}' y='{y:g}' width='{w:g}' height='{h:g}' rx='{r}' fill='{fill}'/>"


def line(x1, y1, x2, y2, stroke=LINE, width=1, dash=""):
    d = f" stroke-dasharray='{dash}'" if dash else ""
    return f"<line x1='{x1:g}' y1='{y1:g}' x2='{x2:g}' y2='{y2:g}' stroke='{stroke}' stroke-width='{width}'{d}/>"


def column(x, base, w, h, fill):
    """A bar with a rounded top and a square foot."""
    r = min(4, w / 2, h)
    return (f"<path d='M{x:g} {base:g}V{base - h + r:g}Q{x:g} {base - h:g} {x + r:g} {base - h:g}H{x + w - r:g}"
            f"Q{x + w:g} {base - h:g} {x + w:g} {base - h + r:g}V{base:g}Z' fill='{fill}'/>")


def save(name, w, h, title, parts):
    body = "\n".join(parts)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' role='img' "
           f"aria-label='{title}'>\n<title>{title}</title>\n{rect(0, 0, w, h, PAPER, 10)}\n{body}\n</svg>\n")
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as fh:
        fh.write(svg)


def hero():
    rows = load("grid/grid_counts.json")["grid_after_1243"]
    p = [text(56, 78, "STARGA  /  PROJECT 8190", 14, SOFT, font=MONO),
         text(54, 150, "One Second", 62, weight=700),
         text(56, 192, "Satoshi Nakamoto, a timestamp and a letter matrix:", 19, SOFT),
         text(56, 218, "what the patterns are, and what they are not.", 19, SOFT),
         text(56, 292, "1,231,006,505 mod 8,190 = 365", 21, ORANGE, weight=700, font=MONO),
         text(56, 322, "3 January 2009, 18:15:05 UTC, block 0", 15, SOFT, font=MONO)]
    path = [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6)]
    assert "".join(rows[r][c] for r, c in path) == "IAMMRUHL"
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y, on = 620 + c * 66, 62 + r * 66, (r, c) in path
            p += [rect(x, y, 60, 60, GREEN if on else TILE, 6),
                  text(x + 30, y + 40, ch, 28, "#ffffff" if on else INK, "middle", 700, MONO)]
    save("hero.svg", 1140, 380, "Project 8190: One Second. The 4 by 7 letter grid with one path marked", p)


def clock():
    left, right, day = 60, 1080, 1230940800
    x = lambda s: left + (right - left) * s / 86400  # noqa: E731
    p = [text(left, 46, "One day has 86,400 seconds. The name rule keeps 11 of them.", 21, weight=700),
         text(left, 72, "Rule: Unix time mod 8,190 = 365. The second rule (mod 5,915 = 365) was chosen after we saw the timestamp.", 15, SOFT),
         rect(left, 140, right - left, 24, TILE, 4)]
    for h in range(0, 25, 3):
        p += [line(x(h * 3600), 168, x(h * 3600), 175, GREY), text(x(h * 3600), 193, f"{h:02d}:00", 13, SOFT, "middle", font=MONO)]
    for s in [s for s in range(86400) if (day + s) % 8190 == 365]:
        hit = (day + s) % 5915 == 365
        p.append(rect(x(s) - (4 if hit else 3), 126 if hit else 134, 8 if hit else 6, 52 if hit else 36, ORANGE if hit else GREEN, 3))
        if hit:
            p.append(text(x(s), 116, "18:15:05  Genesis block", 15, INK, "middle", 700))
    p += [rect(left, 216, 12, 12, GREEN, 2), text(left + 20, 227, "passes the name rule (10)", 14),
          rect(left + 220, 216, 12, 12, ORANGE, 2), text(left + 240, 227, "passes both rules (1)", 14),
          text(left, 258, "The number 365 was read from the timestamp itself, so this second could not fail. "
               "20,000 of 20,000 random timestamps pass the same way.", 14, SOFT)]
    save("clock.svg", 1140, 280, "Eleven seconds of 3 January 2009 pass the name rule, one passes both rules", p)


def byte_map():
    d, p, y = load("chain/byte_map.json"), [], 40
    p.append(text(60, y, "The same three bytes, 43 days apart", 21, weight=700))
    p.append(text(60, y + 26, "Each box is one byte of the input script. 2,354,411 = 23 EC EB in hex; block 93,091 holds it in reverse byte order.", 15, SOFT))
    y += 62
    names = (("A", "9 October 2010"), ("B", "21 November 2010"))
    for label, date in names:
        t = d[label]
        hit = t["hits"][0]
        p.append(text(60, y + 6, f"{date}  /  block {t['block']:,}", 17, weight=700))
        p.append(text(1080, y + 6, f"{t['input_script_bytes']} bytes, match at byte {hit['script_offset']}: {hit['bytes'].upper()}, inside {hit['field']}",
                      14, SOFT, "end"))
        for f in t["fields"]:
            for i in range(f["start"], f["start"] + f["length"]):
                on = hit["script_offset"] <= i < hit["script_offset"] + 3
                key = f["field"].startswith("public key")
                fill = ORANGE if on else GREEN if key else GREY if f["field"].startswith("signature") else LINE
                p.append(rect(60 + (i % 70) * 14.58, y + 22 + i // 70 * 26, 12.2, 22, fill, 2))
        y += 112
    for x, c, s in ((60, GREY, "signature (r, s)"), (220, GREEN, "public key (x, y)"), (390, LINE, "length and type bytes"), (580, ORANGE, "2,354,411")):
        p += [rect(x, y - 8, 12, 12, c, 2), text(x + 20, y + 3, s, 14)]
    p.append(text(60, y + 32, "Signatures and public keys look like random bytes. The 2011 holdout found no excess of this pattern.", 14, SOFT))
    save("bytes.svg", 1140, y + 52, "Input scripts of the transactions in blocks 84,201 and 93,091, byte by byte", p)


def word_control():
    c = load("words/le1_rerun.json")["controls"]["C2_dict_names"]
    hist, base, top = c["E1_hist"], 300, 14000
    h = lambda v: 190 * v / top  # noqa: E731
    p = [text(60, 46, "67% of random dictionary names also “speak”", 21, weight=700),
         text(60, 72, "20,000 name pairs, same letter map. Largest number of letters of one row that English words cover.", 15, SOFT)]
    for v in (0, 5000, 10000):
        p += [line(110, base - h(v), 1080, base - h(v)), text(100, base - h(v) + 5, f"{v:,}", 13, SOFT, "end")]
    for k, v in enumerate(hist):
        x = 170 + k * 120
        if v:
            p.append(column(x - 12, base, 24, max(h(v), 1), ORANGE if k == 7 else GREY))
        p.append(text(x, base + 22, k, 14, INK, "middle"))
        if k >= 5:
            p.append(text(x, base - h(v) - 9, f"{v:,}", 14, INK, "middle", 700 if k == 7 else 400))
    p += [text(590, base + 46, "letters covered (the grid of SATOSHI and NAKAMOTO scores 7, the maximum)", 14, SOFT, "middle")]
    save("words.svg", 1140, 366, "Histogram of the word control: 13,448 of 20,000 random names reach 7 of 7 letters", p)


def holdout():
    d = load("holdout/holdout_2011_v822controls.json")
    r = d["PRIMARY_v822_rule_coinbase_excluded"]
    counts = {int(k): v for k, v in r["full_histogram_value_count"].items()}
    base, x = 300, lambda v: 110 + (v - 20) * 9.7
    bars, tail = {}, 0
    for v, n in counts.items():
        if v < 120:
            bars[v // 2 * 2] = bars.get(v // 2 * 2, 0) + n
        else:
            tail += n
    h = lambda n: 180 * n / 1200  # noqa: E731
    p = [text(60, 46, "On new data the pattern is ordinary", 21, weight=700),
         text(60, 72, f"Transactions of 2011 that hold the pattern, against 10,000 random patterns. {r['controls_ge_T']:,} of them occur as often or more.", 15, SOFT)]
    for v in (0, 400, 800, 1200):
        p += [line(110, base - h(v), 1080, base - h(v)), text(100, base - h(v) + 5, f"{v:,}", 13, SOFT, "end")]
    for v, n in sorted(bars.items()):
        p.append(column(x(v) + 1, base, 17.4, max(h(n), 1), GREY))
    for v in range(20, 121, 20):
        p.append(text(x(v), base + 22, v, 14, INK, "middle"))
    t = r["T"]
    p += [line(x(t), 100, x(t), base, ORANGE, 2.5), text(x(t) - 10, 112, f"our pattern: {t}", 15, INK, "end", 700),
          text(1080, base - 14, f"{tail:,} more patterns at 120 or above, not drawn", 13, SOFT, "end"),
          text(595, base + 46, "transactions with the pattern (columns are 2 wide; vertical axis: number of random patterns)", 14, SOFT, "middle")]
    save("holdout.svg", 1140, 366, "2011 holdout: the pattern occurs in 46 transactions, the median random pattern in 49", p)


if __name__ == "__main__":
    for draw in (hero, clock, byte_map, word_control, holdout):
        draw()
    print("5 figures written")
