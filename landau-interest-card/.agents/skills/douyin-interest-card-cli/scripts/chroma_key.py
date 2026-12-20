#!/usr/bin/env python3
"""Cut a solid-screen (green / blue / magenta) image into a transparent PNG.

Usage:
  python3 chroma_key.py <input> <output.png> [--qa qa.png] [--screen auto|green|blue|magenta]
                        [--allow-edge bottom] [--soft 0.12] [--hard 0.30] [--erode 1] [--feather 1]

Steps: sample the real screen colour from the border, key on colour difference
(screen channel minus the strongest other channel, divided by brightness, so gradients
and vignettes on a generated screen still key out), remove colour spill, erode the
alpha by --erode px and feather it by --feather px.

Prints one JSON line. "ok": false (exit 2) when the border is still opaque, which means
the screen was not removed or the subject touches the frame edge: regenerate the image
with more empty screen around the subject instead of tuning thresholds.
Needs Pillow and numpy (pip install pillow numpy).
"""

import argparse
import json
import sys

import numpy as np
from PIL import Image

SCREENS = {
    # key channel, the two other channels
    "green": (1, (0, 2)),
    "blue": (2, (0, 1)),
    "magenta": None,  # R and B high, G low
}


def screen_difference(rgb, screen):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if screen == "magenta":
        diff = np.minimum(r, b) - g
        bright = np.maximum(np.minimum(r, b), 1.0)
    else:
        key, others = SCREENS[screen]
        k = rgb[..., key]
        diff = k - np.maximum(rgb[..., others[0]], rgb[..., others[1]])
        bright = np.maximum(k, 1.0)
    return diff, diff / bright


def border(arr, width):
    return np.concatenate(
        [
            arr[:width].reshape(-1, *arr.shape[2:]),
            arr[-width:].reshape(-1, *arr.shape[2:]),
            arr[:, :width].reshape(-1, *arr.shape[2:]),
            arr[:, -width:].reshape(-1, *arr.shape[2:]),
        ]
    )


def detect_screen(rgb):
    edge = border(rgb, max(2, min(rgb.shape[:2]) // 50))
    best, best_score = "green", -1.0
    for name in SCREENS:
        _, ratio = screen_difference(edge, name)
        score = float(np.median(ratio))
        if score > best_score:
            best, best_score = name, score
    return best


def shift_stack(a, radius):
    """All (2r+1)^2 shifted copies of a, edge-padded."""
    p = np.pad(a, radius, mode="edge")
    h, w = a.shape
    return [
        p[dy : dy + h, dx : dx + w]
        for dy in range(2 * radius + 1)
        for dx in range(2 * radius + 1)
    ]


def erode(a, radius):
    for _ in range(radius):
        a = np.minimum.reduce(shift_stack(a, 1))
    return a


def feather(a, radius):
    for _ in range(radius):
        a = np.mean(shift_stack(a, 1), axis=0)
    return a


def despill(rgb, screen, alpha):
    out = rgb.copy()
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    if screen == "green":
        out[..., 1] = np.minimum(g, np.maximum(r, b))
    elif screen == "blue":
        out[..., 2] = np.minimum(b, np.maximum(r, g))
    else:
        spill = np.clip(np.minimum(r, b) - g, 0, None)
        out[..., 0] = r - spill
        out[..., 2] = b - spill
    # Fully opaque interior keeps its colour; despill only where the screen bled in.
    edge = (alpha < 0.98)[..., None]
    return np.where(edge, out, rgb)


def checker(h, w, size=24):
    yy, xx = np.mgrid[0:h, 0:w]
    tile = ((yy // size + xx // size) % 2).astype(np.float32)
    return np.stack([200 + tile * 40] * 3, axis=-1)


def write_qa(rgb, alpha, path):
    h, w = alpha.shape
    a = alpha[..., None]
    panels = []
    for bg in (checker(h, w), np.full((h, w, 3), (18, 10, 8), np.float32), np.full((h, w, 3), 255, np.float32)):
        panels.append(rgb * a + bg * (1 - a))
    qa = np.concatenate(panels, axis=1).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(qa)
    if img.width > 1800:
        img = img.resize((1800, round(img.height * 1800 / img.width)), Image.LANCZOS)
    img.save(path, quality=88)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--qa", help="write a checker / dark / white preview here")
    parser.add_argument("--screen", default="auto", choices=["auto", *SCREENS])
    parser.add_argument("--soft", type=float, default=0.12, help="ratio below this stays opaque")
    parser.add_argument("--hard", type=float, default=0.30, help="ratio above this is fully transparent")
    parser.add_argument("--min-diff", type=float, default=18, help="ignore screen differences under this (dark noise)")
    parser.add_argument("--erode", type=int, default=1)
    parser.add_argument("--feather", type=int, default=1)
    parser.add_argument(
        "--allow-edge",
        action="append",
        default=[],
        choices=["top", "bottom", "left", "right"],
        help="edge the subject may touch on purpose, e.g. bottom for a waist-up portrait",
    )
    parser.add_argument("--max-border", type=float, default=0.03, help="fail when more of the border stays opaque")
    args = parser.parse_args()

    rgb = np.asarray(Image.open(args.input).convert("RGB"), dtype=np.float32)
    screen = detect_screen(rgb) if args.screen == "auto" else args.screen
    diff, ratio = screen_difference(rgb, screen)

    # Transparent where the pixel is clearly screen-coloured; dark pixels need a real difference.
    key = np.clip((ratio - args.soft) / max(args.hard - args.soft, 1e-6), 0, 1)
    key *= np.clip((diff - args.min_diff * 0.5) / max(args.min_diff * 0.5, 1e-6), 0, 1)
    alpha = 1.0 - key
    alpha = feather(erode(alpha, args.erode), args.feather)
    alpha[alpha < 0.02] = 0

    clean = despill(rgb, screen, alpha)
    out = np.dstack([clean, alpha * 255]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out).save(args.output, optimize=True)
    if args.qa:
        write_qa(clean, alpha, args.qa)

    width = max(2, min(alpha.shape) // 100)
    edges = {
        "top": alpha[:width],
        "bottom": alpha[-width:],
        "left": alpha[:, :width],
        "right": alpha[:, -width:],
    }
    checked = [a.ravel() for name, a in edges.items() if name not in args.allow_edge]
    border_opaque = float(np.mean(np.concatenate(checked) > 0.1)) if checked else 0.0
    corner_points = {(0, 0): ("top", "left"), (0, -1): ("top", "right"), (-1, 0): ("bottom", "left"), (-1, -1): ("bottom", "right")}
    corners = [
        float(alpha[y, x])
        for (y, x), sides in corner_points.items()
        if not set(sides) & set(args.allow_edge)
    ] or [0.0]
    soft_edge = (alpha > 0.05) & (alpha < 0.95)
    spill_left = 0.0
    if soft_edge.any():
        d2, _ = screen_difference(clean, screen)
        spill_left = float(np.mean(d2[soft_edge] > args.min_diff))
    ok = border_opaque <= args.max_border and max(corners) < 0.05
    report = {
        "ok": ok,
        "screen": screen,
        "output": args.output,
        "qa": args.qa,
        "size": [int(alpha.shape[1]), int(alpha.shape[0])],
        "subjectRatio": round(float(np.mean(alpha > 0.5)), 3),
        "borderOpaqueRatio": round(border_opaque, 3),
        "allowedEdges": args.allow_edge,
        "corners": [round(c, 3) for c in corners],
        "edgeSpillRatio": round(spill_left, 3),
    }
    if not ok:
        report["hint"] = (
            "Border still opaque: the screen has a floor, shadow or gradient the key cannot remove, "
            "or the subject touches the frame. Regenerate with the screen prompt (subject centred, "
            "empty margin on all sides) rather than raising --hard."
        )
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
