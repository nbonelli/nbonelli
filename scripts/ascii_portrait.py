#!/usr/bin/env python3
"""Render a high-quality colored ASCII portrait GIF from the profile picture.

Hero motion: water swirl + breathing + watch shine + wink + wrist turn.
"""

from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "source" / "pp.jpg"
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"

# Tunable constants. Change these, rerun, compare the GIF.
COLS = 210
FONT_SIZE = 8
FRAMES = 36
FPS = 15
HERO_EXPORT = 840
WEBP_QUALITY = 70
RAMP = ".'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
BG = (7, 11, 18)
WATER_SWIRL = 0.055
WATER_AMP = 7.5
WATER_WAVELENGTH = 38.0
BREATH_PX = 8.0
WRIST_DEG = 4.2
WRIST_PIVOT = (892.0, 602.0)
CONTRAST = 1.16
COLOR_BOOST = 1.22
SHARPEN = 1.35

# Landmarks on the 1024×1024 source.
# Visible eye only. The brow occupies y<=238 and must stay still.
WINK_X0 = 430
WINK_X1 = 499
WINK_BROW_MAX_Y = 239
WATCH = (888, 562, 938, 630)
WATCH_CENTER = (912.0, 596.0)
WATCH_RADIUS = 30.0
# Head stays readable: freeze only a thin halo, not the water beside the jaw.
HEAD_Y_MAX = 430
HEAD_X0 = 340
HEAD_X1 = 680
HEAD_HALO = 2
BODY_HALO = 5


def load_source() -> Image.Image:
    image = Image.open(SOURCE).convert("RGB")
    image = ImageEnhance.Contrast(image).enhance(CONTRAST)
    image = ImageEnhance.Color(image).enhance(COLOR_BOOST)
    image = image.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(SHARPEN * 80), threshold=2))
    return image


def cell_metrics(font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    bbox = font.getbbox("M")
    width = max(1, bbox[2] - bbox[0] + 1)
    height = max(1, int(round(FONT_SIZE * 1.22)))
    return width, height


def water_color(rgb: np.ndarray) -> np.ndarray:
    red = rgb[:, :, 0].astype(np.int16)
    green = rgb[:, :, 1].astype(np.int16)
    blue = rgb[:, :, 2].astype(np.int16)
    return (blue > red + 10) & (blue > 46) & (blue + 10 >= green)


def head_protect(rgb: np.ndarray) -> np.ndarray:
    """Keep the face and hair still during the water warp. Water beside the jaw stays free."""
    water = water_color(rgb)
    lum = (
        0.2126 * rgb[:, :, 0].astype(np.float32)
        + 0.7152 * rgb[:, :, 1].astype(np.float32)
        + 0.0722 * rgb[:, :, 2].astype(np.float32)
    )
    h, w = water.shape
    yy, xx = np.ogrid[:h, :w]
    head_box = (yy < HEAD_Y_MAX) & (xx > HEAD_X0) & (xx < HEAD_X1)
    solid = head_box & ~water & (lum > 18)
    return dilate_mask(solid, HEAD_HALO)


def water_mask(rgb: np.ndarray) -> np.ndarray:
    return water_color(rgb) & ~head_protect(rgb)


def bilinear_sample(rgb: np.ndarray, src_x: np.ndarray, src_y: np.ndarray) -> np.ndarray:
    h, w = rgb.shape[:2]
    x0 = np.floor(src_x).astype(np.int32)
    y0 = np.floor(src_y).astype(np.int32)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(x0, 0, w - 1)
    y0 = np.clip(y0, 0, h - 1)
    wx = (src_x - np.floor(src_x))[..., None]
    wy = (src_y - np.floor(src_y))[..., None]
    ia = rgb[y0, x0].astype(np.float32)
    ib = rgb[y0, x1].astype(np.float32)
    ic = rgb[y1, x0].astype(np.float32)
    id_ = rgb[y1, x1].astype(np.float32)
    sampled = ia * (1 - wx) * (1 - wy) + ib * wx * (1 - wy) + ic * (1 - wx) * wy + id_ * wx * wy
    return np.clip(sampled, 0, 255).astype(np.uint8)


def warp_water(rgb: np.ndarray, mask: np.ndarray, phase: float) -> np.ndarray:
    h, w = mask.shape
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
    cx, cy = w * 0.50, h * 0.50
    dx, dy = xx - cx, yy - cy
    angle = WATER_SWIRL * math.sin(phase)
    cos_a, sin_a = math.cos(-angle), math.sin(-angle)
    swirl_x = cx + dx * cos_a - dy * sin_a
    swirl_y = cy + dx * sin_a + dy * cos_a
    wave_x = WATER_AMP * np.sin(2 * math.pi * yy / WATER_WAVELENGTH + phase)
    wave_y = WATER_AMP * 0.65 * np.cos(2 * math.pi * xx / (WATER_WAVELENGTH * 1.2) + phase * 0.9)
    src_x = np.where(mask, swirl_x + wave_x, xx)
    src_y = np.where(mask, swirl_y + wave_y, yy)
    warped = bilinear_sample(rgb, src_x, src_y)
    out = rgb.copy()
    out[mask] = warped[mask]
    protect = head_protect(rgb)
    out[protect] = rgb[protect]
    return out


def apply_breath(rgb: np.ndarray, phase: float) -> np.ndarray:
    """Raise and lower the whole figure in one direction. Background water stays put."""
    h, w = rgb.shape[:2]
    rise = BREATH_PX * math.sin(phase)
    if abs(rise) < 1e-3:
        return rgb
    # Body includes the head, neck, torso and water sitting on the suit.
    body = dilate_mask(~water_color(rgb), BODY_HALO)
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
    warped = bilinear_sample(rgb, xx, yy + rise)
    weight = np.array(
        Image.fromarray((body.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(radius=1.4)),
        dtype=np.float32,
    ) / 255.0
    weight = np.where(body, np.maximum(weight, 0.92), weight)
    mixed = rgb.astype(np.float32) * (1.0 - weight[..., None]) + warped.astype(np.float32) * weight[..., None]
    return np.clip(mixed, 0, 255).astype(np.uint8)


def dilate_mask(mask: np.ndarray, steps: int = 1) -> np.ndarray:
    out = mask.copy()
    for _ in range(steps):
        grown = out.copy()
        grown[1:, :] |= out[:-1, :]
        grown[:-1, :] |= out[1:, :]
        grown[:, 1:] |= out[:, :-1]
        grown[:, :-1] |= out[:, 1:]
        out = grown
    return out


def hand_mask(rgb: np.ndarray) -> np.ndarray:
    h, w = rgb.shape[:2]
    yy, xx = np.ogrid[:h, :w]
    region = (xx >= 630) & (xx <= 970) & (yy >= 340) & (yy <= 655)
    red = rgb[:, :, 0].astype(np.int16)
    green = rgb[:, :, 1].astype(np.int16)
    blue = rgb[:, :, 2].astype(np.int16)
    lum = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    # Strict skin: the looser test grabbed the suit beside the wrist.
    skin = (red > 100) & (red > green + 10) & (red > blue + 16) & (green > 50)
    x0, y0, x1, y1 = WATCH
    watch = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    core = region & (skin | watch)
    near = dilate_mask(core, 1)
    dark = lum < 50
    dens = np.array(
        Image.fromarray((dark.astype(np.uint8) * 255)).filter(ImageFilter.BoxBlur(2)),
        dtype=np.float32,
    ) / 255.0
    # Thin finger outline only. Water between the fingers and the suit stay out.
    outlines = near & dark & (dens < 0.50) & dilate_mask(skin, 2)
    return region & (core | outlines)


def apply_wrist_turn(rgb: np.ndarray, phase: float) -> np.ndarray:
    """Rotate the V around the wrist. The hand stays rigid so fingers keep their volume."""
    angle = math.radians(WRIST_DEG) * math.sin(phase)
    if abs(angle) < 1e-4:
        return rgb
    h, w = rgb.shape[:2]
    # One pixel of outline travel. A wider dilate grabbed water between the fingers and the suit.
    mask = dilate_mask(hand_mask(rgb), 1)
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
    px, py = WRIST_PIVOT
    # Inverse rotation: each destination pixel reads the unrotated hand.
    cos_a, sin_a = math.cos(-angle), math.sin(-angle)
    dx, dy = xx - px, yy - py
    src_x = px + dx * cos_a - dy * sin_a
    src_y = py + dx * sin_a + dy * cos_a
    ix = np.clip(np.round(src_x).astype(np.int32), 0, w - 1)
    iy = np.clip(np.round(src_y).astype(np.int32), 0, h - 1)
    covered = mask[iy, ix]
    # Union of the rest pose and the turned pose, so fingertips are neither clipped nor thinned.
    union = mask | covered
    weight = np.array(
        Image.fromarray((union.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(radius=1.0)),
        dtype=np.float32,
    ) / 255.0
    weight = np.where(union, 1.0, weight)
    warped = bilinear_sample(rgb, src_x, src_y)
    mixed = rgb.astype(np.float32) * (1.0 - weight[..., None]) + warped.astype(np.float32) * weight[..., None]
    return np.clip(mixed, 0, 255).astype(np.uint8)


def wink_lids(x: float) -> tuple[float, float]:
    t = (x - WINK_X0) / max(1.0, WINK_X1 - WINK_X0 - 1)
    arch = math.sin(math.pi * min(1.0, max(0.0, t)))
    upper = 243.4 - 1.4 * arch
    lower = 258.6 + 2.0 * arch
    return upper, lower


def apply_wink(rgb: np.ndarray, amount: float) -> np.ndarray:
    """Close the visible eye from the lids. The brow above y=239 stays untouched."""
    if amount <= 0.01:
        return rgb
    out = rgb.copy()
    original = rgb.astype(np.float32)
    h, w = out.shape[:2]
    lash = np.array([32.0, 16.0, 14.0], dtype=np.float32)
    for x in range(WINK_X0, WINK_X1):
        upper, lower = wink_lids(x)
        meet = upper + 0.64 * (lower - upper)
        upper_now = upper + (meet - upper) * amount
        # Lower lid rises fully so both lids meet on the closed slit.
        lower_now = lower - (lower - meet) * amount
        lid_y = int(np.clip(round(upper) - 3, WINK_BROW_MAX_Y + 1, h - 1))
        cheek_y = int(np.clip(round(lower) + 3, 0, h - 1))
        x0s, x1s = max(0, x - 1), min(w, x + 2)
        lid_patch = original[max(WINK_BROW_MAX_Y + 1, lid_y - 1) : lid_y + 2, x0s:x1s].reshape(-1, 3)
        lid_lum = 0.2126 * lid_patch[:, 0] + 0.7152 * lid_patch[:, 1] + 0.0722 * lid_patch[:, 2]
        lid_kept = lid_patch[lid_lum < 170]
        lid_skin = (lid_kept if len(lid_kept) else lid_patch).mean(axis=0)
        cheek_skin = original[max(0, cheek_y - 1) : min(h, cheek_y + 2), x0s:x1s].mean(axis=(0, 1))
        # Closed lid sits in shadow; the under-brow highlight is too bright.
        lid_skin = 0.35 * lid_skin + 0.65 * cheek_skin * 0.82
        y0 = max(WINK_BROW_MAX_Y + 1, int(math.floor(upper - 1)))
        y1 = min(h - 1, int(math.ceil(lower + 2)))
        corner = min(x - WINK_X0, WINK_X1 - 1 - x) / 6.0
        edge = float(np.clip(corner, 0.25, 1.0))
        for y in range(y0, y1 + 1):
            covered_by_upper = (upper - 0.4) <= y <= (upper_now + 0.55)
            covered_by_lower = (lower_now - 0.55) <= y <= (lower + 0.4)
            if not (covered_by_upper or covered_by_lower):
                continue
            if amount > 0.55 and abs(y - meet) <= 1.15:
                paint = lash
            elif covered_by_upper:
                paint = lid_skin * 0.94
            else:
                paint = cheek_skin * 0.97
            cover = edge * min(1.0, 0.35 + amount)
            # Soft leading edge of each lid.
            if covered_by_upper and y > upper_now - 1.1:
                cover *= float(np.clip((upper_now + 0.55 - y) / 1.1, 0.15, 1))
            if covered_by_lower and y < lower_now + 1.1:
                cover *= float(np.clip((y - (lower_now - 0.55)) / 1.1, 0.15, 1))
            mixed = original[y, x] * (1.0 - cover) + paint * cover
            out[y, x] = np.clip(mixed, 0, 255).astype(np.uint8)
    if amount > 0.35:
        # Soften column streaks on the closed lid without touching the brow.
        eye = out[241:263, WINK_X0:WINK_X1].astype(np.float32)
        blur = eye.copy()
        blur[:, 1:-1] = (eye[:, :-2] + eye[:, 1:-1] + eye[:, 2:]) / 3.0
        out[241:263, WINK_X0:WINK_X1] = np.clip(blur, 0, 255).astype(np.uint8)
    return out


def wink_amount(frame: int, frames: int) -> float:
    # One wink near 70% of the loop: close, hold, open.
    t = frame / frames
    if t < 0.66 or t > 0.82:
        return 0.0
    u = (t - 0.66) / 0.16
    if u < 0.35:
        return u / 0.35
    if u < 0.62:
        return 1.0
    return max(0.0, 1.0 - (u - 0.62) / 0.38)


def apply_watch_shine(rgb: np.ndarray, phase: float) -> np.ndarray:
    x0, y0, x1, y1 = WATCH
    out = rgb.copy().astype(np.float32)
    patch = out[y0:y1, x0:x1]
    h, w = patch.shape[:2]
    yy, xx = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
    # Diagonal band sweeping across the watch once per loop.
    sweep = (xx / max(1, w - 1) + yy / max(1, h - 1)) * 0.5
    center = (math.sin(phase) * 0.5 + 0.5)
    band = np.exp(-((sweep - center) ** 2) / (2 * 0.045**2))
    yy_abs = yy + y0
    xx_abs = xx + x0
    dist = np.sqrt((xx_abs - WATCH_CENTER[0]) ** 2 + (yy_abs - WATCH_CENTER[1]) ** 2)
    dial = np.clip(1.0 - dist / WATCH_RADIUS, 0, 1)
    shine = (band * dial * 150.0)[..., None]
    patch += shine
    patch[:, :, 2] += band * dial * 40.0
    out[y0:y1, x0:x1] = np.clip(patch, 0, 255)
    return out.astype(np.uint8)


def to_grid(image: Image.Image, cols: int, cell_w: int, cell_h: int) -> tuple[np.ndarray, int]:
    rows = max(1, round(cols * (image.height / image.width) * (cell_w / cell_h)))
    small = image.resize((cols, rows), Image.Resampling.LANCZOS)
    small = ImageEnhance.Contrast(small).enhance(1.08)
    return np.array(small), rows


def luminance(cell: np.ndarray) -> float:
    r, g, b = cell.astype(np.float32)
    return float(0.2126 * r + 0.7152 * g + 0.0722 * b)


def render_ascii(
    grid: np.ndarray,
    font: ImageFont.FreeTypeFont,
    cell_w: int,
    cell_h: int,
) -> Image.Image:
    rows, cols = grid.shape[:2]
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), BG)
    draw = ImageDraw.Draw(canvas)
    ramp_last = len(RAMP) - 1
    for y in range(rows):
        for x in range(cols):
            pixel = grid[y, x]
            lum = luminance(pixel)
            char = RAMP[min(ramp_last, int((lum / 255) ** 0.82 * ramp_last))]
            color = tuple(int(c) for c in pixel)
            if lum < 42:
                color = tuple(min(255, int(c * 1.62) + 30) for c in color)
            elif lum < 88:
                color = tuple(min(255, int(c * 1.16) + 10) for c in color)
            draw.text((x * cell_w, y * cell_h), char, font=font, fill=color)
    return canvas


def export_frames(frames: list[Image.Image]) -> list[Image.Image]:
    if frames[0].size == (HERO_EXPORT, HERO_EXPORT):
        return frames
    return [frame.resize((HERO_EXPORT, HERO_EXPORT), Image.Resampling.LANCZOS) for frame in frames]


def save_webp(frames: list[Image.Image], dest: Path, fps: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.stem}-frames"
    if tmp.exists():
        for old in tmp.glob("*"):
            old.unlink()
    tmp.mkdir(parents=True, exist_ok=True)
    exported = export_frames(frames)
    paths = []
    for i, frame in enumerate(exported):
        path = tmp / f"{i:03d}.png"
        frame.save(path)
        paths.append(str(path))
    duration_ms = max(1, int(round(1000 / fps)))
    img2webp = subprocess.run(["which", "img2webp"], capture_output=True, text=True)
    if img2webp.returncode == 0:
        subprocess.run(
            [
                "img2webp", "-loop", "0", "-d", str(duration_ms),
                "-lossy", "-q", str(WEBP_QUALITY), "-m", "6", "-mixed",
                *paths, "-o", str(dest),
            ],
            check=True,
            capture_output=True,
        )
        return
    duration = [duration_ms] * len(exported)
    exported[0].save(
        dest,
        save_all=True,
        append_images=exported[1:],
        duration=duration,
        loop=0,
        quality=WEBP_QUALITY,
        method=6,
    )


def save_gif(frames: list[Image.Image], dest: Path, fps: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.stem}-frames"
    if tmp.exists():
        for old in tmp.glob("*"):
            old.unlink()
    tmp.mkdir(parents=True, exist_ok=True)
    exported = export_frames(frames)
    for i, frame in enumerate(exported):
        frame.save(tmp / f"{i:03d}.png")
    palette = tmp / "palette.png"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(fps), "-i", str(tmp / "%03d.png"),
            "-vf", "palettegen=max_colors=96:stats_mode=diff", str(palette),
        ],
        check=True,
        capture_output=True,
    )
    raw = tmp / "raw.gif"
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(fps), "-i", str(tmp / "%03d.png"),
            "-i", str(palette), "-lavfi", "paletteuse=dither=none",
            "-loop", "0", str(raw),
        ],
        check=True,
        capture_output=True,
    )
    gifsicle = subprocess.run(["which", "gifsicle"], capture_output=True, text=True)
    if gifsicle.returncode == 0:
        subprocess.run(
            ["gifsicle", "-O3", "--lossy=80", "--colors", "96", str(raw), "-o", str(dest)],
            check=True,
            capture_output=True,
        )
        return
    raw.replace(dest)


def reinforce_wink_grid(grid: np.ndarray, amount: float) -> np.ndarray:
    if amount < 0.45:
        return grid
    rows, cols = grid.shape[:2]
    out = grid.copy()
    gx0 = int(WINK_X0 / 1024 * cols)
    gx1 = max(gx0 + 1, int(WINK_X1 / 1024 * cols))
    for gx in range(gx0, gx1):
        src_x = (gx + 0.5) * 1024 / cols
        upper, lower = wink_lids(src_x)
        meet = upper + 0.64 * (lower - upper)
        gy_u = int(upper / 1024 * rows)
        gy_l = max(gy_u + 1, int(lower / 1024 * rows))
        gy_lash = int(np.clip(meet / 1024 * rows, 0, rows - 1))
        skin_y = min(rows - 1, gy_l + 1)
        skin = out[skin_y, gx].astype(np.float32)
        for gy in range(max(0, gy_u), min(rows, gy_l + 1)):
            out[gy, gx] = (0.25 * out[gy, gx] + 0.75 * skin).astype(np.uint8)
        out[gy_lash, gx] = (out[gy_lash, gx] * 0.22).astype(np.uint8)
    return out


def compose_frame(rgb: np.ndarray, mask: np.ndarray, frame: int, frames: int) -> np.ndarray:
    phase = 2 * math.pi * frame / frames
    posed = apply_wink(rgb, wink_amount(frame, frames))
    posed = apply_watch_shine(posed, phase)
    posed = apply_wrist_turn(posed, phase)
    posed = apply_breath(posed, phase)
    posed = warp_water(posed, water_mask(posed), phase)
    return posed


def build(mode: str, dest: Path) -> None:
    font = ImageFont.truetype(FONT_PATH, FONT_SIZE, index=0)
    cell_w, cell_h = cell_metrics(font)
    source = load_source()
    rgb = np.array(source)
    mask = water_mask(rgb)

    if mode == "still":
        grid, _ = to_grid(source, COLS, cell_w, cell_h)
        still = render_ascii(grid, font, cell_w, cell_h)
        dest.parent.mkdir(parents=True, exist_ok=True)
        still.save(dest)
        print(f"wrote {dest} {still.size}")
        return

    if mode == "wink":
        winked = apply_wink(rgb, 1.0)
        grid, _ = to_grid(Image.fromarray(winked), COLS, cell_w, cell_h)
        still = render_ascii(grid, font, cell_w, cell_h)
        dest.parent.mkdir(parents=True, exist_ok=True)
        still.save(dest)
        print(f"wrote {dest} {still.size}")
        return

    frames: list[Image.Image] = []
    for i in range(FRAMES):
        if mode == "water":
            phase = 2 * math.pi * i / FRAMES
            composed = warp_water(rgb, mask, phase)
        elif mode == "hero":
            composed = compose_frame(rgb, mask, i, FRAMES)
        else:
            raise SystemExit(f"unknown mode {mode}")
        grid, _ = to_grid(Image.fromarray(composed), COLS, cell_w, cell_h)
        if mode == "hero":
            grid = reinforce_wink_grid(grid, wink_amount(i, FRAMES))
        frames.append(render_ascii(grid, font, cell_w, cell_h))
        if i % 6 == 0:
            print(f"frame {i + 1}/{FRAMES}")

    if dest.suffix.lower() == ".webp":
        save_webp(frames, dest, FPS)
    else:
        save_gif(frames, dest, FPS)
    print(f"wrote {dest} frames={len(frames)} size={HERO_EXPORT}x{HERO_EXPORT}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["still", "wink", "water", "hero"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.mode, args.out)


if __name__ == "__main__":
    main()
