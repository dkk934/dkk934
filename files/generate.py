"""Reads config.json and writes snake.svg. Run: python generate.py"""
import json, random
from html import escape

cfg = json.load(open("config.json", encoding="utf-8"))
C, LINES, T = cfg["colors"], cfg["lines"], cfg["loop_seconds"]
CW, X0, LH, TOP = 9.6, 50, 48, 110
W = int(max(800, X0 * 2 + CW * max(map(len, LINES))))
H = TOP + LH * len(LINES) + 20

words = []
for row, line in enumerate(LINES):
    col = 0
    for word in line.split(" "):
        if word:
            words.append((word, X0 + col * CW, TOP + row * LH))
        col += len(word) + 1
targets = random.sample(range(len(words)), min(cfg["words_to_eat"], len(words)))

path, length = [(20, 20)], 0.0
def go(x, y):
    global length
    px, py = path[-1]
    length += abs(x - px) + abs(y - py)
    path.append((x, y))

go(W - 20, 20); go(W - 20, H - 15); go(20, H - 15); go(20, 20)   # roam first

letters, meals = {}, []          # when each letter vanishes; (start, end, x, y) per word
for i in targets:
    text, x, y = words[i]
    mid, lane = y - 5, y - 26
    go(20, lane); go(x - 16, lane); go(x - 16, mid)
    base = length
    letters[i] = [base + 16 + k * CW for k in range(len(text))]   # head reaches letter k
    end = x + len(text) * CW + 12
    go(end, mid)
    meals.append((base + 6, length, x + len(text) * CW / 2, mid))
    go(end, lane); go(20, lane)
go(20, 20)

f = lambda dist: f"{dist / length:.5f}"
loop = f'dur="{T}s" repeatCount="indefinite"'
def show(times, values):   # step animation of opacity
    return (f'<animate attributeName="opacity" calcMode="discrete" values="{";".join(values)}" '
            f'keyTimes="{";".join(times)}" {loop}/>')

out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
       'font-family="Consolas, Menlo, monospace" font-size="16">',
       f'<text x="{X0}" y="60" font-size="28" font-weight="bold" fill="{C["name"]}">{escape(cfg["name"])}</text>']

for i, (text, x, y) in enumerate(words):
    for k, ch in enumerate(text):
        anim = show(["0", f(letters[i][k])], ["1", "0"]) if i in letters else ""
        out.append(f'<text x="{x + k * CW:.1f}" y="{y}" fill="{C["text"]}">{escape(ch)}{anim}</text>')

# crumbs that burst out as each word is finished
for start, end, x, y in meals:
    a, b = end - 20, min(end + 70, length)
    for dx, dy in [(-22, -20), (0, -28), (22, -18), (-16, 18), (18, 20)]:
        out.append(f'<circle cx="{x}" cy="{y}" r="2.5" fill="{C["text"]}" opacity="0">'
                   + show(["0", f(a), f(b)], ["0", "1", "0"])
                   + "".join(f'<animate attributeName="{n}" values="{v};{v};{v+d};{v+d}" '
                             f'keyTimes="0;{f(a)};{f(b)};1" {loop}/>' for n, v, d in [("cx", x, dx), ("cy", y, dy)])
                   + "</circle>")

d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in path)
GAP = 10   # pixels between body segments
def motion(n, rotate=""):
    lag = n * GAP / length * T
    return f'<animateMotion path="{d}" begin="-{T - lag:.3f}s" {rotate}{loop}/>'

# body, tail first; one extra segment appears after every word eaten
base = cfg["start_length"]
total = base + len(meals)
for n in range(total, 0, -1):
    color = C["snake"] if n % 2 else C["snake_alt"]
    r = max(4.5, 9 - n * 0.25)
    grow = show(["0", f(meals[n - base - 1][1])], ["0", "1"]) if n > base else ""
    out.append(f'<circle r="{r:.1f}" fill="{color}"{" opacity=\"0\"" if grow else ""}>{motion(n)}{grow}</circle>')

# head: faces along +x and turns with the path
times, values = ["0"], ["0"]
for start, end, *_ in meals:
    times += [f(start), f(end)]; values += ["1", "0"]
tongue = (f'<path d="M10,0 H20 L25,-4 M20,0 L25,4" stroke="{C["tongue"]}" stroke-width="2" fill="none">'
          '<animate attributeName="opacity" values="1;0;1;0" keyTimes="0;0.15;0.3;0.45" '
          'calcMode="discrete" dur="1.4s" repeatCount="indefinite"/></path>')
eyes = "".join(f'<circle cx="3" cy="{s*5}" r="3.6" fill="#fff"/><circle cx="4.4" cy="{s*5}" r="1.8" fill="#0d1117"/>'
               for s in (-1, 1))
mouth = ('<g opacity="0">' + show(times, values) +
         '<path d="M0,0 L14,-9 L14,9 Z" fill="#490202">'
         '<animate attributeName="d" values="M0,0 L14,-1 L14,1 Z;M0,0 L14,-10 L14,10 Z;M0,0 L14,-1 L14,1 Z" '
         'dur="0.28s" repeatCount="indefinite"/></path></g>')
out.append(f'<g>{motion(0, "rotate=\"auto\" ")}{tongue}<ellipse rx="13" ry="11" fill="{C["snake"]}"/>{mouth}{eyes}</g>')
out.append("</svg>")
open("snake.svg", "w", encoding="utf-8").write("\n".join(out))
