"""Render the ten-second greeting on macOS with Pillow and the system emoji font."""

from drive import coast
from PIL import Image, ImageDraw, ImageFont
from math import sin, pi
from pathlib import Path
from random import Random

sky = coast().crop((-83, 0, 685, 190))
bg = Image.new("RGB", sky.size, "#100d2d")
mask = Image.new("L", sky.size)
for x in range(768):
    u = min(1, max(0, (x - 397) / 195))
    mask.paste(int(255 * u * u * (3 - 2 * u)), (x, 0, x + 1, 190))
bg.paste(sky, mask=mask)
bg = bg.resize((1536, 380), Image.Resampling.NEAREST)
d = ImageDraw.Draw(bg)


def label(x, y, text, size, c, bold=False, canvas=d):
    f = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Trebuchet MS"
        + (" Bold" if bold else "")
        + ".ttf",
        size,
    )
    canvas.text((x, y), text, font=f, anchor="lm", fill=c)
    return round(x + f.getlength(text))


def emoji(s, size):
    im = Image.new("RGBA", (160, 160))
    ImageDraw.Draw(im).text(
        (0, 0),
        s,
        font=ImageFont.truetype("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
        embedded_color=True,
    )
    return im.resize((size, size), Image.Resampling.LANCZOS)


x = label(64, 142, "Hi there!", 74, "#fff6e8", True)
hand = emoji("👋", 76)
label(x + 112, 142, "I'm Kevin Foong", 74, "#fff6e8", True)
end = label(66, 240, "Welcome to my profile. Open Source", 46, "#ffb6cc")
heart = emoji("🫀", 51)
bg.paste(heart, (end + 10, 214), heart)
rng = Random(52)
out = Path(__file__).resolve().parents[1] / "assets"
ripples = []
for i in range(94):
    y = rng.randrange(314, 379, 2)
    center = i < 58
    px = (
        1250 + rng.randint(-38, 38) * (1 + (y - 314) / 45)
        if center
        else rng.randrange(995, 1536)
    )
    ripples.append(
        (px, y, rng.randrange(6, 34), rng.random() * 2 * pi, rng.randint(3, 7), center)
    )


def waving_hand(i):
    u = max(0, min(1, (i - 5) / 32))
    angle = 15 * sin(4 * pi * u) * sin(pi * u) ** 0.65
    return hand.rotate(angle, Image.Resampling.BICUBIC, expand=True, center=(47, 65))


def render(i, *, compact=False):
    a = (mobile_sky if compact else bg).copy()
    if not compact:
        wave = waving_hand(i)
        a.paste(wave, (x + 54 - wave.width // 2, 140 - wave.height // 2), wave)
    brush = ImageDraw.Draw(a, "RGBA")
    offset = -166 if compact else 0
    for px, y, length, phase, cycles, center in ripples:
        theta = i * pi * 2 / 200 * cycles + phase
        alpha = ((1 + sin(theta)) / 2) ** 3
        left = round(offset + px + 11 * sin(i * pi * 4 / 200 + phase))
        color = (
            (255, 179, 155, round(160 * alpha))
            if center
            else (160, 139, 255, round(95 * alpha))
        )
        brush.line((left, y, left + round(length * (0.3 + 0.7 * alpha)), y), color, 2)
    # Each point of the tail follows the same path as the head.
    for step in range(85):
        t = (i - 91) / 22 - step / 270
        if not 0 < t < 1:
            continue
        sx = offset + 1090 + 339 * t
        sy = 13 + 45 * t + 24 * t * t
        strength = sin(pi * t) ** 0.65 * (1 - step / 85) ** 2
        brush.line((sx, sy, sx + 2, sy), (255, 211, 218, round(220 * strength)), 2)
        if step == 0:
            for r in (10, 6, 3):
                brush.ellipse(
                    (sx - r, sy - r, sx + r, sy + r),
                    (255, 239, 219, round(225 * strength * (3 / r) ** 2)),
                )
    return a


# Reflow the introduction above the coastline on phones.
mobile = Image.new("RGB", (768, 400), "#100d2d")
md = ImageDraw.Draw(mobile)
mx = label(36, 58, "Hi there!", 52, "#fff6e8", True, md)
label(mx + 76, 58, "I'm Kevin Foong", 52, "#fff6e8", True, md)
end_mobile = label(
    36, 128, "Welcome to my profile. Open Source", 35, "#ffb6cc", canvas=md
)
mobile.paste(heart, (end_mobile + 5, 102), heart)
fade = Image.new("L", (768, 240), 255)
for y in range(68):
    fade.paste(round(y * 255 / 68), (0, y, 768, y + 1))

mobile_sky = (
    coast().crop((0, 0, 768, 190)).resize((1536, 380), Image.Resampling.NEAREST)
)


def render_mobile(i):
    scene = render(i, compact=True)
    result = mobile.copy()
    wave = waving_hand(i)
    wave.thumbnail((58, 58), Image.Resampling.LANCZOS)
    result.paste(wave, (mx + 38 - wave.width // 2, 58 - wave.height // 2), wave)
    # Keep the sunset on the right and clear of both text lines.
    view = scene.crop((136, 0, 1352, 380)).resize((768, 240), Image.Resampling.LANCZOS)
    result.paste(view, (0, 160), fade)
    return result


def save(name, render_frame):
    poster = render_frame(0)
    poster.save(out / f"{name}.png")
    palette = render_frame(103).quantize(256)
    frames = [
        render_frame(i).quantize(palette=palette, dither=Image.Dither.NONE)
        for i in range(200)
    ]
    frames[0].save(
        out / f"{name}.gif",
        save_all=True,
        append_images=frames[1:],
        duration=50,
        loop=0,
        disposal=1,
        optimize=True,
    )


if __name__ == "__main__":
    save("greeting", render)
    save("greeting-mobile", render_mobile)
