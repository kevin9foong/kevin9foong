"""Generate the looping profile GIF and reduced-motion poster with Pillow."""

from math import sin, cos, tau, exp
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "assets"
W, H = 768, 288
N = 140
horizon = 154
font = ImageFont.load_default(size=23)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def coast():
    sky = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(sky)
    stops = [
        (0, (8, 8, 40)),
        (55, (37, 24, 94)),
        (99, (145, 48, 134)),
        (142, (255, 121, 104)),
        (179, (249, 145, 97)),
    ]
    for (a, c), (b, e) in zip(stops, stops[1:]):
        for y in range(a, b):
            color = mix(c, e, (y - a) / (b - a))
            d.line((0, y, W, y), color)
            for x in range(390, 730, 2):
                d.line(
                    (x, y, x + 1, y),
                    mix(
                        color,
                        (255, 89, 80),
                        0.62 * exp(-((x - 557) ** 2 + (y - 110) ** 2) / 6500),
                    ),
                )
    rng = Random(27)
    for _ in range(238):
        x, y = rng.randrange(W), rng.randrange(100)
        if 50 < x < 273 and 32 < y < 107:
            continue
        d.point((x, y), rng.choice(["#6956ad", "#ffc8c7", "#989aff"]))
    for y in range(47, 161):
        if y in (
            89,
            98,
            99,
            108,
            109,
            110,
            119,
            120,
            121,
            122,
            131,
            132,
            133,
            134,
            135,
        ):
            continue
        w = int(max(0, 58**2 - (y - 105) ** 2) ** 0.5)
        d.line(
            (557 - w, y, 557 + w, y),
            mix((255, 237, 150), (255, 51, 116), (y - 47) / 114),
        )
    for x, y in [(328, 47), (675, 33), (17, 102), (452, 75), (156, 15), (285, 90)]:
        d.line((x - 2, y, x + 2, y), "#fbaacd")
        d.line((x, y - 3, x, y + 3), "#ffe4c9")
    for _ in range(42):
        x = rng.randrange(W)
        y = rng.randrange(95, 144)
        d.line(
            (x, y, x + rng.randrange(12, 110), y),
            rng.choice(["#ee648e", "#ff9692", "#b74988"]),
        )
    for k, col in enumerate(["#913b81", "#512766", "#23194b"]):
        points = [(0, 160)]
        for x in range(0, W + 8, 8):
            height = (54 - 14 * k) * (1 - 0.88 * exp(-(((x - 550) / 120) ** 2)))
            points.append(
                (
                    x,
                    int(
                        151
                        - height
                        * (
                            0.83
                            + 0.32 * sin(x * 0.029 + k * 2)
                            + 0.15 * cos(x * 0.09)
                            + rng.random() * 0.21
                        )
                    ),
                )
            )
        d.polygon(points + [(W, 160)], col)
    for x in range(0, W, 7):
        top = 152 - rng.randint(2, 17 if x < 510 or x > 620 else 6)
        d.rectangle((x, top, x + 6, 155), "#191341")
        for j in range(top + 2, 154, 4):
            if rng.random() < 0.56:
                d.line(
                    (x + 1, j, x + 3, j), rng.choice(["#ff998d", "#846add", "#f787cc"])
                )
    for y in range(155, H):
        d.line((0, y, W, y), mix((76, 49, 135), (8, 14, 53), min(1, (y - 155) / 85)))
    for _ in range(830):
        y = rng.randrange(155, 242)
        x = rng.randrange(W)
        color = (
            rng.choice(["#ed689f", "#ffad97"])
            if abs(x - 557) < rng.randrange(70)
            else rng.choice(["#584993", "#273572", "#7651a2"])
        )
        d.line((x, y, x + rng.randint(2, 26), y), color)
    return sky


def palm(d, x, y, h, side):
    def pos(a, b):
        return round(x + side * a * h), round(y - b * h)

    dark = "#100e2c"
    d.polygon(
        [
            pos(-0.04, 0),
            pos(0.04, 0),
            pos(0.08, 0.57),
            pos(0.18, 1),
            pos(0.145, 1),
            pos(0.02, 0.57),
        ],
        dark,
    )
    for i in range(9):
        dx = 0.55 * cos(i * tau / 9)
        dy = 0.26 * sin(i * tau / 9)
        for j in range(13):
            u = j / 13

            def leaf(t):
                return pos(
                    0.16 + dx * t, 1 + dy * t + 0.16 * sin(t * 3.14) - 0.17 * t * t
                )

            a, b = leaf(u)
            d.line(((a, b), leaf(u + 0.09)), dark, max(1, int(h * 0.026)))
            d.polygon(
                [
                    (a, b),
                    leaf(u + 0.12),
                    (
                        a + int(dx * h * 0.11 * side),
                        b + int(h * (0.04 + 0.12 * sin(u * 3.14))),
                    ),
                ],
                dark,
            )


def coupe(d, x, y, turn):
    # The rear axle tracks the road. The roof shifts with the steering angle.
    def poly(color, *pts):
        d.polygon(
            [(x + a + round(turn * max(0, -b - 20)), y + b) for a, b in pts], color
        )

    def box(l, t, r, b, c):
        d.rectangle((x + l, y + t, x + r, y + b), c)

    dark = "#08091c"
    d.ellipse((x - 95, y - 6, x + 95, y + 9), "#18112e")
    for side in [-1, 1]:
        k = side * 56
        box(k - 10, -24, k + 10, 1, dark)
        for j in range(4):
            box(k - 7, -23 + j * 6, k + 7, -22 + j * 6, "#25213a")
        box(side * 68 - 6, -37, side * 68 + 6, -33, "#171430")
    poly("#ea6697", (-70, -34), (-49, -53), (-39, -57), (39, -57), (49, -53), (70, -34))
    poly("#171432", (-61, -32), (-43, -53), (43, -53), (61, -32))
    poly("#503580", (-51, -35), (-40, -51), (40, -51), (52, -35))
    for i in range(4):
        poly(
            "#201940",
            (-41 - i * 3, -49 + i * 4),
            (41 + i * 3, -49 + i * 4),
            (43 + i * 3, -46 + i * 4),
            (-43 - i * 3, -46 + i * 4),
        )
    poly("#ff88aa", (-71, -36), (71, -36), (67, -8), (-67, -8))
    poly("#35214d", (-71, -34), (71, -34), (66, -6), (-66, -6))
    box(-70, -32, 70, -17, dark)
    box(-70, -16, 70, -14, "#bd4175")
    box(-65, -11, 65, -6, dark)
    box(-70, -40, 70, -38, "#16112e")
    box(-70, -41, 70, -41, "#ff98ad")
    for k in (-58, 58):
        box(k - 2, -39, k + 2, -34, dark)
    for k in (-64, 21):
        box(k - 2, -31, k + 45, -19, "#9a1d50")
        for j in range(3):
            a = k + j * 15
            box(a, -30, a + 12, -21, "#ff2558")
            box(a, -29, a + 12, -26, "#ffac89")
            box(a, -24, a + 12, -23, "#ff776f")
    box(-12, -25, 12, -15, "#c2acd2")
    box(-9, -22, 9, -19, "#453259")
    box(-4, -30, 4, -29, "#f6cce7")


def frame(sky, f, *, compact=False):
    im = sky.copy()
    d = ImageDraw.Draw(im)
    p = f / N
    t = p * tau

    # One lap covers 168 metres. Project road samples by inverse camera depth.
    camera = 36 if not compact else 154

    def road(z):
        depth = 870 / z
        shift = 14 * (sin(t + z * tau / 168) - sin(t))
        return (
            round(384 + shift * 350 / z - camera * cos(t)),
            round(horizon + depth),
            round(depth * 2.42),
        )

    for h in range(1, H - horizon):
        z = 870 / h
        x, y, w = road(z)
        m = z + 168 * p
        bank = round(2300 / z)
        d.line((x - w - bank, y, x + w + bank, y), "#191237")
        d.line((x - w - 13, y, x + w + 13, y), "#322048")
        d.line((x - w, y, x + w, y), "#392042" if int(m / 4) % 2 else "#382042")
        for side in (-1, 1):
            edge = x + side * w
            d.line(
                (edge, y, edge + side * max(1, w // 19), y),
                "#ee618d" if int(m / 3) % 2 else "#984680",
            )
            d.line(
                (edge - side * w // 12, y, edge - side * w // 12 + max(1, w // 47), y),
                "#ffc4b4",
            )
            if m % 12 < 5:
                a = x + side * w // 3
                d.line((a, y, a + max(1, w // 38), y), "#e9b0bd")
    for i in reversed(range(30)):
        z = 6 * i + 6 - (168 * p) % 6
        if z < 4:
            continue
        x, y, w = road(z)
        for s in (-1, 1):
            a = x + s * (w + 9)
            h = round(290 / z)
            d.rectangle((a - h // 10, y - h, a + h // 10, y), "#181333")
            d.line((a, y - h, a, y - h // 2), "#fb759c", max(1, h // 9))
    for s in (-1, 1):
        pts = []
        for h in range(4, 178):
            x, y, w = road(870 / h)
            pts.append((x + s * (w + 9), y - round(h / 3)))
        for j in range(8, 0, -1):
            d.line(
                [(a, b + j * i // 180) for i, (a, b) in enumerate(pts)],
                "#262049" if j > 4 else "#975088",
                2,
            )
        d.line(pts, "#ffacc0", 2)
    for i in reversed(range(7)):
        for side in (-1, 1):
            z = i * 24 + 24 - (168 * p + side * 6) % 24
            if z < 3:
                continue
            x, y, w = road(z)
            palm(d, x + side * (w + round(2080 / z)), y, round(1950 / z), side)
    x, y, _ = road(9.5)
    x += round(17 * sin(t - 0.5))
    for k in (-44, 44):
        for i in range(24):
            a = x + k + int(i * k / 90)
            d.line(
                (a - 11 - i // 5, y + i, a + 11 + i // 5, y + i),
                mix((161, 32, 79), (56, 32, 66), i / 24),
            )
    coupe(d, x, y + round(0.8 * sin(8 * t)), 0.26 * sin(t + 0.4))
    if compact:
        return im
    cmd = "> whoami"[: max(2, min(8, 2 + int((p - 0.08) * 32)))]
    if 0.02 < p < 0.91:
        d.text(
            (54, 35),
            cmd,
            font=font,
            stroke_width=2,
            stroke_fill="#171037",
            fill="#ffbaae",
        )
        if p > 0.31:
            d.text(
                (54, 64),
                "kevinfoong",
                font=font,
                stroke_width=2,
                stroke_fill="#171037",
                fill="#fff2d9",
            )
        if f % 14 < 9:
            a = 54 + round(font.getlength("kevinfoong" if p > 0.31 else cmd))
            b = 87 if p > 0.31 else 58
            d.rectangle((a + 3, b - 3, a + 14, b), "#7ce7f9")
    return im


if __name__ == "__main__":
    sky = coast()
    palette = frame(sky, 63).quantize(256)
    frames = [
        frame(sky, i).quantize(palette=palette, dither=Image.Dither.NONE)
        for i in range(N)
    ]
    frames[60].save(OUT / "afterglow.png")
    frames[0].save(
        OUT / "drive.gif",
        save_all=True,
        append_images=frames[1:],
        duration=50,
        loop=0,
        optimize=False,
        disposal=1,
    )
