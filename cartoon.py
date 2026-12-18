from PIL import Image, ImageDraw, ImageFont
import random
from pathlib import Path
from functools import lru_cache


@lru_cache(maxsize=64)
def font(size):
    return ImageFont.truetype(FONT, size)


from math import *

FONT = str(Path(__file__).parent / "static" / "Mixed.ttf")
S = 2
ink = "#341e30"
gold = "#ffca53"
cream = "#fff4cd"


def E(x, y, a, b, c, o=None, w=2):
    d.ellipse(
        ((x - a) * S, (y - b) * S, (x + a) * S, (y + b) * S),
        fill=c,
        outline=o,
        width=int(S * w),
    )


def P(p, c, o=None):
    d.polygon([(x * S, y * S) for x, y in p], fill=c)
    if o:
        L(p + [p[0]], 2, o)


def L(p, w, c):
    d.line([(x * S, y * S) for x, y in p], fill=c, width=round(w * S), joint="curve")


def R(x, y, a, b, c, r=4, o=None):
    d.rounded_rectangle((x * S, y * S, a * S, b * S), r * S, c, o, 2 * S)


def limb(p, w, c):
    for col, z in [(ink, w + 4), (c, w)]:
        L(p, z, col)
        for x, y in p:
            E(x, y, z / 2, z / 2, col)


def text(s, y, size, c):
    while size >= 9:
        f = font(size * S)
        if f.getlength(s) < 328 * S:
            break
        size -= 1
    d.text(
        (180 * S, y * S),
        s,
        font=f,
        anchor="mm",
        fill=c,
        stroke_width=1,
        stroke_fill=ink,
    )


def garden(day):
    global d
    random.seed(9)
    im = Image.new("RGB", (720, 1280))
    d = ImageDraw.Draw(im)
    for y in range(420):
        a, b = (
            ([53, 170, 206], [255, 231, 148])
            if day
            else ([15, 20, 59], [114, 106, 170])
        )
        L(
            [(0, y), (360, y)],
            2,
            tuple(round(u + (v - u) * y / 420) for u, v in zip(a, b)),
        )
    if not day:
        for i in range(86):
            E(random.randrange(360), random.randrange(270), 1, 1, cream)
    E(259, 155, 40, 40, "#ffdf76" if day else cream)
    for x in range(-20, 420, 37):
        E(x, 339, 58, random.randrange(60, 126), "#509b70" if day else "#2d4463")
    R(-5, 364, 365, 650, "#d6a25b" if day else "#756080")
    R(12, 235, 170, 392, "#e99863" if day else "#a65759", 3, ink)
    P([(-10, 245), (38, 163), (142, 163), (195, 245)], "#b93b32", ink)
    for i in range(11):
        L([(38 + i * 10, 166), (-7 + i * 20, 242)], 4, "#e86b3c")
    R(0, 239, 189, 252, "#722f39", 4, ink)
    R(44, 275, 113, 392, "#532c37", 5, ink)
    R(55, 282, 106, 392, "#ffb24b")
    for x in [28, 135]:
        R(x - 6, 260, x + 6, 390, "#ffbd74", 1)
        R(x - 10, 255, x + 10, 267, "#963c35")
    P(
        [
            (300, 386),
            (321, 195),
            (300, 103),
            (337, 168),
            (364, 117),
            (346, 218),
            (350, 387),
        ],
        "#593347",
        ink,
    )
    for i in range(28):
        x = random.randrange(290, 430)
        y = random.randrange(0, 144)
        E(x, y, 42, 41, "#20705a" if day else "#193952")
    for i in range(180):
        x = random.randrange(360)
        y = random.randrange(398, 560)
        E(x, y, random.randrange(2, 8), 1, "#af744a" if day else "#594967")
    for x in range(-8, 400, 27):
        E(x, 535, 26, 28, "#164b44")
        E(x, 526, 18, 17, "#368459")
        for j in range(5):
            E(x + 6 * sin(j * 1.257), 523 + 6 * cos(j * 1.257), 5, 5, "#ff784d")
        E(x, 523, 4, 4, gold)
    return im


night = garden(False)
day = garden(True)


def well():
    E(180, 465, 87, 12, "#443044")
    R(105, 395, 255, 462, "#895458", 9, ink)
    for j in range(3):
        for x in range(109, 249, 36):
            R(x, 402 + j * 19, x + 33, 419 + j * 19, "#c98765", 3)
    E(180, 398, 82, 26, "#975452", ink)
    E(180, 391, 82, 25, "#f5b87a", ink)
    E(180, 391, 67, 17, "#261d39")
    E(180, 396, 59, 10, "#277893")


def box(x, y, op):
    if op:
        R(x - 53, y - 61, x + 53, y, "#8a4227", 7, ink)
        R(x - 46, y - 54, x + 46, y - 4, "#472435")
    else:
        R(x - 53, y - 36, x + 53, y, "#cb6b32", 8, ink)
    if op:
        for i in range(6):
            E(x - 39 + i * 15, y - 12 - 10 * (i % 2), 14, 13, "#938493", ink)
    R(x - 53, y - 11, x + 53, y + 31, "#b55329", 3, ink)
    for a in [-43, 36]:
        R(x + a, y - 11, x + a + 8, y + 31, gold, 1, ink)
    R(x - 9, y - 14, x + 9, y + 4, gold, 2, ink)
    E(x, y - 6, 3, 4, ink)


def man(k, x, y, s, face, act=""):
    skin = ["", "#ed9951", "#b96436", "#e38c48", "#dc8144"][k]
    cloth = ["", "#f36b29", "#9746ac", "#147f87", "#db3263"][k]
    hair = "#261829"

    def pt(a, b):
        return (x + a * s * face, y + b * s)

    def e(a, b, u, v, c, o=None):
        E(*pt(a, b), u * s, v * s, c, o)

    def l(p, w, c):
        L([pt(*a) for a in p], w * s, c)

    def p(q, c):
        P([pt(*a) for a in q], c, ink)

    def arm(q, w, c):
        limb([pt(*a) for a in q], w * s, c)

    z = sin(t * 14 + k * 3)
    run = act == "run"
    pull = act == "pull"
    E(x, y + 2, 53 * s, 8 * s, "#493143")
    for h in [-1, 1]:
        a = h * (17 + (23 * z if run else 0))
        b = -8 - (14 * max(0, h * z) if run else 0)
        arm([(h * 16, -60), (a, b)], 14, skin)
        e(a + 5, b, 15, 7, hair)
    y += s * (
        (7 * abs(z) if run else 11 * sin(5 * t) if pull else 2.7 * sin(4 * t + k))
    )
    p(
        [(-27, -87), (26, -87), (39, -30), (0, -23), (-38, -30)],
        cream if k in [1, 4] else "#554273",
    )
    e(0, -95, 34, 42, cloth, ink)
    l([(-32, -74), (0, -70), (32, -74)], 8, gold)
    if k == 1:
        l([(-24, -124), (0, -93), (27, -79)], 12, cream)
    for h in [-1, 1]:
        a, b = h * 34, -79
        if pull:
            a, b = 56 + h * 8, -107 + 35 * sin(5 * t)
        elif run:
            a, b = h * 46 * z, -115 + h * z * 24
        elif h == 1 and (k == sp or act == "show"):
            a, b = 59, -127 + 13 * sin(6 * t)
        elif act == "shock":
            a, b = h * 54, -168
        arm([(h * 24, -114), (h * 44, -91), (a, b)], 12, skin)
        e(a, b, 9, 10, skin, ink)
    y += s * 2 * sin(6 * t)
    if k == 1:
        e(-24, -222, 15, 16, hair)
        e(-23, -214, 13, 5, gold)
    if k == 4:
        e(-7, -172, 57, 65, hair)
    for h in [-1, 1]:
        e(h * 48, -164, 11, 15, skin, ink)
        e(h * 49, -151, 5, 6, gold, ink)
    e(0, -170, 51, 54, skin, ink)
    e(4, -146, 40, 27, skin)
    if k in [2, 3]:
        e(-47, -197, 17, 14, cloth, ink)
        p([(-48, -203), (-77, -156), (-57, -160), (-40, -195)], cloth)
        e(0, -207, 54, 26, cloth, ink)
        l([(-45, -213), (4, -201), (49, -205)], 4, gold)
    elif k == 4:
        e(0, -207, 47, 25, hair)
        e(7, -190, 5, 6, "#c41434")
    else:
        l([(-5, -209), (-4, -195), (7, -192), (14, -206)], 4, cream)
        e(5, -202, 2, 7, "#c32c24")
    for h in [-1, 1]:
        a = h * 21 + 5
        if (t + 0.3 * k) % 3.2 < 0.13 or (pull and z > 0.55):
            l([(a - 12, -168), (a + 11, -167)], 3, hair)
        else:
            e(a, -169, 14, 16, "#fffbed", ink)
            e(a + 4, -168, 7, 10, hair)
            e(a + 6, -172, 2, 3, "white")
        j = 4 * sin(7 * t) if sp == k else 0
        l([(a - 12, -186 + j), (a, -191 + j), (a + 11, -188 + j)], 4, hair)
    e(7, -155, 9, 7, "#c96c37")
    v = 3 + volume * 11 if sp == k and u < 1 else 9 if act == "shock" else 3
    e(6, -135, 12, v, hair)
    if v > 6:
        e(6, -132, 7, v * 0.45, "#fa6872")
    else:
        l([(-3, -136), (6, -134), (14, -136)], 2, cream)
    if k != 4:
        for h in [-1, 1]:
            p(
                [
                    (6, -147),
                    (6 + 9 * h, -152),
                    (6 + 25 * h, -145),
                    (6 + 33 * h, -151),
                    (6 + 28 * h, -140),
                    (6 + 17 * h, -139),
                ],
                hair,
            )
    if pull or act == "shock":
        e(-40, -158 + 12 * (t * 2 % 1), 4, 8, "#81eaff")


def frame(i, script, amp, title, subs=True):
    global d, t, sp, u, volume
    t = i / 24
    index = max((j for j, row in enumerate(script) if row["start"] <= t), default=0)
    row = script[index]
    n = row["shot"]
    sp = row["voice"]
    line = str(sp) + row["line"]
    u = max(0, (t - row["start"]) / row["duration"])
    volume = amp
    im = (day if n >= 14 else night).copy()
    d = ImageDraw.Draw(im)
    if n < 2:
        man(1, 72, 392, 0.58, 1)
        for j in range(2):
            man(
                2 + j,
                224 + j * 81 - 35 * min(1, u) if n == 0 else 189 + j * 81,
                485,
                0.86,
                -1,
                "run" if n == 0 else "",
            )
        for x in range(153, 380, 29):
            E(x, 473, 35, 38, "#215555")
            E(x, 459, 23, 21, "#30735c")
    elif n < 7:
        man(1, 89, 469, 1.19, 1, "show" if n == 2 else "")
        man(4, 273, 473, 1.07, -1)
        if n >= 4:
            box(181, 479, n >= 5)
        if n == 6:
            for j in range(3):
                E(
                    155 + 25 * j,
                    290 + 144 * min(1, max(0, (u * 2 - j * 0.34)) ** 2),
                    14,
                    13,
                    "#978592",
                    ink,
                )
    elif n == 7:
        man(1, 63, 466, 0.83, 1, "show")
        man(4, 302, 466, 0.82, -1, "show")
        well()
        if u < 1.1:
            box(180, 277 + 107 * max(0, (u - 0.6) * 2) ** 2, False)
        else:
            for h in range(21):
                q = min(1, (u - 1.1) * 3)
                E(
                    180 + (h - 10) * 10 * q,
                    390 - 460 * q * (1 - q) * (0.5 + 0.5 * sin(h) ** 2),
                    4,
                    7,
                    "#85ebff",
                )
    elif n <= 13:
        if n == 11:
            L([(185, 430), (105, 470), (217, 499), (330, 510)], 16, "#56cce8")
            for j in range(10):
                E(157 + (j * 22 + 90 * t) % 170, 500 + 5 * sin(j), 5, 2, cream)
            man(1, 70, 473, 0.9, 1, "show")
        else:
            man(2, 65, 468, 0.95, 1, "pull" if n >= 10 else "")
        man(3, 300, 467, 0.91, -1, "pull" if n >= 10 else "")
        well()
        if n >= 10:
            y = 330 + 51 * sin(t * 5)
            L([(257, 358 + 33 * sin(t * 5)), (183, y)], 4, "#e0a251")
            P([(157, y), (206, y), (201, y + 38), (162, y + 38)], "#af6742", ink)
            E(181, y, 25, 6, "#6ad1eb", ink)
            for a in range(10):
                E(
                    159 - 35 * ((t * 2 + a * 0.1) % 1),
                    y + 95 * ((t * 2 + a * 0.1) % 1) ** 2,
                    3,
                    5,
                    "#80ddff",
                )
    elif n in [14, 15]:
        man(2, 86, 474, 1.09, 1, "shock" if n == 15 else "")
        man(3, 277, 469, 1, -1, "shock" if n == 15 else "")
        box(180, 458, n == 15 or u > 0.8)
    elif n <= 17:
        man(1, 117, 478, 1.34, 1, "show")
        man(2, 292, 469, 0.76, -1, "shock")
        for a in range(10):
            x = 15 + 36 * a
            y = 495 + 18 * sin(a)
            r = 6 + 5 * sin(t * 5 + a)
            L([(x - r, y), (x + r, y)], 2, cream)
            L([(x, y - r), (x, y + r)], 2, cream)
    else:
        man(1, 52, 427, 0.72, 1, "show")
        for j in range(2):
            man(
                2 + j,
                166 + 111 * j + (310 * min(u, 1.3) if n == 19 else 0),
                484,
                0.91,
                1 if n == 19 else -1,
                "run" if n == 19 else "shock",
            )
    if index == 0 and title:
        text(title, 68, 27, gold)
    if subs:
        words = line[1:].split()
        R(7, 541, 353, 631, "#18152e", 15)
        if len(line) < 24 or len(words) < 2:
            text(line[1:], 584, 22, gold if sp else cream)
        else:
            h = min(
                range(1, len(words)),
                key=lambda h: abs(len(" ".join(words[:h])) - len(" ".join(words[h:]))),
            )
            text(" ".join(words[:h]), 568, 21, cream)
            text(" ".join(words[h:]), 604, 21, gold)
    return im


def storyboard():
    """Build a contact sheet before the renderer starts handling requests."""
    from io import BytesIO

    sheet = Image.new("RGB", (5 * 270, 4 * 480))
    for n in range(20):
        sample = [dict(line=" ", voice=0, duration=2, start=0, shot=n)]
        picture = frame(10 if n == 19 else 31, sample, 0, "", False)
        sheet.paste(picture.resize((270, 480)), (270 * (n % 5), 480 * (n // 5)))
    buf = BytesIO()
    sheet.save(buf, "JPEG", quality=90)
    return buf.getvalue()
