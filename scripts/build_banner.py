"""Builds robot-story.svg, the animated banner in the profile README.

    python scripts/build_banner.py

One timeline (seconds) drives everything and is baked into CSS keyframes, so the
SVG needs no JavaScript and works as a plain image on GitHub.
"""
import math
from pathlib import Path

T = 50.0          # length of one loop
POSTER = 18.4     # frame shown when reduced motion is on
W, H = 900, 340
PX = 3            # size of one sprite pixel
K = 1.3           # cast and furniture scale

css, uid = [], [0]


# ---------------------------------------------------------------- keyframes
def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            f = 0 if b == a else (t - a) / (b - a)
            return tuple(x + (y - x) * f for x, y in zip(va, vb))
    return keys[-1][1]


def simplify(keys, tol):
    """Drop samples a straight line between their neighbours already covers."""
    if len(keys) < 3:
        return keys
    (a, va), (b, vb) = keys[0], keys[-1]
    worst, at = 0, 0
    for i in range(1, len(keys) - 1):
        t, v = keys[i]
        f = (t - a) / (b - a)
        e = max(abs(v[k] - va[k] - (vb[k] - va[k]) * f) / tol[k] for k in range(len(v)))
        if e > worst:
            worst, at = e, i
    if worst <= 1:
        return [keys[0], keys[-1]]
    return simplify(keys[:at + 1], tol)[:-1] + simplify(keys[at:], tol)


def anim(keys, fmt, timing="linear"):
    """Register an animation of length T and return its class name."""
    uid[0] += 1
    n = f"a{uid[0]}"
    if timing == "step-end":
        still = [v for t, v in keys if t <= POSTER][-1]
    else:
        still = interp(keys, POSTER)
    if keys[-1][0] < T:
        keys = keys + [(T, keys[-1][1])]
    frames, last = "", None
    for t, v in keys:
        p = num(t / T * 100)
        if p != last:
            frames += f"{p}%{{{fmt(v)}}}"
        last = p
    css.append(f".{n}{{{fmt(still)};animation:{n} {num(T)}s {timing} infinite}}@keyframes {n}{{{frames}}}")
    return n


def g(cls, inner, extra=""):
    return f'<g class="{cls}"{extra}>{inner}</g>'


def sampled(fn, fmt, tol, dt=0.05):
    n = round(T / dt)
    return anim(simplify([(i * dt, fn(i * dt)) for i in range(n + 1)], tol), fmt)


def show(spans):
    """Visible only inside the given (start, end) spans."""
    keys = [(0, (0,))]
    for a, b in sorted(spans):
        if a <= 0:
            keys = []
        keys += [(max(a, 0), (1,)), (min(b, T), (0,))]
    return anim(keys, lambda v: f"opacity:{num(v[0])}", "step-end")


def pose(steps, start=0.0):
    """[(time, value, seconds to get there)] -> keys that hold between moves."""
    keys, cur = [(0, (start,))], start
    for t, v, d in steps:
        if t > keys[-1][0]:
            keys.append((t, (cur,)))
        keys.append((t + d, (v,)))
        cur = v
    return keys


def shake(t0, t1, mid, amp, period, rest):
    out, t, s = [], t0, 1
    while t < t1 - period / 2:
        out.append((t, mid + amp * s, period / 2))
        t, s = t + period / 2, -s
    return out + [(t, rest, .25)]


rot = lambda v: f"transform:rotate({num(v[0])}deg)"
shift_y = lambda v: f"transform:translateY({num(v[0])}px)"
scale = lambda v: f"transform:scale({num(v[0])})"


# ------------------------------------------------------------------- pixels
PAL = dict(w="#e8ecea", s="#8a9693", d="#0d1a16", g="#5cffb1", a="#ffb454", o="#d98a2b",
           v="#7c4dff", V="#5a32c8", l="#e6d8ff", m="#ff5fa2", M="#c93c7c", c="#6fe9ff", y="#ffe066",
           b="#3f8cff", B="#2a62c4", n="#16386e", Y="#ffd23f", O="#ff7a45", p="#ff6b9d", r="#ff5a5a",
           k="#26332f", K="#3b4d47", t="#58c7ff", e="#2fae76")


def pix(rows, ox=0, oy=0, px=PX, pal=None):
    if isinstance(rows, str):
        rows = rows.split()
    paths = {}
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            c, n = row[x], 1
            while x + n < len(row) and row[x + n] == c:
                n += 1
            if c != ".":
                paths.setdefault(c, []).append(f"M{num((ox+x)*px)} {num((oy+y)*px)}h{num(n*px)}v{num(px)}h{num(-n*px)}z")
            x += n
    return "".join(f'<path fill="{(pal or PAL)[c]}" d="{"".join(p)}"/>' for c, p in paths.items())


FONT = {
    "A": "EHHVHHH", "B": "UHHUHHU", "C": "EHGGGHE", "D": "UHHHHHU", "E": "VGGUGGV", "F": "VGGUGGG",
    "G": "EHGNHHE", "H": "HHHVHHH", "I": "E44444E", "J": "72222IC", "K": "HIKOKIH", "L": "GGGGGGV",
    "M": "HRLLHHH", "N": "HPLJHHH", "O": "EHHHHHE", "P": "UHHUGGG", "Q": "EHHHLID", "R": "UHHUKIH",
    "S": "FGGE11U", "T": "V444444", "U": "HHHHHHE", "V": "HHHHHA4", "W": "HHHLLRH", "X": "HHA4AHH",
    "Y": "HHA4444", "Z": "V1248GV", "!": "4444404", "?": "EH12404", ".": "0000004", ",": "0000048",
    "'": "4400000", " ": "0000000", "+": "044V440",
}


def text(s, x, y, color, px=2):
    rows = []
    for r in range(7):
        rows.append(".".join(f"{int(FONT[ch][r], 32):05b}" for ch in s).replace("0", ".").replace("1", "x"))
    return f'<g transform="translate({num(x)} {num(y)})">{pix(rows, px=px, pal={"x": color})}</g>'


# -------------------------------------------------------------------- stage
TOP, LOW = 254, 288
LEVELS = [(-150, LOW), (14, LOW), (66, TOP), (262, TOP), (306, LOW), (322, LOW), (366, TOP), (384, TOP),
          (428, LOW), (444, LOW), (488, TOP), (502, TOP), (546, LOW), (560, LOW), (604, TOP), (868, TOP), (912, LOW), (1100, LOW)]


def ground(x):
    for (a, ya), (b, yb) in zip(LEVELS, LEVELS[1:]):
        if a <= x <= b:
            return ya + (yb - ya) * (1 - math.cos(math.pi * (x - a) / (b - a))) / 2
    return LOW


def slope(x):
    return math.degrees(math.atan((ground(x + 1) - ground(x - 1)) / 2))


# --------------------------------------------------------------- characters
class Actor:
    def __init__(self, start, moves, hops=(), lean=(), drop=(), stride=46):
        self.start, self.moves, self.hops, self.drop, self.stride = start, moves, hops, pose(drop), stride
        self.lean = pose(lean)

    def x(self, t):
        x = self.start
        for a, b, to in self.moves:
            if t >= b:
                x = to
            elif t > a:
                f = (t - a) / (b - a)
                e = min(.35 / (b - a), .5)           # short ease at both ends
                k = 1 / (1 - e)
                f = k * f * f / (2 * e) if f < e else 1 - k * (1 - f) ** 2 / (2 * e) if f > 1 - e else k * (f - e / 2)
                return x + (to - x) * f
        return x

    def speed(self, t):
        return abs(self.x(t + .05) - self.x(t - .05)) / .1

    def swing(self, t):
        return math.sin(2 * math.pi * self.x(t) / self.stride) * min(1, self.speed(t) / 40)

    def at(self, t):
        x = self.x(t)
        y = ground(x) - 2.5 * (1 - abs(self.swing(t))) * min(1, self.speed(t) / 40)
        for a, d, h in self.hops:
            if a < t < a + d:
                f = (t - a) / d
                y -= 4 * h * f * (1 - f)
        r = max(-13, min(13, slope(x) * .4))
        return x, y + interp(self.drop, t)[0], r + interp(self.lean, t)[0]

    def wrap(self, inner):
        c = sampled(self.at, lambda v: f"transform:translate({num(v[0])}px,{num(v[1])}px) rotate({num(v[2])}deg)", (.5, .4, .8))
        return g(c, f'<g transform="scale({K})">{inner}</g>')

    def legs(self, art, dx, hip, bend=()):
        """Two legs swinging from the hip; `bend` poses them for kneeling."""
        out = ""
        for side, sign in ((-1, -1), (1, 1)):
            b = pose([(t, v * sign, d) for t, v, d in bend])
            c = sampled(lambda t: (30 * sign * self.swing(t) + interp(b, t)[0],), rot, (2.5,))
            out += f'<g transform="translate({side*dx} {hip})">{g(c, art)}</g>'
        return out


def flip(turns, start=1):
    return anim([(0, (start,))] + [(t, (v,)) for t, v in turns], lambda v: f"transform:scaleX({v[0]})", "step-end")


def faces(art, timeline, ox, oy, blinkable, offset):
    """Swap expressions at set times and add blinks to the calm ones."""
    spans = {k: [] for k in art}
    ends = [t for t, _ in timeline[1:]] + [T]
    for (a, name), b in zip(timeline, ends):
        cur, t = a, math.ceil((a - offset) / 2.9) * 2.9 + offset
        while name in blinkable and t < b - .3:
            if t > a + .3:
                spans[name].append((cur, t))
                spans["blink"].append((t, t + .13))
                cur = t + .13
            t += 2.9
        spans[name].append((cur, b))
    return "".join(g(show(s), pix(art[k], ox, oy)) for k, s in spans.items() if s)


def arm(x, y, art, steps, start=0.0):
    return f'<g transform="translate({x} {y})">{g(anim(pose(steps, start), rot, "ease-in-out"), art)}</g>'


def talk(spans):
    steps = []
    for a, b in spans:
        t = a
        while t < b - .15:
            steps += [(t, -2, .11), (t + .13, 0, .11)]
            t += .3
    return anim(pose(steps), shift_y)


# --- hero: white shell, amber bow tie, antenna that shows his mood
hero = Actor(-45, [(0.3, 4.0, 178), (8.7, 11.9, 553), (12.9, 14.0, 632), (25.6, 31.0, 178), (40.6, 44.4, -45)],
             hops=[(4.5, .35, 12), (4.9, .3, 8), (32.6, .3, 9), (33.0, .3, 9), (39.7, .35, 10), (40.1, .35, 10)],
             lean=[(8.2, -4, .3), (11.6, 30, .25), (12.0, -16, .25), (12.35, 0, .3), (24.0, 7, .6), (30.9, 0, .3),
                   (34.3, 90, .45), (36.9, 0, .5), (40.6, 0, .1)],
             drop=[(17.0, 5, .3), (23.4, 0, .5), (34.3, -27, .45), (36.9, 0, .5)])
HERO_FACE = dict(
    calm=".......... ...gg..gg. ...gg..gg. .......... ...g..g... ....gg....",
    blink=".......... .......... ...gg..gg. .......... ...g..g... ....gg....",
    love=".p.p..p.p. .ppp..ppp. ..p....p.. .......... ...gggg... ....gg....",
    smug="..ggg..... .......ggg ...gg..gg. .......... ......g... ...ggg....",
    happy=".......... ...gg..gg. ..g..gg..g .......... ..gggggg.. ...gggg...",
    shock="..ggg.ggg. ..g.g.g.g. ..ggg.ggg. .......... ....ggg... ....ggg...",
    sad="...g...g.. ..g.....g. ..gg...gg. .......... ....ggg... ...g...g..",
    out=".g.g..g.g. ..g....g.. .g.g..g.g. .......... ...ggggg.. ..........")
hero_face = faces(HERO_FACE, [(0, "calm"), (4.3, "love"), (7.6, "smug"), (11.6, "shock"), (12.6, "calm"), (14.1, "happy"),
                              (15.5, "calm"), (17.0, "love"), (21.6, "shock"), (23.6, "sad"), (32.2, "shock"), (33.4, "sad"),
                              (34.7, "out"), (36.9, "sad"), (38.3, "calm"), (39.6, "happy")], -5, -17, ("calm", "happy", "smug"), .8)
HERO_HEAD = """.wwwwwwwwwwww. wwddddddddddww wwddddddddddww wwddddddddddww wwddddddddddww wwddddddddddww
wwddddddddddww wwwwwwwwwwwwww .ssssssssssss."""
HERO_BODY = "wwaaooaaww wwaaooaaww wwwwwwwwww wwwwwwggww ssssssssss"
hand_a = pix("ss ss ss ss aa aa", -1, 0)
hero_front = [(5.0, -60, .2), (5.8, 0, .3), (7.7, -150, .25), (8.0, -120, .15), (8.2, -70, .2), (11.6, -150, .2), (12.4, -70, .3)]
hero_front += [(17.0, -100, .35), (22.9, 0, .5)] + shake(32.2, 34.1, -140, 35, .34, 0) + [(36.6, 0, .1), (39.7, -165, .25), (40.5, 0, .3)]
hero_back = [(4.6, 60, .2), (5.8, 0, .3), (11.6, 130, .2), (12.4, 0, .3)] + shake(14.1, 15.4, -150, 28, .32, 0)
hero_back += [(17.0, 40, .3), (22.9, 0, .4)] + shake(32.3, 34.1, -140, 35, .34, 0) + [(39.7, 165, .25), (40.5, 0, .3)]
antenna = anim(pose([(4.4, -14, .1), (4.6, 14, .12), (4.8, 0, .15), (21.7, -20, .1), (23.4, 88, .7), (38.3, 0, .4)]), rot, "ease-in-out")
tears = "".join(f'<rect class="tear" style="animation-delay:{d}s" x="{x}" y="-36" width="3" height="6" fill="#58c7ff"/>'
                for x, d in ((-9, -.1), (9, -.55), (0, -.85)))
hearts = "".join(f'<g transform="translate({x} -70)"><g class="float" style="animation-delay:{d}s">{pix(".p.p. ppppp ppppp .ppp. ..p..", -2.5, 0, 2)}</g></g>'
                 for x, d in ((-14, -.2), (4, -.9), (18, -1.5)))
halfL = pix("..pp... .pppp.. pppp... ppppp.. .ppp... ..ppp.. ...p...", -7, -7, 3)
halfR = pix("...pp.. .pppp.. ..pppp. .ppppp. ...ppp. ..pp... ...p...", -1, -7, 3)
broken = f'<g transform="translate(0 -84)">{g(show([(23.6, 27.4)]), g("holo", g(anim(pose([(24.0, -24, .3), (26.6, -60, .8)]), rot, "ease-in"), halfL) + g(anim(pose([(24.0, 24, .3), (26.6, 60, .8)]), rot, "ease-in"), halfR)))}</g>'
hero_svg = hero.wrap(
    g(show([(4.4, 7.5), (17.2, 21.4)]), hearts) + broken +
    g(flip([(31.2, -1), (43.0, 1), (43.5, -1), (49, 1)]),
      arm(-13, -24, hand_a, hero_back) +
      hero.legs(pix("ss ss sss", -1, 0), 7, -9, [(17.0, -52, .3), (23.4, 0, .4)]) +
      f'<g transform="translate(0 -9)">{pix(HERO_BODY, -5, -5)}</g>' +
      g(talk([(4.6, 5.6), (7.7, 8.4), (14.2, 15.3), (15.7, 16.4), (17.3, 19.2), (32.2, 34.0), (35.0, 36.5), (39.7, 40.5)]),
        f'<g transform="translate(0 -54)">{g(antenna, pix("aa aa .s .s", -1, -4))}</g>' + pix(HERO_HEAD, -7, -18) + hero_face +
        g(show([(24.3, 32.0), (33.6, 38.0)]), tears)) +
      arm(12, -24, hand_a, hero_front)))

# --- friend: short, wide, one big eye, yellow cap worn backwards
friend = Actor(-120, [(0.3, 4.1, 104), (40.3, 43.6, -120)], stride=34,
               hops=[(6.2, .3, 7), (6.6, .3, 7), (7.0, .3, 7), (22.0, .4, 14), (32.8, .45, 20), (37.0, .3, 8)],
               lean=[(5.4, 8, .2), (5.7, 0, .2), (38.3, 8, .2), (38.6, 0, .2), (38.9, 8, .2), (39.2, 0, .2)])
FR_FACE = dict(
    calm=".......... ....OOOO.. ....OOnO.. ....OOnO.. ....OOOO.. ..........",
    blink=".......... .......... .......... ....OOOO.. .......... ..........",
    big="...OOOOO.. ..OOOOOOO. ..OOOnOOO. ..OOOOOOO. ...OOOOO.. ..........",
    happy=".......... ....OOOO.. ...OO..OO. ...O....O. .......... ..........",
    flat=".......... .......... ...OOOOOO. ....OOnO.. .......... ..........",
    worry="......OO.. ....OOO... ....OOOO.. ....OnOO.. ....OOOO.. ..........")
fr_face = faces(FR_FACE, [(0, "calm"), (5.3, "big"), (6.0, "happy"), (8.8, "calm"), (17.2, "happy"), (21.6, "big"), (24.2, "worry"),
                          (31.2, "calm"), (32.7, "big"), (34.9, "flat"), (36.9, "happy"), (40.2, "calm")], -4, -14, ("calm", "worry"), 1.9)
FR_CAP = "....YYYYYYYY.. ..YYYYYYYYYYY. YYYYYYYYYYYYYY YYYYYYYYYYYYYY"
FR_HEAD = """bbbnnnnnnnnnnb bbbnnnnnnnnnnb bbbnnnnnnnnnnb bbbnnnnnnnnnnb bbbnnnnnnnnnnb bbbnnnnnnnnnnb bbbbbbbbbbbbbb
BbbbbbBbBbBbbB"""
FR_BODY = "OOOOOOOOOOOOOO OOOOOOwwOOOOOO OOOOOOOOOOOOOO .BBBBBBBBBBBB."
hand_b = pix("OO OO OO bb bb", -1, 0)
fr_front = [(5.4, -85, .15), (5.7, 0, .2)] + shake(6.1, 7.4, -110, 30, .36, 0) + [(8.8, -150, .2)] + shake(9.0, 11.4, -150, 25, .4, 0)
fr_front += [(32.7, -150, .15), (33.6, 0, .3), (36.9, -165, .2), (38.0, -80, .2)] + shake(38.2, 39.3, -85, 14, .4, -30) + [(40.2, 0, .3)]
fr_back = [(22.0, 150, .15), (23.0, 0, .3), (32.7, 150, .15), (33.6, 0, .3)]
friend_svg = friend.wrap(
    g(flip([(5.4, 1), (40.2, -1), (49, 1)]),
      arm(-19, -21, hand_b, fr_back) + friend.legs(pix("BB BBB", -1, 0), 10, -6) +
      f'<g transform="translate(0 -6)">{pix(FR_BODY, -7, -4)}</g>' +
      g(talk([(6.0, 7.5), (32.8, 34.0), (36.9, 38.6), (39.0, 40.0)]), pix(FR_CAP, -8, -18) + pix(FR_HEAD, -7, -14) + fr_face) +
      arm(18, -21, hand_b, fr_front)))

# --- her: violet hair shell and ponytail, pink jacket, headphones, busy
her = Actor(736, [(44.7, 45.5, 704), (46.3, 47.1, 736)], stride=30, lean=[(45.5, 0, .1), (45.6, -16, .25), (46.0, 0, .25)])
HER_FACE = dict(
    calm="..c......c ...cc..cc. ...cc..cc. .......... ....cc.... ..........",
    blink=".......... .......... ..ccc..ccc .......... ....cc.... ..........",
    look="..c......c ...cc..cc. ...cc..cc. .......... ....ccc... ..........",
    think=".......ccc ..cc...... ...cc..cc. .......... .....cc... ..........",
    flat=".......... ..cccc.ccc ...cc..cc. .......... ...cccc... ..........",
    happy="..c......c ...cc..cc. ..c..cc..c .......... ...c..c... ....cc....")
her_face = faces(HER_FACE, [(0, "calm"), (16.4, "look"), (19.5, "think"), (21.3, "flat"), (23.6, "calm"), (44.4, "look"),
                            (46.2, "happy"), (49.0, "calm")], -4, -20, ("calm", "look"), 2.4)
HER_HEAD = """...vvvvvvvv... .vvvvvvvvvyyv. vvvvvvvvvvyyvv vvvddddddddddv vvvddddddddddv vvcddddddddddv
vvcddddddddddv vvcddddddddddv vvvddddddddddv vVvllllllllll. .V..llllllll.."""
HER_BODY = "..mmccmm.. ..mmccmm.. .mmmccmmm. ..mmccmm.. ..MmmmmM.. .mmmmmmmm. mmmmmmmmmm"
hand_h = pix("mm mm mm ll ll", -1, 0, 2.6)
TYPING = [(0, 16.3), (24.0, 44.3), (48.4, T)]
IDLE = [(16.3, 24.0), (44.3, 48.4)]
typing = g(show(TYPING), '<g transform="translate(7 -33)"><g class="tapA">' + hand_h + '</g></g><g transform="translate(10 -33)"><g class="tapB">' + hand_h + "</g></g>")
her_front = [(19.6, -145, .3), (21.2, -95, .2)] + shake(21.5, 22.7, -100, 22, .36, 0) + [(45.6, -40, .2), (46.1, -100, .3), (47.6, -110, .2), (48.1, 0, .3)]
her_svg = her.wrap(
    g(flip([(16.3, -1), (23.6, 1), (44.3, -1), (46.2, 1)]),
      f'<g transform="translate(-17 -58)"><g class="tail">{pix("..VV .VVV VVVV VVV. VVV. VV.. V...", -3, 0)}</g></g>' +
      g(show(IDLE), arm(-10, -33, hand_h, [])) +
      her.legs(pix("ll ll ll ll MMM", -1, 0), 5, -15) + f'<g transform="translate(0 -15)">{pix(HER_BODY, -5, -7)}</g>' +
      g(anim(pose(shake(21.4, 22.6, 0, 7, .34, 0)), rot, "ease-in-out"),
        g(talk([(21.5, 23.0), (46.9, 48.2)]), pix(HER_HEAD, -7, -23) + her_face)) +
      typing + g(show(IDLE), arm(9, -33, hand_h, her_front))))

# --- desk: monitor, mug with steam
code = "".join(f'<rect class="code" style="animation-delay:{num(-i*.7)}s" x="{x}" y="{-61+i*5}" width="{w}" height="2.5" fill="{c}"/>'
               for i, (x, w, c) in enumerate(((-17, 20, "#5cffb1"), (-12, 24, "#6fe9ff"), (-12, 14, "#ff5fa2"), (-7, 21, "#5cffb1"), (-17, 12, "#ffe066"))))
desk = (f'<g transform="translate(824 {TOP}) scale({K})"><rect x="-23" y="-68" width="46" height="34" fill="#3b4d47"/><rect x="-20" y="-65" width="40" height="28" fill="#0a1512"/>'
        f'{code}<rect x="-3" y="-34" width="6" height="7" fill="#3b4d47"/><rect x="-10" y="-29" width="20" height="3" fill="#3b4d47"/>'
        '<rect x="-46" y="-26" width="80" height="4" fill="#8a9693"/><rect x="-40" y="-22" width="4" height="22" fill="#3b4d47"/><rect x="25" y="-22" width="4" height="22" fill="#3b4d47"/>'
        '<rect x="-40" y="-29" width="13" height="3" fill="#26332f"/></g>')
MUG = (824 + 27 * K, TOP - 26 * K)
mug = (f'<g transform="translate({num(MUG[0])} {num(MUG[1])}) scale({K})"><rect class="steam" x="-2" y="-17" width="2" height="5" fill="#8a9693"/>'
       '<rect class="steam" style="animation-delay:-1.2s" x="2" y="-18" width="2" height="5" fill="#8a9693"/>'
       '<rect x="-5" y="-10" width="10" height="10" fill="#ffe066"/><path fill="none" stroke="#ffe066" stroke-width="2" d="M5-8h3v5h-3"/></g>')

# --- the flower has its own track: pocket, hand, floor, her hand, mug
FLOOR = (676, TOP)


def flower_at(t):
    if t < 23.0:
        x, y, r = hero.at(t)
        reach = interp(pose([(17.0, 1, .35)]), t)[0]
        return x + 31 + 9 * reach, y - 22 - 11 * reach, r * .5
    if t < 24.4:                              # slips out of his hand and bounces
        x, y, _ = hero.at(23.0)
        f = (t - 23.0) / .7
        if f < 1:
            return x + 40 + (FLOOR[0] - 8 - x - 40) * f, y - 33 + (FLOOR[1] - 3 - y + 33) * f * f, 90 * f
        f = (t - 23.7) / .7
        return FLOOR[0] - 8 + 8 * f, FLOOR[1] - 3 - 28 * f * (1 - f), 90
    if t < 45.85:
        return FLOOR[0], FLOOR[1] - 3, 90
    x, y, _ = her.at(t)
    f = min(1, (t - 45.85) / .4)
    hx, hy = x + (-20 + 52 * f), y - 38
    if t < 45.85 + .4:
        return FLOOR[0] + (hx - FLOOR[0]) * f, FLOOR[1] - 3 + (hy - FLOOR[1] + 3) * f, 90 * (1 - f)
    if t < 47.2:
        return hx, hy, 0
    f = min(1, (t - 47.2) / .5)               # one tidy arc into the mug
    f = f * f * (3 - 2 * f)
    return hx + (MUG[0] - hx) * f, hy + (MUG[1] - 10 - hy) * f - 90 * f * (1 - f), 0


flower_art = pix(".ppp. ppppp ppypp ppppp .ppp. ..e.. ..eee ..e.. ..e..", -2.5, -9, 3)
flower = g(sampled(flower_at, lambda v: f"transform:translate({num(v[0])}px,{num(v[1])}px) rotate({num(v[2])}deg)", (.5, .5, 1.5)),
           g(anim(pose([(8.1, 1.25, .2), (8.3, 1, .12), (49.5, 0, .4)]), scale), flower_art))


# ------------------------------------------------------------------ bubbles
def bubble(t0, t1, x, y, lines, color, icon=""):
    w = max(len(s) for s in lines) * 12 - 2 + 18
    h = len(lines) * 19 - 5 + 16
    left = max(12 - x, min(888 - x - w, -w / 2))
    top = -h - 8
    box = (f'<path fill="#0d1512" stroke="{color}" stroke-width="2" d="M{num(left+3)} {top}h{w-6}v3h3v{h-6}h-3v3H5l-5 7-5-7H{num(left+3)}v-3h-3v-{h-6}h3z"/>')
    body = "".join(text(s, left + (w - len(s) * 12 + 2) / 2, top + 8 + i * 19, "#e8ecea") for i, s in enumerate(lines))
    pop = anim(pose([(t0, 1.08, .14), (t0 + .14, 1, .1), (t1 - .12, 0, .12)]), scale)
    return f'<g transform="translate({num(x)} {num(y)})">{g(pop, box + body)}</g>'


AMB, BLU, PNK = "#ffb454", "#3f8cff", "#ff5fa2"
hx, fx, px_ = 178, 104, 736
bubbles = "".join([
    bubble(1.4, 3.8, px_, 148, ["TAP TAP TAP"], PNK),
    bubble(4.6, 5.8, hx, 150, ["WOW!"], AMB),
    bubble(6.0, 7.6, fx + 6, 172, ["GO TALK", "TO HER!"], BLU),
    bubble(7.7, 8.7, hx, 150, ["WATCH THIS."], AMB),
    bubble(11.7, 12.7, 553, 186, ["OOPS"], AMB),
    bubble(14.2, 15.4, 632, 150, ["HI!"], AMB),
    bubble(15.6, 16.5, 632, 150, ["AHEM."], AMB),
    bubble(17.3, 19.4, 632, 156, ["ACCEPT MY", "PULL REQUEST?"], AMB),
    bubble(19.7, 21.2, px_, 148, ["REVIEWING..."], PNK),
    bubble(21.4, 23.4, px_, 148, ["NOPE.", "MERGE CONFLICT!"], PNK),
    bubble(32.2, 33.6, hx + 24, 150, ["SHE CLOSED IT!"], AMB),
    bubble(33.7, 34.9, fx, 172, ["WHAT?!"], BLU),
    bubble(35.0, 36.6, hx + 58, 196, ["I'M DEPRECATED."], AMB),
    bubble(36.9, 38.6, fx + 6, 172, ["NEXT TIME,", "WRITE TESTS!"], BLU),
    bubble(38.9, 40.2, fx + 6, 172, ["BATTERIES?", "MY TREAT."], BLU),
    bubble(46.9, 48.6, px_, 148, ["FREE FLOWER."], PNK),
])

# a "!" for the moment he sees her
alert = f'<g transform="translate({hx+46} 176)">{g(anim(pose([(4.2, 1.2, .12), (4.35, 1, .1), (4.9, 0, .1)]), scale), pix("yy yy yy .. yy", -1, -5, 4))}</g>'

captions = [(.4, 4.2, "> 2 idle processes found"), (4.5, 8.2, "> crush.detected = true"), (8.6, 13.8, "> ./propose.sh --confidence 100"),
            (14.2, 16.4, "> ping her... no reply"), (17.2, 19.4, "> git push origin heart"), (19.6, 21.2, "> awaiting review..."),
            (21.5, 25.4, "> 403: feelings forbidden"), (25.8, 31, "> git reset --hard"), (32.2, 36.6, "> bestie.debug(heartbreak)"),
            (36.9, 43.6, "> recharging self-esteem..."), (44.6, 49.4, "> orphaned flower adopted")]
caps = "".join(f'<text class="hud {anim(pose([(a, 1, .25), (b - .25, 0, .25)]), lambda v: f"opacity:{num(v[0])}")}" x="860" y="322" text-anchor="end">{s.replace(">", "&gt;")}</text>'
               for a, b, s in captions)

# -------------------------------------------------------------------- scene
wave = "M" + " ".join(f"{x} {num(ground(x)+1.5)}" for x in range(-4, 908, 4))
stars = "".join(f'<rect class="star" style="animation-delay:-{num(i*1.3%5)}s" x="{(i*197+430)%860+20}" y="{(i*61)%120+18}" width="2" height="2" fill="#5cffb1"/>' for i in range(16))
city = "".join(f"M{x} 300v-{h}h{w}v{h}z" for x, w, h in ((0, 34, 70), (38, 22, 104), (64, 40, 58), (112, 26, 88), (142, 48, 66), (196, 20, 118), (220, 44, 76), (270, 30, 96), (306, 52, 60),
       (364, 24, 110), (392, 46, 72), (444, 22, 92), (472, 50, 62), (528, 28, 114), (560, 44, 80), (610, 24, 98), (640, 50, 64), (696, 26, 120), (728, 44, 74), (778, 30, 102), (814, 48, 68), (866, 34, 90)))

base_css = """.name{font:700 54px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#e8ecea;letter-spacing:-1.5px}
.hud{font:400 12px 'Cascadia Code',Consolas,Menlo,monospace;fill:#8a9693}
.wave,.glow{fill:none;stroke:#5cffb1;stroke-linejoin:round;stroke-dasharray:1400;animation:draw 2.4s ease-out both}
.wave{stroke-width:3}.glow{stroke-width:11;stroke-opacity:.16}
.cursor{animation:cursor 1.1s steps(1) infinite}.star{opacity:.25;animation:star 5s ease-in-out infinite}
.tear{animation:tear .95s ease-in infinite}.float{animation:float 2s ease-out infinite}.holo{opacity:.9;animation:holo 1.4s ease-in-out infinite}
.tapA{transform:rotate(-78deg);animation:tap .3s ease-in-out infinite alternate}.tapB{transform:rotate(-70deg);animation:tap .3s -.3s ease-in-out infinite alternate}
.tail{animation:tail 2.4s ease-in-out infinite alternate}.code{transform-box:fill-box;transform-origin:0 0;animation:code 3.5s steps(6) infinite}
.steam{opacity:.4;animation:steam 2.4s ease-out infinite}
@keyframes draw{from{stroke-dashoffset:1400}to{stroke-dashoffset:0}}@keyframes cursor{50%{fill-opacity:0}}
@keyframes star{50%{opacity:.7}}@keyframes tear{from{transform:translateY(0);opacity:1}to{transform:translateY(36px);opacity:0}}
@keyframes float{from{transform:translateY(8px);opacity:0}25%{opacity:1}to{transform:translateY(-30px);opacity:0}}
@keyframes holo{50%{opacity:.6}}@keyframes tap{from{transform:rotate(-86deg)}to{transform:rotate(-66deg)}}
@keyframes tail{from{transform:rotate(-4deg)}to{transform:rotate(9deg)}}@keyframes code{0%{transform:scaleX(0)}60%,to{transform:scaleX(1)}}
@keyframes steam{from{transform:translateY(4px);opacity:0}40%{opacity:.6}to{transform:translateY(-8px);opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""

title = "Arjun Singh. A pixel cartoon: a robot offers a flower to a busy robot at her desk, gets turned down, and his best friend cheers him up."
svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title}">
<style>
{base_css}
{chr(10).join(css)}
</style>
<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<linearGradient id="under" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5cffb1" stop-opacity=".12"/><stop offset="1" stop-color="#5cffb1" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="#07090a"/>
<path stroke="#5cffb1" stroke-opacity=".06" d="M90 0V340M180 0V340M270 0V340M360 0V340M450 0V340M540 0V340M630 0V340M720 0V340M810 0V340M0 50H900M0 110H900M0 170H900M0 230H900"/>
{stars}
<path fill="#0b1311" d="{city}"/>
<path fill="#07090a" d="{wave} 908 340 -4 340z"/><path fill="url(#under)" d="{wave} 908 340 -4 340z"/>
<path class="glow" pathLength="1400" d="{wave}"/><path class="wave" pathLength="1400" d="{wave}"/>
<text class="name" x="40" y="72">Arjun Singh</text>
<text class="hud" x="40" y="322">$ ngspice arjun.cir  ✓ simulation completed successfully<tspan class="cursor" fill="#5cffb1"> ▌</tspan></text>
{caps}
<g shape-rendering="crispEdges">
{desk}
{her_svg}
{friend_svg}
{hero_svg}
{flower}
{mug}
{alert}
{bubbles}
</g>
</g>
</svg>
"""
out = Path(__file__).resolve().parent.parent / "robot-story.svg"
out.write_text(svg, encoding="utf-8", newline="\n")
print(out.name, len(svg.encode()) // 1024, "KB,", len(css), "animated parts")
