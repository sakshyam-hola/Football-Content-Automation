"""
FootyFlow AI - Graphics Generation Engine (Phase 6)
High-resolution 9:16 vertical football graphic synthesizer using Pillow.
Renders player profile cards, stat comparison boards, tactical football pitches,
timeline graphics, and broadcast headline banners with safe margin compliance.
"""
import os
import math
import logging
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger("FootyFlow.GraphicsGenerator")

DEFAULT_THEME = {
    "bg_color": (13, 17, 23),          # Deep dark sports navy/charcoal #0D1117
    "card_bg": (22, 27, 34),           # Elevated card surface #161B22
    "card_border": (48, 54, 61),       # Subtle boundary border #30363D
    "accent_primary": (0, 255, 135),    # Vibrant pitch green #00FF87
    "accent_secondary": (56, 239, 125),# Mint bright #38EF7D
    "accent_gold": (243, 156, 18),     # Golden ball gold #F39C12
    "text_main": (240, 246, 252),      # Off-white primary text #F0F6FC
    "text_muted": (139, 148, 158),     # Secondary gray #8B949E
    "pitch_turf": (15, 38, 25),        # Deep emerald turf
    "pitch_lines": (255, 255, 255, 160)# Semi-transparent crisp white pitch lines
}

SAFE_MARGIN_TOP = 240
SAFE_MARGIN_BOTTOM = 380
SAFE_MARGIN_X = 60


class GraphicsGenerator:
    """
    Renders 1080x1920 (9:16) broadcast-grade vertical football graphics.
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or os.path.join("data", "visuals", "generated")
        os.makedirs(self.output_dir, exist_ok=True)
        self.font_paths = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibri.ttf",
        ]

    def _get_font(self, size: int, bold: bool = False) -> ImageFont.ImageFont:
        candidates = []
        if bold:
            candidates.extend(["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"])
        candidates.extend(["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"])

        for path in candidates:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    def create_canvas(self, width: int = 1080, height: int = 1920, bg_color: Tuple[int, int, int] = (13, 17, 23)) -> Image.Image:
        """Creates a blank 9:16 vertical canvas with subtle gradient texture."""
        base = Image.new("RGB", (width, height), bg_color)
        draw = ImageDraw.Draw(base)

        # Draw subtle atmospheric gradient vignetting
        for y in range(0, height, 4):
            factor = math.sin(y / height * math.pi) * 0.12
            r = min(255, int(bg_color[0] + factor * 40))
            g = min(255, int(bg_color[1] + factor * 60))
            b = min(255, int(bg_color[2] + factor * 50))
            draw.line([(0, y), (width, y)], fill=(r, g, b), width=4)

        return base

    def _draw_header_badge(self, draw: ImageDraw.ImageDraw, tag_text: str, theme: Dict[str, Any], y_pos: int = 250):
        font_tag = self._get_font(28, bold=True)
        bbox = font_tag.getbbox(tag_text.upper())
        text_w = bbox[2] - bbox[0]
        badge_w = text_w + 50
        badge_h = 54
        badge_x = (1080 - badge_w) // 2

        # Draw badge pill
        draw.rounded_rectangle(
            [(badge_x, y_pos), (badge_x + badge_w, y_pos + badge_h)],
            radius=27,
            fill=theme.get("card_bg", DEFAULT_THEME["card_bg"]),
            outline=theme.get("accent_primary", DEFAULT_THEME["accent_primary"]),
            width=2
        )
        draw.text(
            (badge_x + 25, y_pos + 10),
            tag_text.upper(),
            font=font_tag,
            fill=theme.get("accent_primary", DEFAULT_THEME["accent_primary"])
        )

    def render_title_headline(
        self,
        headline: str,
        subheadline: Optional[str] = None,
        category_tag: str = "FOOTBALL BREAKING",
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders a high-impact opening title card for hook scenes.
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        # 1. Category Tag Pill
        self._draw_header_badge(draw, category_tag, t, y_pos=SAFE_MARGIN_TOP + 40)

        # 2. Main Headline Card
        card_x1 = SAFE_MARGIN_X
        card_x2 = 1080 - SAFE_MARGIN_X
        card_y1 = SAFE_MARGIN_TOP + 150
        card_y2 = 1920 - SAFE_MARGIN_BOTTOM - 80

        draw.rounded_rectangle(
            [(card_x1, card_y1), (card_x2, card_y2)],
            radius=24,
            fill=t["card_bg"],
            outline=t["card_border"],
            width=3
        )

        # Accent top bar on card
        draw.rounded_rectangle(
            [(card_x1 + 40, card_y1), (card_x2 - 40, card_y1 + 8)],
            radius=4,
            fill=t["accent_primary"]
        )

        # Headline text wrapping
        font_h1 = self._get_font(68, bold=True)
        words = headline.split()
        lines = []
        current_line = []

        for word in words:
            test_line = " ".join(current_line + [word])
            bbox = font_h1.getbbox(test_line)
            if (bbox[2] - bbox[0]) < (card_x2 - card_x1 - 100):
                current_line.append(word)
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            lines.append(" ".join(current_line))

        # Center vertically inside the card
        line_height = 86
        total_text_h = len(lines) * line_height
        start_y = card_y1 + ((card_y2 - card_y1 - total_text_h) // 2) - 40

        for idx, line in enumerate(lines[:6]):
            bbox = font_h1.getbbox(line)
            w = bbox[2] - bbox[0]
            x = (1080 - w) // 2
            y = start_y + (idx * line_height)
            draw.text((x, y), line, font=font_h1, fill=t["text_main"])

        # Subheadline if available
        if subheadline:
            font_sub = self._get_font(34, bold=False)
            bbox = font_sub.getbbox(subheadline)
            sub_w = bbox[2] - bbox[0]
            sub_x = (1080 - sub_w) // 2
            sub_y = start_y + total_text_h + 30
            if sub_y + 40 < card_y2:
                draw.text((sub_x, sub_y), subheadline, font=font_sub, fill=t["text_muted"])

        # FootyFlow AI watermark at bottom of card
        font_wm = self._get_font(22, bold=True)
        draw.text((card_x1 + 40, card_y2 - 50), "FOOTYFLOW AI • VERIFIED RESEARCH", font=font_wm, fill=t["text_muted"])

        target_path = output_path or os.path.join(self.output_dir, f"title_{abs(hash(headline)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def render_player_card(
        self,
        player_name: str,
        club: str,
        nationality: str,
        position: str,
        stats_dict: Dict[str, Any],
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders an authentic sports player profile card with key metrics.
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        self._draw_header_badge(draw, "PLAYER PROFILE", t, y_pos=SAFE_MARGIN_TOP)

        card_x1 = SAFE_MARGIN_X
        card_x2 = 1080 - SAFE_MARGIN_X
        card_y1 = SAFE_MARGIN_TOP + 90
        card_y2 = 1920 - SAFE_MARGIN_BOTTOM - 60

        # Card container
        draw.rounded_rectangle(
            [(card_x1, card_y1), (card_x2, card_y2)],
            radius=28,
            fill=t["card_bg"],
            outline=t["card_border"],
            width=3
        )

        # Player Avatar Placeholder Ring (Original football pitch circle with kit icon)
        avatar_cx = 540
        avatar_cy = card_y1 + 170
        avatar_r = 100
        draw.ellipse(
            [(avatar_cx - avatar_r, avatar_cy - avatar_r), (avatar_cx + avatar_r, avatar_cy + avatar_r)],
            fill=(26, 34, 46),
            outline=t["accent_primary"],
            width=4
        )
        # Position badge inside avatar
        font_pos = self._get_font(44, bold=True)
        bbox = font_pos.getbbox(position)
        pw = bbox[2] - bbox[0]
        draw.text((avatar_cx - (pw // 2), avatar_cy - 25), position, font=font_pos, fill=t["accent_primary"])

        # Player Name
        font_name = self._get_font(56, bold=True)
        bbox = font_name.getbbox(player_name)
        nw = bbox[2] - bbox[0]
        draw.text(((1080 - nw) // 2, card_y1 + 300), player_name, font=font_name, fill=t["text_main"])

        # Club & Nationality info
        info_str = f"{club.upper()}  •  {nationality.upper()}"
        font_info = self._get_font(28, bold=False)
        bbox = font_info.getbbox(info_str)
        iw = bbox[2] - bbox[0]
        draw.text(((1080 - iw) // 2, card_y1 + 375), info_str, font=font_info, fill=t["text_muted"])

        # Divider line
        draw.line([(card_x1 + 60, card_y1 + 435), (card_x2 - 60, card_y1 + 435)], fill=t["card_border"], width=2)

        # Stats Grid (up to 4 items)
        stat_items = list(stats_dict.items())[:4]
        grid_y = card_y1 + 470
        slot_h = 135

        for idx, (label, val) in enumerate(stat_items):
            sy = grid_y + (idx * slot_h)
            # Row box
            draw.rounded_rectangle(
                [(card_x1 + 40, sy), (card_x2 - 40, sy + 110)],
                radius=14,
                fill=(18, 22, 29),
                outline=t["card_border"],
                width=1
            )
            # Stat Label
            font_lbl = self._get_font(30, bold=False)
            draw.text((card_x1 + 70, sy + 38), str(label).upper(), font=font_lbl, fill=t["text_muted"])

            # Stat Value
            font_val = self._get_font(46, bold=True)
            val_str = str(val)
            bbox = font_val.getbbox(val_str)
            vw = bbox[2] - bbox[0]
            draw.text((card_x2 - 70 - vw, sy + 30), val_str, font=font_val, fill=t["accent_gold"])

        target_path = output_path or os.path.join(self.output_dir, f"player_{abs(hash(player_name)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def render_stat_card(
        self,
        headline: str,
        primary_stat: str,
        stat_label: str,
        context_notes: Optional[str] = None,
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders a large statistics card for data-focused football facts.
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        self._draw_header_badge(draw, "FOOTBALL STATS", t, y_pos=SAFE_MARGIN_TOP)

        card_x1 = SAFE_MARGIN_X
        card_x2 = 1080 - SAFE_MARGIN_X
        card_y1 = SAFE_MARGIN_TOP + 100
        card_y2 = 1920 - SAFE_MARGIN_BOTTOM - 60

        draw.rounded_rectangle(
            [(card_x1, card_y1), (card_x2, card_y2)],
            radius=28,
            fill=t["card_bg"],
            outline=t["card_border"],
            width=3
        )

        # Headline
        font_h = self._get_font(42, bold=True)
        draw.text((card_x1 + 60, card_y1 + 80), headline.upper(), font=font_h, fill=t["text_muted"])

        # Huge Stat Display in Center
        font_stat = self._get_font(130, bold=True)
        bbox = font_stat.getbbox(primary_stat)
        sw = bbox[2] - bbox[0]
        sx = (1080 - sw) // 2
        sy = card_y1 + 300
        draw.text((sx, sy), primary_stat, font=font_stat, fill=t["accent_primary"])

        # Stat Label Underneath
        font_sub = self._get_font(44, bold=True)
        bbox = font_sub.getbbox(stat_label.upper())
        lw = bbox[2] - bbox[0]
        lx = (1080 - lw) // 2
        draw.text((lx, sy + 160), stat_label.upper(), font=font_sub, fill=t["text_main"])

        # Contextual Note Box
        if context_notes:
            notes_y = card_y1 + 620
            draw.rounded_rectangle(
                [(card_x1 + 50, notes_y), (card_x2 - 50, notes_y + 240)],
                radius=16,
                fill=(18, 22, 29),
                outline=t["card_border"],
                width=1
            )
            # Wrap context notes
            font_ctx = self._get_font(30, bold=False)
            words = context_notes.split()
            c_lines = []
            cur_line = []
            for w in words:
                test_l = " ".join(cur_line + [w])
                if (font_ctx.getbbox(test_l)[2] - font_ctx.getbbox(test_l)[0]) < (card_x2 - card_x1 - 160):
                    cur_line.append(w)
                else:
                    c_lines.append(" ".join(cur_line))
                    cur_line = [w]
            if cur_line:
                c_lines.append(" ".join(cur_line))

            for l_idx, l_text in enumerate(c_lines[:4]):
                draw.text((card_x1 + 80, notes_y + 40 + (l_idx * 46)), l_text, font=font_ctx, fill=t["text_muted"])

        target_path = output_path or os.path.join(self.output_dir, f"stat_{abs(hash(primary_stat)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def render_club_comparison(
        self,
        club_a: str,
        club_b: str,
        metrics: List[Dict[str, Any]],
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders a side-by-side head-to-head club or player comparison board.
        metrics: [{"label": "Goals", "val_a": "34", "val_b": "28"}, ...]
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        self._draw_header_badge(draw, "HEAD TO HEAD COMPARISON", t, y_pos=SAFE_MARGIN_TOP)

        card_x1 = SAFE_MARGIN_X
        card_x2 = 1080 - SAFE_MARGIN_X
        card_y1 = SAFE_MARGIN_TOP + 90
        card_y2 = 1920 - SAFE_MARGIN_BOTTOM - 60

        draw.rounded_rectangle(
            [(card_x1, card_y1), (card_x2, card_y2)],
            radius=28,
            fill=t["card_bg"],
            outline=t["card_border"],
            width=3
        )

        # Team Headers
        font_team = self._get_font(42, bold=True)
        # Club A (left)
        bbox_a = font_team.getbbox(club_a)
        draw.text((card_x1 + 60, card_y1 + 60), club_a.upper(), font=font_team, fill=t["accent_primary"])

        # VS in middle
        font_vs = self._get_font(36, bold=True)
        draw.text((515, card_y1 + 65), "VS", font=font_vs, fill=t["text_muted"])

        # Club B (right)
        bbox_b = font_team.getbbox(club_b)
        bw = bbox_b[2] - bbox_b[0]
        draw.text((card_x2 - 60 - bw, card_y1 + 60), club_b.upper(), font=font_team, fill=t["accent_gold"])

        draw.line([(card_x1 + 40, card_y1 + 130), (card_x2 - 40, card_y1 + 130)], fill=t["card_border"], width=2)

        # Rows of metrics
        row_y = card_y1 + 170
        slot_h = 130
        font_metric = self._get_font(28, bold=False)
        font_num = self._get_font(44, bold=True)

        for idx, m in enumerate(metrics[:6]):
            my = row_y + (idx * slot_h)
            lbl = str(m.get("label", "Metric")).upper()
            val_a = str(m.get("val_a", "-"))
            val_b = str(m.get("val_b", "-"))

            # Row container
            draw.rounded_rectangle(
                [(card_x1 + 40, my), (card_x2 - 40, my + 105)],
                radius=14,
                fill=(18, 22, 29),
                outline=t["card_border"],
                width=1
            )

            # Val A on left
            draw.text((card_x1 + 70, my + 30), val_a, font=font_num, fill=t["text_main"])

            # Metric label in center
            m_bbox = font_metric.getbbox(lbl)
            mw = m_bbox[2] - m_bbox[0]
            draw.text(((1080 - mw) // 2, my + 38), lbl, font=font_metric, fill=t["text_muted"])

            # Val B on right
            b_bbox = font_num.getbbox(val_b)
            val_b_w = b_bbox[2] - b_bbox[0]
            draw.text((card_x2 - 70 - val_b_w, my + 30), val_b, font=font_num, fill=t["text_main"])

        target_path = output_path or os.path.join(self.output_dir, f"h2h_{abs(hash(club_a + club_b)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def render_pitch_diagram(
        self,
        formation: str = "4-3-3",
        team_name: str = "TACTICAL BOARD",
        player_positions: Optional[List[Dict[str, Any]]] = None,
        tactical_notes: Optional[str] = None,
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders a full 2D football pitch diagram with standard lines, penalty boxes,
        center circle, and player formation markers.
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        self._draw_header_badge(draw, f"{formation} {team_name}".upper(), t, y_pos=SAFE_MARGIN_TOP)

        # Pitch Boundary Box (Vertical perspective)
        px1 = SAFE_MARGIN_X + 20
        px2 = 1080 - SAFE_MARGIN_X - 20
        py1 = SAFE_MARGIN_TOP + 80
        py2 = 1920 - SAFE_MARGIN_BOTTOM - 60
        pw = px2 - px1
        ph = py2 - py1

        # Fill turf
        draw.rectangle([(px1, py1), (px2, py2)], fill=t["pitch_turf"], outline=t["card_border"], width=3)

        # Mown grass alternate stripe pattern
        stripe_h = ph // 10
        for i in range(0, 10, 2):
            draw.rectangle(
                [(px1, py1 + i * stripe_h), (px2, min(py2, py1 + (i + 1) * stripe_h))],
                fill=(19, 46, 31)
            )

        # Pitch Lines
        line_color = (255, 255, 255)
        # Outer touchlines
        draw.rectangle([(px1, py1), (px2, py2)], outline=line_color, width=3)
        # Halfway line
        half_y = py1 + (ph // 2)
        draw.line([(px1, half_y), (px2, half_y)], fill=line_color, width=3)
        # Center Circle
        cc_r = 110
        draw.ellipse([(540 - cc_r, half_y - cc_r), (540 + cc_r, half_y + cc_r)], outline=line_color, width=3)
        # Center spot
        draw.ellipse([(535, half_y - 5), (545, half_y + 5)], fill=line_color)

        # Top Penalty Area
        box_w = 480
        box_h = 240
        draw.rectangle([(540 - (box_w // 2), py1), (540 + (box_w // 2), py1 + box_h)], outline=line_color, width=3)
        # Top 6-yard box
        draw.rectangle([(540 - 150, py1), (540 + 150, py1 + 90)], outline=line_color, width=2)

        # Bottom Penalty Area
        draw.rectangle([(540 - (box_w // 2), py2 - box_h), (540 + (box_w // 2), py2)], outline=line_color, width=3)
        # Bottom 6-yard box
        draw.rectangle([(540 - 150, py2 - 90), (540 + 150, py2)], outline=line_color, width=2)

        # Default formation positions if not provided
        if not player_positions:
            # Standard 4-3-3 attacking up
            player_positions = [
                {"role": "GK", "num": "1", "x": 0.5, "y": 0.90},
                {"role": "LB", "num": "3", "x": 0.2, "y": 0.74},
                {"role": "CB", "num": "4", "x": 0.4, "y": 0.77},
                {"role": "CB", "num": "5", "x": 0.6, "y": 0.77},
                {"role": "RB", "num": "2", "x": 0.8, "y": 0.74},
                {"role": "DM", "num": "6", "x": 0.5, "y": 0.60},
                {"role": "CM", "num": "8", "x": 0.32, "y": 0.48},
                {"role": "CM", "num": "10", "x": 0.68, "y": 0.48},
                {"role": "LW", "num": "11", "x": 0.22, "y": 0.28},
                {"role": "ST", "num": "9", "x": 0.5, "y": 0.20},
                {"role": "RW", "num": "7", "x": 0.78, "y": 0.28},
            ]

        # Draw Player Markers
        font_num = self._get_font(26, bold=True)
        font_role = self._get_font(20, bold=False)

        for p in player_positions:
            px = px1 + int(p["x"] * pw)
            py = py1 + int(p["y"] * ph)
            pr = 32

            # Player circle with glow
            draw.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=t["accent_primary"], outline=(255, 255, 255), width=2)

            # Player number
            num_str = str(p.get("num", ""))
            if num_str:
                bbox = font_num.getbbox(num_str)
                nw = bbox[2] - bbox[0]
                nh = bbox[3] - bbox[1]
                draw.text((px - (nw // 2), py - (nh // 2) - 4), num_str, font=font_num, fill=(13, 17, 23))

            # Role tag beneath
            role_str = str(p.get("role", "")).upper()
            if role_str:
                r_bbox = font_role.getbbox(role_str)
                rw = r_bbox[2] - r_bbox[0]
                draw.text((px - (rw // 2), py + pr + 4), role_str, font=font_role, fill=(255, 255, 255))

        # Tactical Notes Banner at bottom if present
        if tactical_notes:
            note_y = py2 - 80
            draw.rounded_rectangle(
                [(px1 + 20, note_y), (px2 - 20, py2 - 10)],
                radius=10,
                fill=(13, 17, 23, 230),
                outline=t["accent_primary"],
                width=1
            )
            font_note = self._get_font(24, bold=True)
            draw.text((px1 + 40, note_y + 20), tactical_notes[:60].upper(), font=font_note, fill=t["text_main"])

        target_path = output_path or os.path.join(self.output_dir, f"pitch_{abs(hash(formation + team_name)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def render_timeline(
        self,
        title: str,
        events: List[Dict[str, str]],
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Renders a football career or tournament journey timeline.
        events: [{"year": "2018", "label": "Monaco Breakthrough", "detail": "Ligue 1 Title"}, ...]
        """
        t = {**DEFAULT_THEME, **(theme or {})}
        img = self.create_canvas(1080, 1920, t["bg_color"])
        draw = ImageDraw.Draw(img)

        self._draw_header_badge(draw, "CAREER TIMELINE", t, y_pos=SAFE_MARGIN_TOP)

        card_x1 = SAFE_MARGIN_X
        card_x2 = 1080 - SAFE_MARGIN_X
        card_y1 = SAFE_MARGIN_TOP + 90
        card_y2 = 1920 - SAFE_MARGIN_BOTTOM - 60

        draw.rounded_rectangle(
            [(card_x1, card_y1), (card_x2, card_y2)],
            radius=28,
            fill=t["card_bg"],
            outline=t["card_border"],
            width=3
        )

        font_t = self._get_font(44, bold=True)
        draw.text((card_x1 + 60, card_y1 + 50), title.upper(), font=font_t, fill=t["text_main"])

        # Timeline Central Vertical Spine
        spine_x = card_x1 + 140
        draw.line([(spine_x, card_y1 + 140), (spine_x, card_y2 - 60)], fill=t["card_border"], width=4)

        event_items = events[:5]
        slot_h = 160
        start_y = card_y1 + 160

        font_yr = self._get_font(30, bold=True)
        font_lbl = self._get_font(34, bold=True)
        font_dtl = self._get_font(26, bold=False)

        for idx, ev in enumerate(event_items):
            ey = start_y + (idx * slot_h)
            year = str(ev.get("year", ""))
            label = str(ev.get("label", ""))
            detail = str(ev.get("detail", ""))

            # Timeline Node Circle
            draw.ellipse(
                [(spine_x - 18, ey + 15), (spine_x + 18, ey + 51)],
                fill=t["card_bg"],
                outline=t["accent_primary"],
                width=4
            )

            # Year on left
            y_bbox = font_yr.getbbox(year)
            yw = y_bbox[2] - y_bbox[0]
            draw.text((spine_x - yw - 40, ey + 18), year, font=font_yr, fill=t["accent_primary"])

            # Event content card on right
            draw.rounded_rectangle(
                [(spine_x + 50, ey), (card_x2 - 50, ey + 120)],
                radius=14,
                fill=(18, 22, 29),
                outline=t["card_border"],
                width=1
            )
            draw.text((spine_x + 75, ey + 20), label, font=font_lbl, fill=t["text_main"])
            if detail:
                draw.text((spine_x + 75, ey + 68), detail, font=font_dtl, fill=t["text_muted"])

        target_path = output_path or os.path.join(self.output_dir, f"timeline_{abs(hash(title)) % 100000}.png")
        img.save(target_path, "PNG")
        return target_path

    def dispatch_scene_graphic(
        self,
        visual_type: str,
        data: Dict[str, Any],
        output_path: Optional[str] = None,
        theme: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Dispatches graphics rendering based on visual_type.
        Fallback to render_title_headline if type is unknown.
        """
        v_type = (visual_type or "title_headline").lower()

        if v_type in ("player_card", "player_profile"):
            return self.render_player_card(
                player_name=data.get("player_name", "Football Star"),
                club=data.get("club", "Top Club"),
                nationality=data.get("nationality", "Global"),
                position=data.get("position", "FWD"),
                stats_dict=data.get("stats", {"Matches": 38, "Goals": 28, "Assists": 14, "Rating": 8.9}),
                output_path=output_path,
                theme=theme
            )
        elif v_type in ("stat_card", "statistics", "data_card"):
            return self.render_stat_card(
                headline=data.get("headline", "RECORD BREAKING METRIC"),
                primary_stat=data.get("primary_stat", "94%"),
                stat_label=data.get("stat_label", "PASS ACCURACY"),
                context_notes=data.get("context_notes", "Ranked #1 in Europe's top 5 leagues this season."),
                output_path=output_path,
                theme=theme
            )
        elif v_type in ("club_comparison", "head_to_head", "comparison"):
            return self.render_club_comparison(
                club_a=data.get("club_a", "REAL MADRID"),
                club_b=data.get("club_b", "BARCELONA"),
                metrics=data.get("metrics", [
                    {"label": "Trophies", "val_a": "15", "val_b": "5"},
                    {"label": "UCL Wins", "val_a": "14", "val_b": "5"},
                    {"label": "League Titles", "val_a": "36", "val_b": "27"}
                ]),
                output_path=output_path,
                theme=theme
            )
        elif v_type in ("pitch_diagram", "tactical_diagram", "tactics", "formation"):
            return self.render_pitch_diagram(
                formation=data.get("formation", "4-3-3"),
                team_name=data.get("team_name", "HIGH PRESSING"),
                player_positions=data.get("player_positions"),
                tactical_notes=data.get("tactical_notes", "Overloading central midfield in transition."),
                output_path=output_path,
                theme=theme
            )
        elif v_type in ("timeline", "career_journey", "history"):
            return self.render_timeline(
                title=data.get("title", "CAREER HIGHLIGHTS"),
                events=data.get("events", [
                    {"year": "2018", "label": "Debut Match", "detail": "Scored on senior debut"},
                    {"year": "2021", "label": "Major Trophy", "detail": "Champions League Winner"},
                    {"year": "2024", "label": "Golden Boot", "detail": "Top scorer with 35 goals"}
                ]),
                output_path=output_path,
                theme=theme
            )
        else:
            return self.render_title_headline(
                headline=data.get("headline", data.get("title", "FOOTBALL ANALYSIS")),
                subheadline=data.get("subheadline", data.get("subtitle", "Verified Short-Form Football Story")),
                category_tag=data.get("category_tag", "FOOTYFLOW AI"),
                output_path=output_path,
                theme=theme
            )
