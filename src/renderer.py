"""Transparent PNG overlay renderer for 9:16 TOP5 YouTube Shorts."""

import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
HEADER_H = 380
VIDEO_H = H - HEADER_H  # 1540

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\meiryob.ttc",
    r"C:\Windows\Fonts\YuGothB.ttc",
    r"C:\Windows\Fonts\BIZ-UDGothicB.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_text_outline(draw, xy, text, font, fill, outline=(0, 0, 0, 255), stroke=6, anchor=None):
    draw.text(
        xy,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke,
        stroke_fill=outline,
        anchor=anchor,
    )


def draw_crown(draw, cx, cy, size=24, fill=(255, 215, 0, 255)):
    s = size
    pts = [
        (cx - s * 0.55, cy + s * 0.35),
        (cx - s * 0.65, cy - s * 0.25),
        (cx - s * 0.25, cy + s * 0.05),
        (cx, cy - s * 0.45),
        (cx + s * 0.25, cy + s * 0.05),
        (cx + s * 0.65, cy - s * 0.25),
        (cx + s * 0.55, cy + s * 0.35),
    ]
    draw.polygon(pts, fill=fill, outline=(40, 25, 0, 255))
    draw.rectangle(
        [cx - s * 0.55, cy + s * 0.35, cx + s * 0.55, cy + s * 0.50],
        fill=(235, 175, 0, 255),
        outline=(40, 25, 0, 255),
    )


def create_overlay_png(cfg: dict, current_rank: int, out_path: str, is_replay: bool = False, replay_speed: float = 0.5):
    """Render a 1080x1920 RGBA overlay PNG with clean high-transparency captions."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Top black header bar
    draw.rectangle([0, 0, W, HEADER_H], fill=(0, 0, 0, 255))
    f_sub = load_font(62)
    f_main = load_font(86)
    draw_text_outline(draw, (W // 2, 130), cfg["header_line1"], f_sub, fill=(255, 255, 255, 255), stroke=5, anchor="mm")
    draw_text_outline(draw, (W // 2, 255), cfg["header_line2"], f_main, fill=(255, 230, 0, 255), stroke=7, anchor="mm")
    draw.rectangle([0, HEADER_H - 4, W, HEADER_H], fill=(255, 220, 0, 200))

    # 2. Top-left Crown + 1..5 Ranking List (high transparency)
    items_by_rank = {item["rank"]: item for item in cfg["items"]}
    list_x = 34
    list_y = HEADER_H + 34
    row_h = 68

    f_num = load_font(40)
    f_lbl = load_font(34)

    for idx, r in enumerate([1, 2, 3, 4, 5]):
        ry = list_y + idx * row_h
        is_active = r == current_rank
        is_revealed = r >= current_rank

        if is_active:
            box_w = 500
            draw.rounded_rectangle(
                [list_x, ry, list_x + box_w, ry + 54],
                radius=12,
                fill=(0, 0, 0, 115),
                outline=(255, 225, 0, 235),
                width=3,
            )
        else:
            box_w = 450 if is_revealed else 135
            draw.rounded_rectangle(
                [list_x, ry, list_x + box_w, ry + 54],
                radius=10,
                fill=(0, 0, 0, 65),
            )

        if r == 1:
            crown_col = (255, 215, 0, 255)
        elif r == 2:
            crown_col = (210, 220, 230, 255)
        elif r == 3:
            crown_col = (225, 145, 70, 255)
        else:
            crown_col = (180, 180, 180, 230)

        draw_crown(draw, list_x + 34, ry + 27, size=24, fill=crown_col)

        num_col = (255, 235, 0, 255) if is_active else (255, 255, 255, 235)
        draw_text_outline(draw, (list_x + 76, ry + 27), f"{r}位", f_num, fill=num_col, stroke=4, anchor="lm")

        if is_revealed and r in items_by_rank:
            short_title = items_by_rank[r]["short_label"]
            lbl_col = (255, 240, 90, 255) if is_active else (235, 235, 235, 220)
            draw_text_outline(draw, (list_x + 154, ry + 27), short_title, f_lbl, fill=lbl_col, stroke=3, anchor="lm")

    # 2b. Top-right REPLAY badge
    if is_replay:
        bx0, by0, bx1, by1 = W - 340, HEADER_H + 34, W - 34, HEADER_H + 98
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=14,
            fill=(215, 25, 25, 185),
            outline=(255, 255, 255, 215),
            width=3,
        )
        f_rep = load_font(34)
        draw_text_outline(
            draw,
            ((bx0 + bx1) // 2, (by0 + by1) // 2),
            f"● REPLAY {replay_speed:g}x",
            f_rep,
            fill=(255, 255, 255, 255),
            stroke=3,
            anchor="mm",
        )

    # 3. Bottom caption (no heavy black box: thick outline + soft shadow)
    cur = items_by_rank[current_rank]
    caption_lines = cur.get("replay_caption_lines", cur["caption_lines"]) if is_replay else cur["caption_lines"]
    f_cap = load_font(58)

    line_heights = []
    for line in caption_lines:
        bbox = draw.textbbox((0, 0), line, font=f_cap, stroke_width=9)
        line_heights.append(bbox[3] - bbox[1])

    gap = 18
    total_h = sum(line_heights) + gap * (len(caption_lines) - 1)
    cy = 1500 - total_h // 2

    for i, line in enumerate(caption_lines):
        if is_replay:
            col = (255, 95, 95, 255) if i == 0 else (255, 255, 255, 255)
        else:
            col = (255, 238, 45, 255) if (i == 0 or current_rank == 1) else (255, 255, 255, 255)
        tx, ty = W // 2, cy + line_heights[i] // 2
        draw.text((tx + 4, ty + 5), line, font=f_cap, fill=(0, 0, 0, 140), stroke_width=10, stroke_fill=(0, 0, 0, 140), anchor="mm")
        draw_text_outline(draw, (tx, ty), line, f_cap, fill=col, outline=(0, 0, 0, 255), stroke=9, anchor="mm")
        cy += line_heights[i] + gap

    # 4. Optional source credit
    if cur.get("credit"):
        f_cred = load_font(22)
        draw_text_outline(draw, (32, 1650), cur["credit"], f_cred, fill=(220, 220, 220, 180), stroke=2, anchor="lm")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path)
    return out_path
