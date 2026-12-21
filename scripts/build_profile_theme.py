#!/usr/bin/env python3
"""Build dual-theme logos, ASCII waves, compact cards, and lighter heroes."""

from __future__ import annotations

import math
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import ascii_portrait as portrait

ASSETS = ROOT / "assets"
LOGOS = ASSETS / "logos"
WAVES = ASSETS / "waves"
PROJECTS = ASSETS / "projects"
UI = ASSETS / "ui"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
RAMP = portrait.RAMP

DARK_BG = portrait.BG
LIGHT_BG = (246, 248, 250)
WIDTH = 720
WAVE_ROWS = 6
WAVE_FRAMES = 8
WAVE_MS = 120
WAVE_QUALITY = 32
DIVIDER_QUALITY = 30
HERO_SIZE = 640
HERO_FRAMES = 12
HERO_Q_DARK = 52
HERO_Q_LIGHT = 48
SMALL_ROWS = 4
DIVIDER_COLS = 8
DIVIDER_ROWS = 126
CARD_W = 640
CARD_H = 112
LEFT_W = 360
RIGHT_W = 340
# Each section separator samples a different strip of the PP top water.
SECTION_WAVES = (
    ("wave-sm-left", 400, (0, 0, 700, 62), 0.00, False),
    ("wave-sm-2", 400, (300, 0, 1024, 64), 0.23, False),
    ("wave-sm-1", 720, (0, 0, 1024, 58), 0.47, False),
    ("wave-sm-3", 400, (0, 2, 1024, 66), 0.71, True),
    ("wave-sm-3-wide", 720, (0, 2, 1024, 66), 0.71, True),
)
TYPE_PHRASES = ("Software Engineer", "Theodo Fintech", "I build with agents")
TERM_CMD = "npx skills add nbonelli/do-the-git-thing"


def git_blob(path: str) -> bytes:
    return subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=ROOT)


def save_webp(
    frames: list[Image.Image],
    dest: Path,
    duration_ms: int,
    quality: int,
    lossless: bool = False,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.stem}-frames"
    if tmp.exists():
        for old in tmp.glob("*"):
            old.unlink()
    tmp.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, frame in enumerate(frames):
        path = tmp / f"{i:03d}.png"
        frame.convert("RGB").save(path)
        paths.append(str(path))
    encode = ["-lossless"] if lossless else ["-lossy", "-q", str(quality), "-mixed"]
    subprocess.run(
        [
            "img2webp", "-loop", "0", "-d", str(duration_ms),
            *encode, "-m", "6",
            *paths, "-o", str(dest),
        ],
        check=True,
        capture_output=True,
    )
    for old in tmp.glob("*"):
        old.unlink()
    tmp.rmdir()


def near_white(r: int, g: int, b: int) -> bool:
    return r > 235 and g > 235 and b > 235


def near_black(r: int, g: int, b: int) -> bool:
    return r < 45 and g < 45 and b < 45


def build_logos() -> None:
    invert = {"legalplace", "bpi", "bnp"}
    for name in ["theodo", "legalplace", "bnp", "cetelem", "minlay", "bpi"]:
        src = Image.open(LOGOS / f"{name}.png").convert("RGBA")
        light = src.copy()
        dark = src.copy()
        for im, theme in ((light, "light"), (dark, "dark")):
            pix = im.load()
            for y in range(im.height):
                for x in range(im.width):
                    r, g, b, a = pix[x, y]
                    if near_white(r, g, b):
                        pix[x, y] = (0, 0, 0, 0)
                    elif theme == "dark" and name in invert and near_black(r, g, b):
                        pix[x, y] = (230, 237, 243, 255)
        (LOGOS / "light").mkdir(parents=True, exist_ok=True)
        (LOGOS / "dark").mkdir(parents=True, exist_ok=True)
        light.save(LOGOS / "light" / f"{name}.png")
        dark.save(LOGOS / "dark" / f"{name}.png")
        print("logo", name)


def build_badge() -> None:
    im = Image.open(ASSETS / "badges" / "claude-foundations.png").convert("RGBA")
    pix = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = pix[x, y]
            if r < 18 and g < 18 and b < 18:
                pix[x, y] = (0, 0, 0, 0)
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    im.save(ASSETS / "badges" / "claude-foundations.png")
    badge = im.resize((108, 108), Image.Resampling.LANCZOS)
    badge.save(ASSETS / "badges" / "claude-foundations.webp", "WEBP", quality=82, method=6)
    print("badge", im.size, "webp", (ASSETS / "badges" / "claude-foundations.webp").stat().st_size)


def wave_source(composed: Image.Image, kind: int) -> Image.Image:
    """Five water crops from the PP, each a different region of the same swirl."""
    if kind == 0:
        return composed.crop((0, 0, 1024, 168))
    if kind == 1:
        return composed.crop((0, 40, 150, 980)).rotate(90, expand=True)
    if kind == 2:
        return composed.crop((948, 20, 1024, 760)).rotate(270, expand=True)
    if kind == 3:
        return composed.crop((0, 850, 1024, 1024))
    return composed.crop((0, 0, 1024, 128)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def render_ascii_band(
    image: Image.Image,
    theme: str,
    width: int = WIDTH,
    rows: int = WAVE_ROWS,
    cols: int | None = None,
) -> Image.Image:
    font = ImageFont.truetype(portrait.FONT_PATH, portrait.FONT_SIZE, index=0)
    cell_w, cell_h = portrait.cell_metrics(font)
    cols = cols or max(1, width // cell_w)
    small = image.resize((cols, rows), Image.Resampling.LANCZOS)
    small = ImageEnhance.Contrast(small).enhance(1.08)
    grid = np.array(small)
    bg = DARK_BG if theme == "dark" else LIGHT_BG
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), bg)
    draw = ImageDraw.Draw(canvas)
    ramp_last = len(RAMP) - 1
    for y in range(rows):
        for x in range(cols):
            pixel = grid[y, x]
            lum = portrait.luminance(pixel)
            char = RAMP[min(ramp_last, int((lum / 255) ** 0.82 * ramp_last))]
            if theme == "dark":
                color = tuple(int(c) for c in pixel)
                if lum < 42:
                    color = tuple(min(255, int(c * 1.62) + 30) for c in color)
                elif lum < 88:
                    color = tuple(min(255, int(c * 1.16) + 10) for c in color)
            else:
                color = light_glyph_color(pixel)
            draw.text((x * cell_w, y * cell_h), char, font=font, fill=color)
            if theme == "light":
                draw.text((x * cell_w + 1, y * cell_h), char, font=font, fill=color)
                draw.text((x * cell_w, y * cell_h + 1), char, font=font, fill=color)
    if canvas.width == width:
        return canvas
    padded = Image.new("RGB", (width, canvas.height), bg)
    padded.paste(canvas, (0, 0))
    return padded


def render_wave(
    kind: int,
    theme: str,
    rgb: np.ndarray,
    mask: np.ndarray,
    frames: int = WAVE_FRAMES,
    width: int = WIDTH,
    rows: int = WAVE_ROWS,
) -> list[Image.Image]:
    out: list[Image.Image] = []
    for i in range(frames):
        phase = 2 * math.pi * ((i / frames) + kind * 0.19)
        warped = portrait.warp_water(rgb, mask, phase)
        band = wave_source(Image.fromarray(warped), kind)
        out.append(render_ascii_band(band, theme, width=width, rows=rows))
    return out


def divider_source(composed: Image.Image) -> Image.Image:
    """Tall water column from the PP, kept vertical for the column divider."""
    return composed.crop((0, 40, 150, 980))


def render_divider(
    theme: str,
    rgb: np.ndarray,
    mask: np.ndarray,
    frames: int = WAVE_FRAMES,
) -> list[Image.Image]:
    font = ImageFont.truetype(portrait.FONT_PATH, portrait.FONT_SIZE, index=0)
    cell_w, _ = portrait.cell_metrics(font)
    width = DIVIDER_COLS * cell_w
    out: list[Image.Image] = []
    for i in range(frames):
        phase = 2 * math.pi * ((i / frames) + 0.37)
        warped = portrait.warp_water(rgb, mask, phase)
        band = divider_source(Image.fromarray(warped))
        out.append(
            render_ascii_band(
                band,
                theme,
                width=width,
                rows=DIVIDER_ROWS,
                cols=DIVIDER_COLS,
            )
        )
    return out


def build_waves() -> None:
    WAVES.mkdir(parents=True, exist_ok=True)
    for old in WAVES.glob("wave-6-*.webp"):
        old.unlink()
    source = portrait.load_source()
    rgb = np.array(source)
    mask = portrait.water_mask(rgb)
    for kind in range(5):
        for theme in ("dark", "light"):
            dest = WAVES / f"wave-{kind + 1}-{theme}.webp"
            save_webp(render_wave(kind, theme, rgb, mask), dest, duration_ms=WAVE_MS, quality=WAVE_QUALITY, lossless=theme == "light")
            print(dest.name, dest.stat().st_size)
    build_small_waves(rgb, mask)
    build_divider(rgb, mask)


def punch_hair(crop: Image.Image, bg: tuple[int, int, int]) -> Image.Image:
    """Keep the top-of-PP water. Drop hair and skin so the band stays a wave."""
    arr = np.array(crop.convert("RGB"))
    red = arr[:, :, 0].astype(np.int16)
    green = arr[:, :, 1].astype(np.int16)
    blue = arr[:, :, 2].astype(np.int16)
    hair = (red > 35) & (red > blue + 6) & (green + 8 >= blue) & (red + 12 >= green)
    skin = (red > 100) & (red > green + 6) & (red > blue + 10)
    out = arr.copy()
    out[hair | skin] = bg
    return Image.fromarray(out)


def lift_dark_water(image: Image.Image) -> Image.Image:
    arr = np.clip(np.array(image).astype(np.float32) * 1.42 + 16, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def render_section_wave(
    theme: str,
    rgb: np.ndarray,
    mask: np.ndarray,
    width: int,
    box: tuple[int, int, int, int],
    phase0: float,
    flip: bool,
    frames: int = WAVE_FRAMES,
) -> list[Image.Image]:
    bg = DARK_BG if theme == "dark" else LIGHT_BG
    out: list[Image.Image] = []
    for i in range(frames):
        phase = 2 * math.pi * ((i / frames) + phase0)
        warped = Image.fromarray(portrait.warp_water(rgb, mask, phase))
        crop = warped.crop(box)
        if flip:
            crop = crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        band = punch_hair(crop, bg)
        band = ImageEnhance.Contrast(band).enhance(1.18)
        if theme == "dark":
            band = lift_dark_water(band)
        out.append(render_ascii_band(band, theme, width=width, rows=SMALL_ROWS))
    return out


def build_small_waves(rgb: np.ndarray | None = None, mask: np.ndarray | None = None) -> None:
    WAVES.mkdir(parents=True, exist_ok=True)
    if rgb is None or mask is None:
        source = portrait.load_source()
        rgb = np.array(source)
        mask = portrait.water_mask(rgb)
    for stem, width, box, phase0, flip in SECTION_WAVES:
        for theme in ("dark", "light"):
            dest = WAVES / f"{stem}-{theme}.webp"
            frames = render_section_wave(theme, rgb, mask, width, box, phase0, flip)
            if stem == "wave-sm-2":
                bg = DARK_BG if theme == "dark" else LIGHT_BG
                padded = []
                for frame in frames:
                    canvas = Image.new("RGB", (frame.width, frame.height + 16), bg)
                    canvas.paste(frame, (0, 0))
                    padded.append(canvas)
                frames = padded
            save_webp(frames, dest, duration_ms=WAVE_MS, quality=WAVE_QUALITY, lossless=theme == "light")
            print(dest.name, dest.stat().st_size, frames[0].size)


def build_divider(rgb: np.ndarray | None = None, mask: np.ndarray | None = None) -> None:
    WAVES.mkdir(parents=True, exist_ok=True)
    if rgb is None or mask is None:
        source = portrait.load_source()
        rgb = np.array(source)
        mask = portrait.water_mask(rgb)
    for theme in ("dark", "light"):
        dest = WAVES / f"wave-v2-{theme}.webp"
        frames = render_divider(theme, rgb, mask)
        save_webp(frames, dest, duration_ms=WAVE_MS, quality=DIVIDER_QUALITY, lossless=theme == "light")
        print(dest.name, dest.stat().st_size, frames[0].size)


def load_webp_frames(path: Path) -> tuple[list[Image.Image], int]:
    im = Image.open(path)
    frames = []
    duration = 268
    for i in range(im.n_frames):
        im.seek(i)
        frames.append(im.convert("RGB"))
    return frames, duration


def optimize_hero(src: Path, dest: Path, size: int, quality: int) -> None:
    frames, duration = load_webp_frames(src)
    resized = [frame.resize((size, size), Image.Resampling.LANCZOS) for frame in frames]
    save_webp(resized, dest, duration_ms=duration, quality=quality)
    print(dest.name, dest.stat().st_size, "frames", len(resized), "size", size)


def light_glyph_color(pixel: np.ndarray | tuple[int, ...]) -> tuple[int, int, int]:
    """Keep the source hue, then darken it so the glyph reads on the light canvas."""
    arr = np.array(pixel, dtype=np.float32)
    gray = float(arr.mean())
    out = gray + (arr - gray) * 2.6
    out = np.clip(out, 0, 255)
    lum = float(out.mean())
    if lum > 62:
        out *= 62 / lum
    out = np.clip(out, 0, 110)
    return tuple(int(c) for c in out)


def recolor_light(frame: Image.Image) -> Image.Image:
    arr = np.array(frame.convert("RGB")).astype(np.float32)
    lum = arr.mean(axis=2, keepdims=True)
    dark_bg = np.array(DARK_BG, dtype=np.float32)
    light_bg = np.array(LIGHT_BG, dtype=np.float32)
    is_bg = (lum[..., 0] < 36) | (np.abs(arr - dark_bg).sum(axis=2) < 36)
    gray = arr.mean(axis=2, keepdims=True)
    out = gray + (arr - gray) * 2.6
    out = np.clip(out, 0, 255)
    glyph_lum = out.mean(axis=2, keepdims=True)
    out *= np.minimum(1.0, 62 / np.maximum(glyph_lum, 1))
    out = np.clip(out, 0, 110)
    out[is_bg] = light_bg
    return Image.fromarray(out.astype(np.uint8))


def export_heroes(src: Path) -> None:
    im = Image.open(src)
    total = im.n_frames
    step = max(1, round(total / HERO_FRAMES))
    dark_frames = []
    light_frames = []
    for i in range(0, total, step):
        im.seek(i)
        frame = im.convert("RGB").resize((HERO_SIZE, HERO_SIZE), Image.Resampling.LANCZOS)
        dark_frames.append(frame)
        light_frames.append(recolor_light(frame))
        if len(dark_frames) >= HERO_FRAMES:
            break
    duration = max(1, int(round(1000 / portrait.FPS * step)))
    save_webp(dark_frames, ASSETS / "hero.webp", duration_ms=duration, quality=HERO_Q_DARK)
    save_webp(light_frames, ASSETS / "hero-light.webp", duration_ms=duration, quality=HERO_Q_LIGHT, lossless=True)
    print("hero", (ASSETS / "hero.webp").stat().st_size, "frames", len(dark_frames), "ms", duration)
    print("hero-light", (ASSETS / "hero-light.webp").stat().st_size, "frames", len(light_frames))


def recompress_hero(
    src_bytes: bytes,
    dest: Path,
    size: int,
    step: int,
    quality: int,
    darken: float | None = None,
) -> None:
    im = Image.open(BytesIO(src_bytes))
    frames = []
    for i in range(0, im.n_frames, step):
        im.seek(i)
        frame = im.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
        if darken is not None:
            arr = np.array(frame).astype(np.float32)
            lum = arr.mean(axis=2, keepdims=True)
            arr = np.where(lum < 235, np.clip(arr * darken, 0, 255), arr)
            frame = Image.fromarray(arr.astype(np.uint8))
        frames.append(frame)
    duration = 67 * step
    save_webp(frames, dest, duration_ms=duration, quality=quality)
    print(dest.name, dest.stat().st_size, "frames", len(frames), "size", size)


def wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines[:2]


def card(path: Path, title: str, body: str, theme: str, thumb: Image.Image | None) -> None:
    w, h = CARD_W, CARD_H
    if theme == "dark":
        bg, border, title_c, body_c, accent = (13, 17, 23), (33, 48, 68), (230, 237, 243), (139, 148, 158), (88, 166, 255)
    else:
        bg, border, title_c, body_c, accent = (246, 248, 250), (208, 215, 222), (31, 35, 40), (101, 109, 118), (9, 105, 218)
    im = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=10, outline=border, width=2)
    font_title = ImageFont.truetype(FONT_BOLD, 18)
    font_body = ImageFont.truetype(FONT_REG, 13)
    text_x = 16
    if thumb is not None:
        t = thumb.convert("RGB")
        t.thumbnail((118, 88), Image.Resampling.LANCZOS)
        im.paste(t, (12, (h - t.height) // 2))
        text_x = 142
    else:
        draw.rectangle((0, 0, 5, h), fill=accent)
        text_x = 18
    draw.text((text_x, 32), title, font=font_title, fill=title_c)
    yy = 58
    for line in wrap(draw, body, font_body, w - text_x - 16):
        draw.text((text_x, yy), line, font=font_body, fill=body_c)
        yy += 16
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def build_cards() -> None:
    thumbs = {
        "do-the-git-thing": Path("/tmp/profile-assets/dtgt-f38.png"),
        "ou-va-mon-argent": Path("/tmp/profile-assets/ouva-budget.png"),
    }
    cards = [
        ("do-the-git-thing", "do-the-git-thing", "Agent skill: restate, reframe, prove the loop."),
        ("ou-va-mon-argent", "Où va mon argent", "Where public money goes, sourced figures."),
        ("youtube-reel-to-obsidian", "youtube-reel-to-obsidian", "YouTube, Instagram, Telegram to Obsidian."),
        ("geoprice", "GeoPrice", "Booking hotel prices. Stopped Oct 2026."),
        ("openinsiderbot", "openInsiderBot", "US insider purchases. Trading paused."),
        ("pont", "Pont", "Phone chat to the agents on a Mac."),
        ("longinus", "Longinus / Bonelli", "Embroidered polo brand."),
        ("studio-video", "Studio vidéo", "Voice, Minecraft, script to videos."),
        ("gylt-harvest", "GYLT disk harvest", "Parked vault ingest pipeline."),
        ("gylt-ke", "GYLT knowledge engine", "Search and topic maps over the vault."),
    ]
    for slug, title, body in cards:
        thumb = None
        src = thumbs.get(slug)
        if src and src.exists():
            thumb = Image.open(src)
            if slug == "ou-va-mon-argent":
                thumb = thumb.crop((0, 0, min(1400, thumb.width), min(900, thumb.height)))
        for theme, folder in (("dark", PROJECTS), ("light", PROJECTS / "light")):
            dest = folder / f"{slug}.png"
            card(dest, title, body, theme, thumb)
        print("card", slug)


def type_palette(theme: str) -> dict[str, tuple[int, int, int]]:
    if theme == "dark":
        return {
            "bg": (7, 11, 18),
            "stroke": (33, 48, 68),
            "text": (88, 166, 255),
            "muted": (139, 148, 158),
            "ok": (63, 185, 80),
            "cursor": (88, 166, 255),
            "cmd": (230, 237, 243),
        }
    return {
        "bg": (246, 248, 250),
        "stroke": (208, 215, 222),
        "text": (9, 105, 218),
        "muted": (101, 109, 118),
        "ok": (26, 127, 55),
        "cursor": (9, 105, 218),
        "cmd": (31, 35, 40),
    }


def typed_sequence(text: str, hold: int = 12, erase: bool = True) -> list[tuple[str, bool]]:
    """Visible prefix plus whether the cursor is drawn."""
    steps: list[tuple[str, bool]] = []
    for i in range(1, len(text) + 1):
        steps.append((text[:i], True))
    for i in range(hold):
        steps.append((text, i % 6 < 3))
    if erase:
        for i in range(len(text) - 1, -1, -1):
            steps.append((text[:i], True))
        steps.append(("", True))
    return steps


def render_typing_frame(
    visible: str,
    cursor_on: bool,
    theme: str,
    width: int = 800,
    height: int = 104,
) -> Image.Image:
    pal = type_palette(theme)
    im = Image.new("RGB", (width, height), pal["bg"])
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=20, outline=pal["stroke"], width=2)
    font = ImageFont.truetype(portrait.FONT_PATH, 40, index=0)
    x, y = 48, 28
    draw.text((x, y), visible, font=font, fill=pal["text"])
    if cursor_on:
        cx = x + int(draw.textlength(visible, font=font)) + 4
        draw.rectangle((cx, 32, cx + 18, 76), fill=pal["cursor"])
    return im


def render_terminal_frame(
    visible: str,
    cursor_on: bool,
    theme: str,
    width: int = 620,
    height: int = 120,
) -> Image.Image:
    pal = type_palette(theme)
    im = Image.new("RGB", (width, height), pal["bg"])
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=16, outline=pal["stroke"], width=3)
    for cx, color in ((28, (255, 95, 86)), (52, (255, 189, 46)), (76, (39, 201, 63))):
        draw.ellipse((cx - 8, 16, cx + 8, 32), fill=color)
    title = ImageFont.truetype(portrait.FONT_PATH, 18, index=0)
    body = ImageFont.truetype(portrait.FONT_PATH, 22, index=0)
    foot = ImageFont.truetype(portrait.FONT_PATH, 18, index=0)
    draw.text((width / 2, 24), "zsh", font=title, fill=pal["muted"], anchor="mm")
    draw.text((24, 58), "$", font=body, fill=pal["muted"])
    draw.text((48, 58), visible, font=body, fill=pal["cmd"])
    if cursor_on:
        cx = 48 + int(draw.textlength(visible, font=body)) + 3
        draw.rectangle((cx, 56, cx + 12, 82), fill=pal["cursor"])
    draw.text((24, 92), "listed on skills.sh", font=foot, fill=pal["ok"])
    return im


def build_typewriters() -> None:
    UI.mkdir(parents=True, exist_ok=True)
    typing_steps: list[tuple[str, bool]] = []
    for phrase in TYPE_PHRASES:
        typing_steps.extend(typed_sequence(phrase))
    term_steps = typed_sequence(TERM_CMD, hold=16, erase=True)
    for theme, suffix in (("dark", ""), ("light", "-light")):
        typing_frames = [render_typing_frame(text, cursor, theme) for text, cursor in typing_steps]
        dest = UI / f"typing{suffix}.webp"
        save_webp(typing_frames, dest, duration_ms=80, quality=78)
        print(dest.name, dest.stat().st_size, typing_frames[0].size, "frames", len(typing_frames))
        term_frames = [render_terminal_frame(text, cursor, theme) for text, cursor in term_steps]
        dest = UI / f"terminal{suffix}.webp"
        save_webp(term_frames, dest, duration_ms=70, quality=78)
        print(dest.name, dest.stat().st_size, term_frames[0].size, "frames", len(term_frames))


def rewrite_svg_width(path: Path, old: str = 'width="840"', new: str = 'width="720"') -> None:
    text = path.read_text()
    text = text.replace(old, new).replace('viewBox="0 0 840', 'viewBox="0 0 720')
    text = text.replace('x="420"', 'x="360"').replace('x="812"', 'x="692"')
    path.write_text(text)


def build_languages_light() -> None:
    src = (ASSETS / "languages.svg").read_text()
    light = (
        src.replace("#070b12", "#f6f8fa")
        .replace("#0d1520", "#eaeef2")
        .replace("#58a6ff", "#0969da")
        .replace("#e6edf3", "#1f2328")
        .replace("#8b949e", "#656d76")
    )
    (ASSETS / "languages-light.svg").write_text(light)
    print("languages-light")


def main() -> None:
    dark_src = git_blob("assets/hero.webp")
    build_logos()
    build_badge()
    build_waves()
    build_typewriters()
    recompress_hero(dark_src, ASSETS / "hero.webp", HERO_SIZE, 4, HERO_Q_DARK)
    frames, duration = load_webp_frames(ASSETS / "hero.webp")
    save_webp(
        [recolor_light(frame) for frame in frames],
        ASSETS / "hero-light.webp",
        duration_ms=duration,
        quality=HERO_Q_LIGHT,
        lossless=True,
    )
    print("hero-light", (ASSETS / "hero-light.webp").stat().st_size, "frames", len(frames))
    build_cards()
    rewrite_svg_width(ASSETS / "ui" / "stack.svg")
    rewrite_svg_width(ASSETS / "languages.svg")
    build_languages_light()


if __name__ == "__main__":
    main()
