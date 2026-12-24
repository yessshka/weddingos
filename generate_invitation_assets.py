"""Generate the invitation's Open Graph card and Apple touch icon.

Development-only helper. Requires Pillow and numpy (not in runtime requirements):
    pip install pillow numpy
    python generate_invitation_assets.py

Font paths default to Windows system fonts with Cyrillic glyphs. Override them
with OG_FONT_SERIF_BOLD, OG_FONT_SERIF_ITALIC, OG_FONT_SANS, OG_FONT_SANS_SEMI
and OG_FONT_SANS_BOLD when running on another OS.

The card reads the current couple names, time and venue from
app/invitation_content.py. Re-run after changing those settings.
"""

from __future__ import annotations

import importlib.util
import math
import os
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
OUT_DIR = APP_DIR / "static" / "invitation-polish"
WEDDING_DATE = date.fromisoformat(os.getenv("WEDDING_DATE", "2027-09-03"))
MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)

# Raster preview uses system fonts with Cyrillic; the page itself uses local Playfair/Manrope.
FONT_SERIF_BOLD = os.getenv("OG_FONT_SERIF_BOLD", r"C:\Windows\Fonts\georgiab.ttf")
FONT_SERIF_ITALIC = os.getenv("OG_FONT_SERIF_ITALIC", r"C:\Windows\Fonts\georgiai.ttf")
FONT_SANS = os.getenv("OG_FONT_SANS", r"C:\Windows\Fonts\segoeui.ttf")
FONT_SANS_SEMI = os.getenv("OG_FONT_SANS_SEMI", r"C:\Windows\Fonts\seguisb.ttf")
FONT_SANS_BOLD = os.getenv("OG_FONT_SANS_BOLD", r"C:\Windows\Fonts\segoeuib.ttf")


def load_content():
    spec = importlib.util.spec_from_file_location(
        "invitation_content_generator", APP_DIR / "invitation_content.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.INVITATION


def font(path: str, size: int):
    return ImageFont.truetype(path, size)


def rgba(hex_color: str, alpha: int = 255):
    value = hex_color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def star(draw, cx, cy, outer, inner, fill, points=4):
    vertices = []
    for i in range(points * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.radians(-90 + i * 180 / points)
        vertices.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    draw.polygon(vertices, fill=fill)


def draw_tracked(draw, xy, text, text_font, fill, tracking):
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=text_font, fill=fill)
        x += draw.textlength(char, font=text_font) + tracking


def make_og(content):
    scale = 2
    width, height = 1200, 630
    cw, ch = width * scale, height * scale

    top = np.array([255, 252, 246], dtype=np.float32)
    bottom = np.array([255, 238, 222], dtype=np.float32)
    blend = np.linspace(0.0, 1.0, ch, dtype=np.float32)[:, None, None]
    pixels = np.uint8(top[None, None, :] * (1 - blend) + bottom[None, None, :] * blend)
    pixels = np.repeat(pixels, cw, axis=1)
    img = Image.fromarray(pixels, "RGB").convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    def p(value):
        return int(round(value * scale))

    def xy(x, y):
        return (p(x), p(y))

    # Мягкие цветные пятна на фоне.
    draw.ellipse((p(770), p(-215), p(1440), p(455)), fill=rgba("#FFE3D1", 170))
    draw.ellipse((p(1020), p(300), p(1490), p(770)), fill=rgba("#FFD8E2", 125))
    draw.ellipse((p(-190), p(430), p(220), p(840)), fill=rgba("#F7E8B9", 125))

    # Подложка-солнце и апельсиновый срез справа.
    cx, cy = p(984), p(298)
    draw.ellipse((cx - p(231), cy - p(231), cx + p(231), cy + p(231)), outline=rgba("#9C9851", 102), width=p(5))
    draw.ellipse((cx - p(216), cy - p(216), cx + p(216), cy + p(216)), outline=rgba("#DD1F55", 62), width=p(2))

    for radius, color in (
        (196, "#E4911E"),
        (180, "#FFF8E8"),
        (164, "#EB7D3D"),
        (152, "#F08B46"),
    ):
        draw.ellipse((cx - p(radius), cy - p(radius), cx + p(radius), cy + p(radius)), fill=rgba(color))

    draw.ellipse((cx - p(164), cy - p(164), cx + p(164), cy + p(164)), fill=rgba("#EB7D3D"))
    for angle in range(-82, 278, 45):
        rad = math.radians(angle)
        x1 = cx + p(17) * math.cos(rad)
        y1 = cy + p(17) * math.sin(rad)
        x2 = cx + p(149) * math.cos(rad)
        y2 = cy + p(149) * math.sin(rad)
        draw.line((x1, y1, x2, y2), fill=rgba("#FFF8E8"), width=p(5))
    draw.ellipse((cx - p(17), cy - p(17), cx + p(17), cy + p(17)), fill=rgba("#FFF8E8"))
    draw.ellipse((cx - p(7), cy - p(7), cx + p(7), cy + p(7)), fill=rgba("#E4911E"))

    # Оливковые листья у среза.
    leaf = Image.new("RGBA", (p(245), p(125)), (0, 0, 0, 0))
    leaf_draw = ImageDraw.Draw(leaf, "RGBA")
    leaf_draw.arc((p(10), p(52), p(225), p(147)), 185, 345, fill=rgba("#77733F"), width=p(4))
    for lx, ly, rx, ry, angle in (
        (48, 68, 31, 13, -35), (86, 86, 31, 13, 23),
        (119, 72, 30, 12, -27), (158, 85, 29, 12, 24),
        (187, 63, 25, 11, -23), (211, 56, 21, 9, -16),
    ):
        part = Image.new("RGBA", (p(90), p(50)), (0, 0, 0, 0))
        ImageDraw.Draw(part, "RGBA").ellipse((p(10), p(10), p(10 + rx), p(10 + ry)), fill=rgba("#9C9851", 230))
        part = part.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        leaf.alpha_composite(part, (p(lx) - p(20), p(ly) - p(20)))
    img.alpha_composite(leaf, (p(752), p(414)))

    # Маленькие искры.
    star(draw, p(816), p(139), p(15), p(3.2), rgba("#E4911E", 235))
    star(draw, p(1126), p(497), p(11), p(2.4), rgba("#DD1F55", 215))
    draw.ellipse((p(1092), p(151), p(1113), p(172)), fill=rgba("#DD1F55", 220))
    draw.ellipse((p(765), p(454), p(778), p(467)), fill=rgba("#E4911E", 220))

    # Этикетка.
    label_font = font(FONT_SANS_BOLD, p(21))
    label_text = "ПРИГЛАШЕНИЕ НА СВАДЬБУ"
    label_tracking = p(3.45)
    label_width = sum(draw.textlength(c, font=label_font) + label_tracking for c in label_text) - label_tracking
    padding_x = p(22)
    pill_box = (p(78), p(56), p(78) + int(label_width) + padding_x * 2, p(107))
    draw.rounded_rectangle(pill_box, radius=p(25.5), fill=rgba("#FFFDF8", 205), outline=rgba("#DD1F55", 85), width=p(1.2))
    draw_tracked(draw, (p(78) + padding_x, p(68)), label_text, label_font, rgba("#DD1F55"), label_tracking)

    # Имена. Размер подстраивается, чтобы длинные имена не задели декор.
    first = str(content["partner_one"])
    second = str(content["partner_two"])
    name_size = p(132)
    max_name_width = p(650)

    def name_fonts(size):
        return (
            font(FONT_SERIF_BOLD, size),
            font(FONT_SERIF_ITALIC, int(size * 0.9)),
        )

    bold, italic = name_fonts(name_size)
    while (
        max(
            draw.textlength(first, font=bold),
            p(20) + draw.textlength("&", font=italic) + draw.textlength(second, font=bold),
        ) > max_name_width
        and name_size > p(78)
    ):
        name_size -= p(2)
        bold, italic = name_fonts(name_size)

    draw.text(xy(76, 143), first, font=bold, fill=rgba("#34202A"))
    second_y = 143 + name_size / scale * 1.08
    amp = "&"
    amp_font = italic
    draw.text(xy(80, second_y + name_size / scale * 0.07), amp, font=amp_font, fill=rgba("#DD1F55"))
    amp_width = draw.textlength(amp, font=amp_font)
    second_x = 80 + (amp_width + p(20)) / scale
    draw.text(xy(second_x, second_y), second, font=bold, fill=rgba("#34202A"))

    # Дата и время в розовой плашке.
    date_text = f"{WEDDING_DATE.day} {MONTHS[WEDDING_DATE.month - 1]} {WEDDING_DATE.year}"
    time_text = str(content["wedding_time"])
    date_font = font(FONT_SANS_BOLD, p(29))
    time_font = font(FONT_SANS_SEMI, p(29))
    date_width = draw.textlength(date_text, font=date_font)
    time_width = draw.textlength(time_text, font=time_font)
    gap = p(17)
    px = p(25)
    py = p(14)
    pill_h = p(62)
    pill_w = int(date_width + gap + p(7) + gap + time_width + px * 2)
    pill_y = p(462)
    draw.rounded_rectangle((p(78), pill_y, p(78) + pill_w, pill_y + pill_h), radius=pill_h // 2, fill=rgba("#DD1F55"))
    text_y = pill_y + p(12)
    draw.text((p(78) + px, text_y), date_text, font=date_font, fill=rgba("#FFF6E8"))
    dot_x = p(78) + px + date_width + gap
    draw.ellipse((dot_x, text_y + p(17), dot_x + p(7), text_y + p(24)), fill=rgba("#E4911E"))
    draw.text((dot_x + p(7) + gap, text_y), time_text, font=time_font, fill=rgba("#FFE1AB"))

    # Площадка.
    venue_bits = [str(content.get("venue_name", "")).strip(), str(content.get("venue_address", "")).strip()]
    venue_line = " · ".join(bit for bit in venue_bits if bit)
    venue_font = font(FONT_SANS_SEMI, p(23))
    while draw.textlength(venue_line, font=venue_font) > p(696) and venue_font.size > p(17):
        venue_font = font(FONT_SANS_SEMI, venue_font.size - p(1))
    if venue_line:
        draw.text(xy(83, 548), venue_line, font=venue_font, fill=rgba("#6B4F5B"))

    # Нижняя плиточная полоска в палитре приглашения.
    strip_y = p(616)
    draw.rectangle((0, strip_y, cw, ch), fill=rgba("#FFFCF6"))
    colors = ["#DD1F55", "#FFFCF6", "#E4911E", "#FFFCF6", "#9C9851", "#FFFCF6", "#EB7D3D", "#FFFCF6"]
    x = 0
    i = 0
    while x < cw:
        color = colors[i % len(colors)]
        segment = p(30 if i % 2 == 0 else 6)
        draw.rectangle((x, strip_y, min(x + segment, cw), ch), fill=rgba(color))
        x += segment
        i += 1

    result = img.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
    target = OUT_DIR / "og-invitation.jpg"
    result.save(target, "JPEG", quality=92, optimize=True, progressive=True, subsampling=0)
    # This PNG copy is only for convenient visual review.
    result.save(ROOT / "og-invitation-preview.png", "PNG", optimize=True)
    print("saved", target, target.stat().st_size, "bytes")


def make_touch_icon():
    scale = 4
    size = 180
    big = size * scale
    img = Image.new("RGBA", (big, big), rgba("#DD1F55"))
    draw = ImageDraw.Draw(img, "RGBA")

    def c(value):
        return int(round(value * scale))

    center = c(90)
    for radius, color in (
        (64, "#FFF6E8"), (52, "#EB7D3D"), (48, "#EB7D3D"),
    ):
        draw.ellipse((center - c(radius), center - c(radius), center + c(radius), center + c(radius)), fill=rgba(color))
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        draw.line(
            (center + c(9) * math.cos(rad), center + c(9) * math.sin(rad),
             center + c(44) * math.cos(rad), center + c(44) * math.sin(rad)),
            fill=rgba("#FFF6E8"), width=c(3.2),
        )
    draw.ellipse((center - c(11), center - c(11), center + c(11), center + c(11)), fill=rgba("#FFF6E8"))
    draw.ellipse((center - c(4.5), center - c(4.5), center + c(4.5), center + c(4.5)), fill=rgba("#DD1F55"))
    result = img.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    target = OUT_DIR / "apple-touch-icon.png"
    result.save(target, "PNG", optimize=True)
    print("saved", target, target.stat().st_size, "bytes")


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    content = load_content()
    make_og(content)
    make_touch_icon()
