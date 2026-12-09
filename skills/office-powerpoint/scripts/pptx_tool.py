#!/usr/bin/env python3
"""Office PowerPoint Tool (pptx_tool.py).

Inspect, read, and create modern widescreen (16:9) presentations.
Supports dark navy, modern slate, tech blue, emerald, and clean light themes.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

# Make sure UTF-8 encoding is used on Windows console
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception as exc:
        sys.stderr.write(f"[WARN] stdout reconfigure skipped: {exc}\n")
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception as exc:
        sys.stdout.write(f"[WARN] stderr reconfigure skipped: {exc}\n")

try:
    import pptx
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_FILL
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt
except ImportError:
    sys.stderr.write("Error: python-pptx is not installed. Run: pip install python-pptx\n")
    sys.exit(1)

# Import reusable anti-slop & COM/Font/DNA helpers from sibling pptx_helpers.py
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from pptx_slot_audit import audit_slide_slot_capacities, validate_layout_warnings, validate_pptx_opc_package  # noqa: E402
from pptx_components import (  # noqa: E402
    build_components_index,
    generate_components_gallery,
    generate_templates_gallery,
    graft_component_slide,
    inspect_deck_deep,
    register_custom_components,
)
from pptx_helpers import (  # noqa: E402
    add_bleed_backdrop,
    add_minimal_table,
    add_natural_paragraphs,
    add_pic_fit,
    audit_template_dna,
    bring_to_front,
    build_deck_from_template,
    ensure_google_fonts,
    export_and_render_pptx,
    extract_fonts_from_file,
    format_template_dna_markdown,
    get_templates_registry,
    resolve_template_path,
    save_pptx_safe,
    send_to_back,
    set_cell_border,
)

# Slide constants (16:9 Widescreen)
SLIDE_WIDTH_INCHES = 13.333
SLIDE_HEIGHT_INCHES = 7.5
MARGIN_LEFT = 0.8
MARGIN_RIGHT = 0.8
MARGIN_TOP = 0.7
MARGIN_BOTTOM = 0.7
USABLE_WIDTH = SLIDE_WIDTH_INCHES - (MARGIN_LEFT + MARGIN_RIGHT)
CONTENT_TOP = 2.05
CONTENT_HEIGHT = SLIDE_HEIGHT_INCHES - CONTENT_TOP - MARGIN_BOTTOM

# Typography constants
FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"

# Color Palettes
THEMES: Dict[str, Dict[str, str]] = {
    "modern-slate": {
        "name": "Modern Slate",
        "bg": "#0F172A",          # Deep slate background
        "card_bg": "#1E293B",     # Card container
        "card_border": "#334155", # Border stroke
        "text_primary": "#F8FAFC",# White / near white
        "text_muted": "#94A3B8",  # Muted slate
        "accent": "#38BDF8",      # Sky blue highlight
        "accent_alt": "#818CF8",  # Indigo accent
        "badge_bg": "#0284C7",    # Sky badge
        "badge_text": "#FFFFFF",
        "font_heading": "Segoe UI",
        "font_body": "Segoe UI",
        "style_mode": "cards",
    },
    "dark-navy": {
        "name": "Dark Navy",
        "bg": "#0B132B",          # Deep midnight navy
        "card_bg": "#1C2541",     # Elevated navy card
        "card_border": "#3A506B", # Subtle border
        "text_primary": "#FFFFFF",
        "text_muted": "#A0AEC0",
        "accent": "#48CAE4",      # Bright cyan
        "accent_alt": "#00B4D8",
        "badge_bg": "#0077B6",
        "badge_text": "#FFFFFF",
        "font_heading": "Segoe UI",
        "font_body": "Segoe UI",
        "style_mode": "cards",
    },
    "tech-blue": {
        "name": "Tech Blue",
        "bg": "#0A192F",          # Deep oceanic navy
        "card_bg": "#172A45",     # Card background
        "card_border": "#233554", # Card stroke
        "text_primary": "#CCD6F6",# Crisp light text
        "text_muted": "#8892B0",  # Muted slate blue
        "accent": "#64FFDA",      # Mint / turquoise accent
        "accent_alt": "#38BDF8",
        "badge_bg": "#1E3A8A",
        "badge_text": "#64FFDA",
        "font_heading": "Segoe UI",
        "font_body": "Segoe UI",
        "style_mode": "cards",
    },
    "emerald": {
        "name": "Emerald Accent",
        "bg": "#062C23",          # Deep forest green
        "card_bg": "#0B3B30",     # Emerald container
        "card_border": "#135E4D", # Border stroke
        "text_primary": "#ECFDF5",# Pale emerald white
        "text_muted": "#A7F3D0",  # Muted mint
        "accent": "#10B981",      # Emerald highlight
        "accent_alt": "#34D399",
        "badge_bg": "#047857",
        "badge_text": "#ECFDF5",
        "font_heading": "Segoe UI",
        "font_body": "Segoe UI",
        "style_mode": "cards",
    },
    "light-clean": {
        "name": "Light Clean",
        "bg": "#F8FAFC",          # Off-white clean background
        "card_bg": "#FFFFFF",     # Pure white card
        "card_border": "#E2E8F0", # Light gray border
        "text_primary": "#0F172A",# Dark slate text
        "text_muted": "#64748B",  # Muted gray text
        "accent": "#2563EB",      # Cobalt blue
        "accent_alt": "#0D9488",  # Teal accent
        "badge_bg": "#DBEAFE",    # Light blue pill
        "badge_text": "#1E40AF",
        "font_heading": "Segoe UI",
        "font_body": "Segoe UI",
        "style_mode": "cards",
    },
    "academic-minimal": {
        "name": "Academic Minimal (Anti-Slop)",
        "bg": "#FFFFFF",          # Pure white canvas
        "card_bg": "#FFF1A8",     # Borderless warm yellow bleed backdrop
        "card_border": "#D9D9D9", # Thin table grid border
        "text_primary": "#000000",# Crisp black body text
        "text_muted": "#333333",  # Dark charcoal secondary text
        "title_color": "#003B73", # Academic deep navy title
        "accent": "#E91D2C",      # Section lead crimson red
        "accent_alt": "#2AA5FF",  # Section lead sky blue
        "badge_bg": "#FFF1A8",    # Soft warm highlight badge
        "badge_text": "#003B73",  # Navy badge text
        "font_heading": "Cabin",
        "font_body": "Cabin",
        "style_mode": "anti-slop",
    },
    "canva-soft": {
        "name": "Canva Soft Editorial (Anti-Slop)",
        "bg": "#FFFFFF",          # Pure white canvas
        "card_bg": "#FFF1A8",     # Warm yellow borderless bleed backdrop
        "card_border": "#D9D9D9", # Thin table grid border
        "text_primary": "#000000",# Black body text
        "text_muted": "#333333",  # Dark charcoal secondary text
        "title_color": "#003B73", # Deep navy title
        "accent": "#2AA5FF",      # Bright sky blue accent
        "accent_alt": "#E91D2C",  # Warm red accent
        "badge_bg": "#FFF1A8",
        "badge_text": "#003B73",
        "font_heading": "Calistoga",
        "font_body": "Cabin",
        "style_mode": "anti-slop",
    },
}


def hex_to_rgb(hex_code: str) -> RGBColor:
    """Convert hex string to RGBColor instance."""
    clean = hex_code.strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    return RGBColor(r, g, b)


class PresentationBuilder:
    """Builds styled widescreen 16:9 PowerPoint presentations."""

    def __init__(self, theme_name: str = "academic-minimal"):
        theme_key = theme_name.lower().strip()
        if theme_key not in THEMES:
            theme_key = "academic-minimal"
        self.theme_name = theme_key
        self.theme = THEMES[theme_key]
        self.font_heading = self.theme.get("font_heading", FONT_HEADING)
        self.font_body = self.theme.get("font_body", FONT_BODY)
        self.style_mode = self.theme.get("style_mode", "cards")
        if self.style_mode == "anti-slop":
            ensure_google_fonts([self.font_heading, self.font_body])
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_WIDTH_INCHES)
        self.prs.slide_height = Inches(SLIDE_HEIGHT_INCHES)
        self.blank_layout = self.prs.slide_layouts[6]

    def _apply_slide_background(self, slide) -> None:
        """Apply theme background color to slide."""
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = hex_to_rgb(self.theme["bg"])

        backdrop = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            0,
            0,
            Inches(SLIDE_WIDTH_INCHES),
            Inches(SLIDE_HEIGHT_INCHES),
        )
        backdrop.name = "Slide Backdrop"
        backdrop.fill.solid()
        backdrop.fill.fore_color.rgb = hex_to_rgb(self.theme["bg"])
        backdrop.line.fill.background()

    def _add_header(
        self,
        slide,
        title: str,
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
    ) -> float:
        """Add standard slide header and return bottom coordinate in inches."""
        current_top = MARGIN_TOP

        # Eyebrow / Pill Badge
        if badge:
            badge_box = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(MARGIN_LEFT),
                Inches(current_top),
                Inches(min(2.8, max(1.2, len(badge) * 0.12 + 0.4))),
                Inches(0.32),
            )
            badge_box.name = "Slide Badge"
            badge_box.fill.solid()
            badge_box.fill.fore_color.rgb = hex_to_rgb(self.theme["badge_bg"])
            badge_box.line.fill.background()
            tf_b = badge_box.text_frame
            tf_b.word_wrap = False
            tf_b.margin_left = Inches(0.1)
            tf_b.margin_right = Inches(0.1)
            tf_b.margin_top = Inches(0.02)
            tf_b.margin_bottom = Inches(0.02)
            p_b = tf_b.paragraphs[0]
            p_b.text = badge.upper()
            p_b.font.name = self.font_heading
            p_b.font.size = Pt(10)
            p_b.font.bold = True
            p_b.font.color.rgb = hex_to_rgb(self.theme["badge_text"])
            current_top += 0.38

        # Title text box
        title_box = slide.shapes.add_textbox(
            Inches(MARGIN_LEFT),
            Inches(current_top),
            Inches(USABLE_WIDTH),
            Inches(0.55),
        )
        title_box.name = "Slide Title"
        tf_t = title_box.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = Inches(0)
        tf_t.margin_top = Inches(0)
        tf_t.margin_right = Inches(0)
        tf_t.margin_bottom = Inches(0)
        p_t = tf_t.paragraphs[0]
        p_t.text = title
        p_t.font.name = self.font_heading
        p_t.font.size = Pt(26)
        p_t.font.bold = True
        p_t.font.color.rgb = hex_to_rgb(self.theme.get("title_color", self.theme["text_primary"]))
        current_top += 0.58

        # Subtitle text box
        if subtitle:
            sub_box = slide.shapes.add_textbox(
                Inches(MARGIN_LEFT),
                Inches(current_top),
                Inches(USABLE_WIDTH),
                Inches(0.38),
            )
            sub_box.name = "Slide Subtitle"
            tf_s = sub_box.text_frame
            tf_s.word_wrap = True
            tf_s.margin_left = Inches(0)
            tf_s.margin_top = Inches(0)
            tf_s.margin_right = Inches(0)
            tf_s.margin_bottom = Inches(0)
            p_s = tf_s.paragraphs[0]
            p_s.text = subtitle
            p_s.font.name = self.font_body
            p_s.font.size = Pt(15 if self.style_mode == "anti-slop" else 13)
            p_s.font.bold = self.style_mode == "anti-slop"
            p_s.font.color.rgb = hex_to_rgb(
                self.theme["accent"] if self.style_mode == "anti-slop" else self.theme["text_muted"]
            )
            current_top += 0.42
        else:
            current_top += 0.1

        return current_top

    def _set_notes(self, slide, notes: Optional[str]) -> None:
        """Set speaker notes for the given slide."""
        if not notes:
            return
        notes_frame = slide.notes_slide.notes_text_frame
        notes_frame.text = notes.strip()

    def add_title_slide(
        self,
        title: str,
        subtitle: Optional[str] = None,
        author: Optional[str] = None,
        date: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add modern hero title slide."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)

        current_y = 1.9

        # Eyebrow / Pill Badge
        if badge:
            badge_box = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(MARGIN_LEFT),
                Inches(current_y),
                Inches(min(3.2, max(1.4, len(badge) * 0.12 + 0.5))),
                Inches(0.36),
            )
            badge_box.name = "Slide Badge"
            badge_box.fill.solid()
            badge_box.fill.fore_color.rgb = hex_to_rgb(self.theme["badge_bg"])
            badge_box.line.fill.background()
            tf_b = badge_box.text_frame
            tf_b.word_wrap = False
            tf_b.margin_left = Inches(0.12)
            tf_b.margin_top = Inches(0.04)
            p_b = tf_b.paragraphs[0]
            p_b.text = badge.upper()
            p_b.font.name = FONT_HEADING
            p_b.font.size = Pt(11)
            p_b.font.bold = True
            p_b.font.color.rgb = hex_to_rgb(self.theme["badge_text"])
            current_y += 0.55

        # Title
        t_box = slide.shapes.add_textbox(
            Inches(MARGIN_LEFT),
            Inches(current_y),
            Inches(USABLE_WIDTH),
            Inches(1.4),
        )
        t_box.name = "Slide Title"
        tf = t_box.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0)
        tf.margin_top = Inches(0)
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_HEADING
        p.font.size = Pt(40)
        p.font.bold = True
        p.font.color.rgb = hex_to_rgb(self.theme["text_primary"])
        current_y += 1.45

        # Subtitle
        if subtitle:
            s_box = slide.shapes.add_textbox(
                Inches(MARGIN_LEFT),
                Inches(current_y),
                Inches(USABLE_WIDTH),
                Inches(0.9),
            )
            s_box.name = "Slide Subtitle"
            tf_s = s_box.text_frame
            tf_s.word_wrap = True
            tf_s.margin_left = Inches(0)
            tf_s.margin_top = Inches(0)
            p_s = tf_s.paragraphs[0]
            p_s.text = subtitle
            p_s.font.name = FONT_BODY
            p_s.font.size = Pt(18)
            p_s.font.color.rgb = hex_to_rgb(self.theme["text_muted"])
            current_y += 0.95

        # Accent divider line
        divider = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(MARGIN_LEFT),
            Inches(current_y),
            Inches(2.5),
            Inches(0.05),
        )
        divider.name = "Accent Line"
        divider.fill.solid()
        divider.fill.fore_color.rgb = hex_to_rgb(self.theme["accent"])
        divider.line.fill.background()
        current_y += 0.35

        # Footer details
        meta_items = []
        if author:
            meta_items.append(author)
        if date:
            meta_items.append(date)
        if meta_items:
            f_box = slide.shapes.add_textbox(
                Inches(MARGIN_LEFT),
                Inches(current_y),
                Inches(USABLE_WIDTH),
                Inches(0.4),
            )
            f_box.name = "Slide Metadata"
            tf_f = f_box.text_frame
            tf_f.margin_left = Inches(0)
            p_f = tf_f.paragraphs[0]
            p_f.text = "   |   ".join(meta_items)
            p_f.font.name = FONT_BODY
            p_f.font.size = Pt(13)
            p_f.font.color.rgb = hex_to_rgb(self.theme["accent"])

        self._set_notes(slide, notes)

    def add_section_slide(
        self,
        title: str,
        subtitle: Optional[str] = None,
        notes: Optional[str] = None,
        badge: Optional[str] = None,
    ) -> None:
        """Add section break divider slide."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)

        card_w = 9.8
        card_h = 3.6
        card_left = (SLIDE_WIDTH_INCHES - card_w) / 2
        card_top = (SLIDE_HEIGHT_INCHES - card_h) / 2

        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(card_left),
            Inches(card_top),
            Inches(card_w),
            Inches(card_h),
        )
        card.name = "Section Card"
        card.fill.solid()
        card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
        card.line.color.rgb = hex_to_rgb(self.theme["card_border"])
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.6)
        tf.margin_right = Inches(0.6)
        tf.margin_top = Inches(0.6)

        p0 = tf.paragraphs[0]
        p0.text = (badge or "SECTION").upper()
        p0.font.name = FONT_HEADING
        p0.font.size = Pt(12)
        p0.font.bold = True
        p0.font.color.rgb = hex_to_rgb(self.theme["accent"])

        p1 = tf.add_paragraph()
        p1.text = title
        p1.font.name = FONT_HEADING
        p1.font.size = Pt(32)
        p1.font.bold = True
        p1.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

        if subtitle:
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.name = FONT_BODY
            p2.font.size = Pt(16)
            p2.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

        self._set_notes(slide, notes)

    def add_metrics_slide(
        self,
        title: str,
        metrics: List[Dict[str, str]],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add slide featuring KPI metric badge containers."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        if not metrics:
            raise ValueError(f"metrics slide '{title}' needs at least one metric")

        count = min(4, len(metrics))
        card_top = max(CONTENT_TOP, header_bottom + 0.1)
        card_h = SLIDE_HEIGHT_INCHES - card_top - MARGIN_BOTTOM
        gap = 0.35
        card_w = (USABLE_WIDTH - (count - 1) * gap) / count

        for i in range(count):
            m = metrics[i]
            val = str(m.get("value", m.get("val", "--")))
            label = str(m.get("label", m.get("name", "Metric")))
            desc = str(m.get("description", m.get("desc", "")))

            card_left = MARGIN_LEFT + i * (card_w + gap)

            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(card_left),
                Inches(card_top),
                Inches(card_w),
                Inches(card_h),
            )
            card.name = f"Metric Card {i+1}"
            card.fill.solid()
            card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
            card.line.color.rgb = hex_to_rgb(self.theme["card_border"])
            card.line.width = Pt(1.5)

            # Top accent bar on card
            accent_bar = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(card_left + 0.3),
                Inches(card_top + 0.3),
                Inches(0.8),
                Inches(0.06),
            )
            accent_bar.name = f"Accent Bar {i+1}"
            accent_bar.fill.solid()
            accent_bar.fill.fore_color.rgb = hex_to_rgb(self.theme["accent"])
            accent_bar.line.fill.background()

            tf = card.text_frame
            tf.word_wrap = True
            tf.margin_left = Inches(0.3)
            tf.margin_right = Inches(0.3)
            tf.margin_top = Inches(0.55)

            p_val = tf.paragraphs[0]
            p_val.text = val
            p_val.font.name = FONT_HEADING
            p_val.font.size = Pt(36 if len(val) <= 6 else 28)
            p_val.font.bold = True
            p_val.font.color.rgb = hex_to_rgb(self.theme["accent"])

            p_lbl = tf.add_paragraph()
            p_lbl.text = label.upper()
            p_lbl.font.name = FONT_HEADING
            p_lbl.font.size = Pt(12)
            p_lbl.font.bold = True
            p_lbl.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

            if desc:
                p_desc = tf.add_paragraph()
                p_desc.text = desc
                p_desc.font.name = FONT_BODY
                p_desc.font.size = Pt(11)
                p_desc.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

        self._set_notes(slide, notes)

    def add_cards_slide(
        self,
        title: str,
        cards: List[Dict[str, Any]],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add slide with modern card containers."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        if not cards:
            raise ValueError(f"cards slide '{title}' needs at least one card")

        count = min(4, len(cards))
        card_top = max(CONTENT_TOP, header_bottom + 0.1)
        card_h = SLIDE_HEIGHT_INCHES - card_top - MARGIN_BOTTOM
        gap = 0.32
        card_w = (USABLE_WIDTH - (count - 1) * gap) / count

        for i in range(count):
            c = cards[i]
            c_title = str(c.get("title", f"Card {i+1}"))
            c_badge = c.get("badge")
            items = c.get("items", [])
            body_text = c.get("body", "")

            card_left = MARGIN_LEFT + i * (card_w + gap)

            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(card_left),
                Inches(card_top),
                Inches(card_w),
                Inches(card_h),
            )
            card.name = f"Content Card {i+1}"
            card.fill.solid()
            card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
            card.line.color.rgb = hex_to_rgb(self.theme["card_border"])
            card.line.width = Pt(1.5)

            tf = card.text_frame
            tf.word_wrap = True
            tf.margin_left = Inches(0.3)
            tf.margin_right = Inches(0.3)
            tf.margin_top = Inches(0.35)

            if c_badge:
                p_b = tf.paragraphs[0]
                p_b.text = str(c_badge).upper()
                p_b.font.name = FONT_HEADING
                p_b.font.size = Pt(9)
                p_b.font.bold = True
                p_b.font.color.rgb = hex_to_rgb(self.theme["accent"])
                p_t = tf.add_paragraph()
            else:
                p_t = tf.paragraphs[0]

            p_t.text = c_title
            p_t.font.name = FONT_HEADING
            p_t.font.size = Pt(18)
            p_t.font.bold = True
            p_t.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

            if body_text:
                p_body = tf.add_paragraph()
                p_body.text = str(body_text)
                p_body.font.name = FONT_BODY
                p_body.font.size = Pt(12)
                p_body.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

            for item in items:
                p_item = tf.add_paragraph()
                p_item.text = f"-  {item}"
                p_item.font.name = FONT_BODY
                p_item.font.size = Pt(12)
                p_item.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

        self._set_notes(slide, notes)

    def add_split_slide(
        self,
        title: str,
        left: Dict[str, Any],
        right: Dict[str, Any],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add side-by-side split comparison slide."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        card_top = max(CONTENT_TOP, header_bottom + 0.1)
        card_h = SLIDE_HEIGHT_INCHES - card_top - MARGIN_BOTTOM
        gap = 0.4
        card_w = (USABLE_WIDTH - gap) / 2

        sides = [
            (left, MARGIN_LEFT, self.theme["card_border"], self.theme["text_primary"], "Left Card"),
            (right, MARGIN_LEFT + card_w + gap, self.theme["accent"], self.theme["accent"], "Right Card"),
        ]

        for side_data, left_pos, border_color, accent_color, name in sides:
            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(left_pos),
                Inches(card_top),
                Inches(card_w),
                Inches(card_h),
            )
            card.name = name
            card.fill.solid()
            card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
            card.line.color.rgb = hex_to_rgb(border_color)
            card.line.width = Pt(1.5)

            tf = card.text_frame
            tf.word_wrap = True
            tf.margin_left = Inches(0.35)
            tf.margin_right = Inches(0.35)
            tf.margin_top = Inches(0.35)

            side_badge = side_data.get("badge")
            if side_badge:
                p_b = tf.paragraphs[0]
                p_b.text = str(side_badge).upper()
                p_b.font.name = FONT_HEADING
                p_b.font.size = Pt(10)
                p_b.font.bold = True
                p_b.font.color.rgb = hex_to_rgb(accent_color)
                p_t = tf.add_paragraph()
            else:
                p_t = tf.paragraphs[0]

            p_t.text = str(side_data.get("title", "Comparison Item"))
            p_t.font.name = FONT_HEADING
            p_t.font.size = Pt(20)
            p_t.font.bold = True
            p_t.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

            body = side_data.get("body")
            if body:
                p_b = tf.add_paragraph()
                p_b.text = str(body)
                p_b.font.name = FONT_BODY
                p_b.font.size = Pt(12)
                p_b.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

            for item in side_data.get("items", []):
                p_i = tf.add_paragraph()
                p_i.text = f"-  {item}"
                p_i.font.name = FONT_BODY
                p_i.font.size = Pt(12)
                p_i.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

        self._set_notes(slide, notes)

    def add_timeline_slide(
        self,
        title: str,
        steps: List[Dict[str, str]],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add horizontal roadmap or process step cards."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        if not steps:
            raise ValueError(f"timeline slide '{title}' needs at least one step")

        count = min(5, len(steps))
        card_top = max(CONTENT_TOP, header_bottom + 0.1)
        card_h = SLIDE_HEIGHT_INCHES - card_top - MARGIN_BOTTOM
        gap = 0.28
        card_w = (USABLE_WIDTH - (count - 1) * gap) / count

        for i in range(count):
            s = steps[i]
            num = str(s.get("number", s.get("num", f"0{i+1}")))
            s_title = str(s.get("title", f"Phase {i+1}"))
            desc = str(s.get("description", s.get("desc", "")))

            card_left = MARGIN_LEFT + i * (card_w + gap)

            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                Inches(card_left),
                Inches(card_top),
                Inches(card_w),
                Inches(card_h),
            )
            card.name = f"Step Card {i+1}"
            card.fill.solid()
            card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
            card.line.color.rgb = hex_to_rgb(self.theme["card_border"])
            card.line.width = Pt(1.5)

            tf = card.text_frame
            tf.word_wrap = True
            tf.margin_left = Inches(0.25)
            tf.margin_right = Inches(0.25)
            tf.margin_top = Inches(0.35)

            p_num = tf.paragraphs[0]
            p_num.text = num
            p_num.font.name = FONT_HEADING
            p_num.font.size = Pt(28)
            p_num.font.bold = True
            p_num.font.color.rgb = hex_to_rgb(self.theme["accent"])

            p_title = tf.add_paragraph()
            p_title.text = s_title
            p_title.font.name = FONT_HEADING
            p_title.font.size = Pt(16)
            p_title.font.bold = True
            p_title.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

            if desc:
                p_desc = tf.add_paragraph()
                p_desc.text = desc
                p_desc.font.name = FONT_BODY
                p_desc.font.size = Pt(11)
                p_desc.font.color.rgb = hex_to_rgb(self.theme["text_muted"])

        self._set_notes(slide, notes)

    def add_table_slide(
        self,
        title: str,
        headers: List[str],
        rows: List[List[str]],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add styled clean table slide (uses pure-white OpenXML-bordered table in anti-slop themes)."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        if not headers:
            raise ValueError(f"table slide '{title}' needs at least one header")

        tbl_top = max(CONTENT_TOP, header_bottom + 0.1)
        tbl_h = min(4.6, 0.5 + len(rows) * 0.45)

        if self.style_mode == "anti-slop":
            add_minimal_table(
                slide,
                x_pt=MARGIN_LEFT * 72.0,
                y_pt=tbl_top * 72.0,
                w_pt=USABLE_WIDTH * 72.0,
                h_pt=tbl_h * 72.0,
                headers=headers,
                rows=rows,
                font_name=self.font_body,
                header_size_pt=14.0,
                body_size_pt=12.5,
                border_hex=self.theme.get("card_border", "D9D9D9").lstrip("#"),
                border_width_pt=0.75,
                header_bg_hex="FFFFFF",
                body_bg_hex="FFFFFF",
                header_text_hex="000000",
                body_text_hex="000000",
            )
            self._set_notes(slide, notes)
            return

        num_cols = len(headers)
        num_rows = len(rows) + 1

        table_shape = slide.shapes.add_table(
            num_rows,
            num_cols,
            Inches(MARGIN_LEFT),
            Inches(tbl_top),
            Inches(USABLE_WIDTH),
            Inches(tbl_h),
        )
        table_shape.name = "Data Table"
        table = table_shape.table

        for col_idx, col_name in enumerate(headers):
            cell = table.cell(0, col_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
            tf = cell.text_frame
            tf.word_wrap = True
            tf.margin_left = Inches(0.15)
            tf.margin_right = Inches(0.15)
            p = tf.paragraphs[0]
            p.text = str(col_name)
            p.font.name = self.font_heading
            p.font.size = Pt(13)
            p.font.bold = True
            p.font.color.rgb = hex_to_rgb(self.theme["accent"])

        for row_idx, row_data in enumerate(rows):
            for col_idx in range(num_cols):
                val = str(row_data[col_idx]) if col_idx < len(row_data) else ""
                cell = table.cell(row_idx + 1, col_idx)
                cell.fill.solid()
                if row_idx % 2 == 0:
                    cell.fill.fore_color.rgb = hex_to_rgb(self.theme["bg"])
                else:
                    cell.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])

                tf = cell.text_frame
                tf.word_wrap = True
                tf.margin_left = Inches(0.15)
                tf.margin_right = Inches(0.15)
                p = tf.paragraphs[0]
                p.text = val
                p.font.name = self.font_body
                p.font.size = Pt(11)
                p.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

        self._set_notes(slide, notes)

    def add_quote_slide(
        self,
        quote: str,
        author: Optional[str] = None,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> None:
        """Add highlighted quote card container."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        if title:
            self._add_header(slide, title, subtitle, badge)

        card_w = 9.8
        card_h = 3.6
        card_left = (SLIDE_WIDTH_INCHES - card_w) / 2
        card_top = (SLIDE_HEIGHT_INCHES - card_h) / 2 + (0.3 if title else 0)

        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(card_left),
            Inches(card_top),
            Inches(card_w),
            Inches(card_h),
        )
        card.name = "Quote Card"
        card.fill.solid()
        card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
        card.line.color.rgb = hex_to_rgb(self.theme["accent"])
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.6)
        tf.margin_right = Inches(0.6)
        tf.margin_top = Inches(0.6)

        p_q = tf.paragraphs[0]
        p_q.text = f'"{quote.strip()}"'
        p_q.font.name = self.font_heading
        p_q.font.size = Pt(22)
        p_q.font.bold = True
        p_q.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

        if author:
            p_a = tf.add_paragraph()
            p_a.text = f"-- {author.strip()}"
            p_a.font.name = self.font_body
            p_a.font.size = Pt(14)
            p_a.font.bold = True
            p_a.font.color.rgb = hex_to_rgb(self.theme["accent"])

        self._set_notes(slide, notes)

    def add_content_slide(
        self,
        title: str,
        items: List[Any],
        subtitle: Optional[str] = None,
        badge: Optional[str] = None,
        notes: Optional[str] = None,
        bleed: bool = False,
        bleed_items: Optional[List[str]] = None,
        image: Optional[str] = None,
        crop_top_ratio: float = 0.0,
    ) -> None:
        """Add bullet point list (card-free natural typography or bleed backdrop in anti-slop mode)."""
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._apply_slide_background(slide)
        header_bottom = self._add_header(slide, title, subtitle, badge)

        card_top = max(CONTENT_TOP, header_bottom + 0.1)
        card_h = SLIDE_HEIGHT_INCHES - card_top - MARGIN_BOTTOM

        if self.style_mode == "anti-slop" or bleed or bleed_items or image:
            slide_w_pt = SLIDE_WIDTH_INCHES * 72.0
            slide_h_pt = SLIDE_HEIGHT_INCHES * 72.0
            top_pt = card_top * 72.0
            left_pt = MARGIN_LEFT * 72.0
            usable_w_pt = USABLE_WIDTH * 72.0

            if bleed or bleed_items:
                add_bleed_backdrop(
                    slide,
                    x_pt=left_pt,
                    y_top_pt=slide_h_pt * 0.58,
                    w_pt=usable_w_pt,
                    slide_height_pt=slide_h_pt,
                    bleed_bottom_pt=35.0,
                    fill_hex=self.theme.get("card_bg", "#FFF1A8").lstrip("#"),
                    radius=0.12,
                    send_back=False,
                )

            if image and Path(image).is_file():
                add_pic_fit(
                    slide,
                    image,
                    x_pt=left_pt + usable_w_pt * 0.54,
                    y_pt=top_pt,
                    w_pt=usable_w_pt * 0.46,
                    h_pt=(slide_h_pt * 0.62 - top_pt) if (bleed or bleed_items) else (card_h * 72.0),
                    crop_top_ratio=crop_top_ratio,
                )

            text_w_pt = usable_w_pt * 0.51 if (image and Path(image).is_file()) else usable_w_pt
            text_h_pt = (slide_h_pt * 0.55 - top_pt) if (bleed or bleed_items) else (card_h * 72.0)
            formatted_items = [
                (("bullet", x) if isinstance(x, str) else x)
                for x in items
            ]
            if formatted_items:
                add_natural_paragraphs(
                    slide,
                    x_pt=left_pt,
                    y_pt=top_pt,
                    w_pt=text_w_pt,
                    h_pt=max(80.0, text_h_pt),
                    items=formatted_items,
                    font_name=self.font_body,
                    default_size_pt=16.0,
                )
            if bleed_items:
                add_natural_paragraphs(
                    slide,
                    x_pt=left_pt + 18.0,
                    y_pt=slide_h_pt * 0.61,
                    w_pt=usable_w_pt - 36.0,
                    h_pt=slide_h_pt * 0.35,
                    items=[("bullet", b) if isinstance(b, str) else b for b in bleed_items],
                    font_name=self.font_body,
                    default_size_pt=15.5,
                )
            self._set_notes(slide, notes)
            return

        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(MARGIN_LEFT),
            Inches(card_top),
            Inches(USABLE_WIDTH),
            Inches(card_h),
        )
        card.name = "Content Card"
        card.fill.solid()
        card.fill.fore_color.rgb = hex_to_rgb(self.theme["card_bg"])
        card.line.color.rgb = hex_to_rgb(self.theme["card_border"])
        card.line.width = Pt(1.5)

        tf = card.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.4)
        tf.margin_right = Inches(0.4)
        tf.margin_top = Inches(0.4)

        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"-   {item}"
            p.font.name = self.font_body
            p.font.size = Pt(14)
            p.font.color.rgb = hex_to_rgb(self.theme["text_primary"])

        self._set_notes(slide, notes)

    def save(self, filepath: str) -> Path:
        """Save presentation to file (with automatic lock-safe fallback if open in PowerPoint)."""
        return save_pptx_safe(self.prs, filepath)


# =====================================================================
# Markdown & JSON Parser
# =====================================================================

def parse_markdown_presentation(text: str) -> Dict[str, Any]:
    """Parse slide structure from Markdown text."""
    slides_data: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {
        "theme": "academic-minimal",
        "title": "Presentation",
        "subtitle": "",
        "author": "",
        "date": "",
    }

    raw_slides = re.split(r"\n---\s*\n", text.strip())

    for idx, block in enumerate(raw_slides):
        block = block.strip()
        if not block:
            continue

        lines = block.split("\n")
        layout = None
        title = ""
        subtitle = ""
        badge = None
        notes = None
        metrics: List[Dict[str, str]] = []
        cards: List[Dict[str, Any]] = []
        steps: List[Dict[str, str]] = []
        table_headers: List[str] = []
        table_rows: List[List[str]] = []
        quote_text = ""
        quote_author = ""
        bullet_items: List[str] = []
        split_left: Dict[str, Any] = {"title": "Left", "items": []}
        split_right: Dict[str, Any] = {"title": "Right", "items": []}
        current_split_target = split_left
        in_notes = False
        notes_lines: List[str] = []
        current_card: Optional[Dict[str, Any]] = None

        for line in lines:
            line_str = line.strip()

            # Detect notes block
            if re.match(r"^(?:notes?|speaker notes?):", line_str, re.IGNORECASE):
                in_notes = True
                continue
            if in_notes:
                notes_lines.append(line)
                continue

            # Detect slide metadata
            if line_str.lower().startswith("theme:"):
                theme_val = line_str.split(":", 1)[1].strip()
                metadata["theme"] = theme_val
                continue
            if line_str.lower().startswith("author:"):
                author_val = line_str.split(":", 1)[1].strip()
                if idx == 0 or layout == "title":
                    metadata["author"] = author_val
                quote_author = author_val
                continue
            if line_str.lower().startswith("date:"):
                metadata["date"] = line_str.split(":", 1)[1].strip()
                continue
            if line_str.lower().startswith("layout:"):
                layout = line_str.split(":", 1)[1].strip().lower()
                continue
            if line_str.lower().startswith("badge:"):
                badge = line_str.split(":", 1)[1].strip()
                continue

            # Markdown Headers
            if line_str.startswith("# "):
                title = line_str[2:].strip()
                if idx == 0 and not layout:
                    layout = "title"
                continue
            elif line_str.startswith("## "):
                if not title:
                    title = line_str[3:].strip()
                else:
                    subtitle = line_str[3:].strip()
                continue
            elif line_str.startswith("### "):
                header_text = line_str[4:].strip()
                # Check for split layout
                if header_text.lower().startswith("left:"):
                    layout = "split"
                    split_left["title"] = header_text[5:].strip()
                    current_split_target = split_left
                elif header_text.lower().startswith("right:"):
                    layout = "split"
                    split_right["title"] = header_text[6:].strip()
                    current_split_target = split_right
                else:
                    current_card = {"title": header_text, "items": []}
                    cards.append(current_card)
                continue

            # Metrics syntax: - metric: 99.9% | Label | Desc
            if re.match(r"^[-*]\s*metric:\s*", line_str, re.IGNORECASE):
                parts = [p.strip() for p in line_str.split(":", 1)[1].split("|")]
                val = parts[0] if len(parts) > 0 else ""
                lbl = parts[1] if len(parts) > 1 else ""
                dsc = parts[2] if len(parts) > 2 else ""
                metrics.append({"value": val, "label": lbl, "description": dsc})
                layout = "metrics"
                continue

            # Timeline syntax: - step: 01 | Title | Desc
            if re.match(r"^[-*]\s*step:\s*", line_str, re.IGNORECASE):
                parts = [p.strip() for p in line_str.split(":", 1)[1].split("|")]
                num = parts[0] if len(parts) > 0 else ""
                stitle = parts[1] if len(parts) > 1 else ""
                sdesc = parts[2] if len(parts) > 2 else ""
                steps.append({"number": num, "title": stitle, "description": sdesc})
                layout = "timeline"
                continue

            # Table row: | a | b |
            if line_str.startswith("|") and line_str.endswith("|"):
                cells = [c.strip() for c in line_str.strip("|").split("|")]
                if all(re.match(r"^:?-+:?$", c) for c in cells):
                    continue  # Table separator row
                if not table_headers:
                    table_headers = cells
                    layout = "table"
                else:
                    table_rows.append(cells)
                continue

            # Quote: > quote
            if line_str.startswith(">"):
                q_chunk = line_str.lstrip(">").strip()
                quote_text = f"{quote_text} {q_chunk}".strip() if quote_text else q_chunk
                layout = "quote"
                continue

            # Subtitle / regular sentence under title
            if title and not subtitle and not line_str.startswith(("-", "*", "|", ">", "#")):
                subtitle = line_str
                continue

            # Bullet points
            if line_str.startswith(("-", "*")):
                item_text = line_str.lstrip("-*").strip()
                if current_card is not None:
                    current_card["items"].append(item_text)
                elif layout == "split":
                    current_split_target["items"].append(item_text)
                else:
                    bullet_items.append(item_text)
                continue

        notes = "\n".join(notes_lines).strip() if notes_lines else None

        # Infer layout if not explicitly set
        if not layout:
            if idx == 0:
                layout = "title"
            elif metrics:
                layout = "metrics"
            elif cards:
                layout = "cards"
            elif steps:
                layout = "timeline"
            elif table_headers:
                layout = "table"
            elif quote_text:
                layout = "quote"
            else:
                layout = "content"

        slide_item: Dict[str, Any] = {
            "layout": layout,
            "title": title or "Untitled",
            "subtitle": subtitle,
            "badge": badge,
            "notes": notes,
        }

        if layout == "title":
            slide_item["author"] = metadata.get("author")
            slide_item["date"] = metadata.get("date")
        elif layout == "metrics":
            slide_item["metrics"] = metrics
        elif layout == "cards":
            slide_item["cards"] = cards
        elif layout == "split":
            slide_item["left"] = split_left
            slide_item["right"] = split_right
        elif layout == "timeline":
            slide_item["steps"] = steps
        elif layout == "table":
            slide_item["headers"] = table_headers
            slide_item["rows"] = table_rows
        elif layout == "quote":
            slide_item["quote"] = quote_text
            slide_item["author"] = quote_author
        elif layout == "content":
            slide_item["items"] = bullet_items

        slides_data.append(slide_item)

    return {"theme": metadata["theme"], "slides": slides_data}


def build_presentation_from_dict(data: Dict[str, Any], output_path: str, theme_override: Optional[str] = None) -> None:
    """Build presentation from structured dictionary."""
    theme = theme_override or data.get("theme", "academic-minimal")
    builder = PresentationBuilder(theme_name=theme)

    slides = data.get("slides", [])
    if not slides:
        builder.add_title_slide(
            title=data.get("title", "New Presentation"),
            subtitle=data.get("subtitle"),
            author=data.get("author"),
            date=data.get("date"),
        )
    else:
        for s in slides:
            layout = s.get("layout", "content").lower()
            title = s.get("title", "Slide")
            subtitle = s.get("subtitle")
            badge = s.get("badge")
            notes = s.get("notes")

            if layout == "title":
                builder.add_title_slide(
                    title=title,
                    subtitle=subtitle,
                    author=s.get("author", data.get("author")),
                    date=s.get("date", data.get("date")),
                    badge=badge,
                    notes=notes,
                )
            elif layout == "section":
                builder.add_section_slide(
                    title=title,
                    subtitle=subtitle,
                    notes=notes,
                    badge=badge,
                )
            elif layout in ("metrics", "stats"):
                metrics = s.get("metrics", [])
                builder.add_metrics_slide(
                    title=title,
                    metrics=metrics,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            elif layout in ("cards", "grid"):
                cards = s.get("cards", [])
                builder.add_cards_slide(
                    title=title,
                    cards=cards,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            elif layout in ("split", "comparison"):
                left = s.get("left", {})
                right = s.get("right", {})
                builder.add_split_slide(
                    title=title,
                    left=left,
                    right=right,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            elif layout in ("timeline", "process", "roadmap"):
                steps = s.get("steps", [])
                builder.add_timeline_slide(
                    title=title,
                    steps=steps,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            elif layout == "table":
                headers = s.get("headers", [])
                rows = s.get("rows", [])
                builder.add_table_slide(
                    title=title,
                    headers=headers,
                    rows=rows,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            elif layout in ("quote", "takeaway"):
                title_val = s.get("title")
                quote_val = s.get("quote") or (title if not title_val else "Quote")
                builder.add_quote_slide(
                    quote=quote_val,
                    author=s.get("author"),
                    title=title_val,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                )
            else:  # content, bullets, list, bleed, figure, and unknown layouts
                items = s.get("items", [])
                builder.add_content_slide(
                    title=title,
                    items=items,
                    subtitle=subtitle,
                    badge=badge,
                    notes=notes,
                    bleed=bool(s.get("bleed") or layout in ("bleed", "canva-bleed", "academic-bleed")),
                    bleed_items=s.get("bleed_items"),
                    image=s.get("image"),
                    crop_top_ratio=float(s.get("crop_top_ratio", 0.0)),
                )

    builder.save(output_path)


# =====================================================================
# PPTX Reader & Inspector
# =====================================================================

def parse_slide_range(slide_spec: Optional[str], total_slides: int) -> List[int]:
    """Parse slide selection into a list of 1-based indices."""
    if not slide_spec:
        return list(range(1, total_slides + 1))

    selected = set()
    parts = slide_spec.split(",")
    for part in parts:
        part = part.strip()
        if not part:
            continue
        try:
            if ".." in part or ("-" in part and not part.startswith("-")):
                delim = ".." if ".." in part else "-"
                bounds = part.split(delim, 1)
                start = int(bounds[0].strip())
                end = int(bounds[1].strip())
                for num in range(start, end + 1):
                    if 1 <= num <= total_slides:
                        selected.add(num)
            else:
                num = int(part)
                if 1 <= num <= total_slides:
                    selected.add(num)
        except ValueError:
            continue
    return sorted(list(selected))


def extract_shapes_text(shapes) -> Tuple[str, Optional[str], List[str], List[List[str]]]:
    """Extract slide title, badge, body lines, and tables from shapes."""
    title = ""
    badge: Optional[str] = None
    lines: List[str] = []
    tables: List[List[str]] = []

    # First pass: check for named shapes
    for shape in shapes:
        if shape.has_table:
            tbl = shape.table
            t_rows = []
            for row in tbl.rows:
                row_cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                t_rows.append(row_cells)
            tables.append(t_rows)
            continue

        if not shape.has_text_frame:
            continue

        text = shape.text.strip()
        if not text:
            continue

        s_name = shape.name.lower()
        if s_name == "slide badge":
            badge = text
        elif s_name == "slide title" or s_name.startswith("title"):
            if not title:
                title = text
        elif s_name == "section card":
            tf = shape.text_frame
            paras = [p.text.strip() for p in tf.paragraphs if p.text.strip()]
            if len(paras) >= 1 and not badge:
                badge = paras[0]
            if len(paras) >= 2 and not title:
                title = paras[1]
        elif s_name in ("slide backdrop", "accent bar"):
            continue

    # Second pass: if title not found by name, inspect font size or shape hierarchy
    if not title:
        candidate_title = ""
        max_size = 0.0
        for shape in shapes:
            if not shape.has_text_frame:
                continue
            s_name = shape.name.lower()
            if s_name in ("slide backdrop", "accent bar"):
                continue
            # Check paragraph font sizes
            for p in shape.text_frame.paragraphs:
                p_text = p.text.strip()
                if not p_text:
                    continue
                size_pt = p.font.size.pt if p.font.size else 0.0
                if size_pt > max_size and len(p_text) < 120:
                    max_size = size_pt
                    candidate_title = p_text
        if candidate_title:
            title = candidate_title

    # Third pass: gather body text lines (excluding title and badge)
    for shape in shapes:
        if not shape.has_text_frame:
            continue
        text = shape.text.strip()
        if not text:
            continue
        s_name = shape.name.lower()
        if s_name in ("slide backdrop", "accent bar"):
            continue
        if text == title or (badge and text == badge):
            continue

        for line in text.split("\n"):
            cleaned = line.strip()
            if cleaned and cleaned != title and cleaned != badge:
                lines.append(cleaned)

    return title, badge, lines, tables


def inspect_presentation(pptx_path: str, as_json: bool = False) -> None:
    """Inspect presentation dimensions and slide inventory."""
    path = Path(pptx_path)
    if not path.is_file():
        sys.stderr.write(f"Error: File not found: {pptx_path}\n")
        sys.exit(1)

    try:
        prs = Presentation(io.BytesIO(path.read_bytes()))
    except Exception as e:
        sys.stderr.write(f"Error: Failed to open presentation: {e}\n")
        sys.exit(1)
    slot_audit = audit_slide_slot_capacities(prs)

    width_in = prs.slide_width.inches
    height_in = prs.slide_height.inches
    ratio = width_in / height_in if height_in else 1.777
    aspect_label = "16:9 Widescreen" if abs(ratio - 16 / 9) < 0.1 else ("4:3 Standard" if abs(ratio - 4 / 3) < 0.1 else f"Custom ({ratio:.2f})")

    slides_info = []
    for i, slide in enumerate(prs.slides, start=1):
        title, badge, _, tables = extract_shapes_text(slide.shapes)
        has_notes = slide.has_notes_slide and bool(slide.notes_slide.notes_text_frame.text.strip())
        note_words = len(slide.notes_slide.notes_text_frame.text.split()) if has_notes else 0
        display_title = f"{title} [{badge}]" if (badge and title) else (title or badge or "(Untitled)")
        slides_info.append({
            "index": i,
            "title": display_title,
            "shapes_count": len(slide.shapes),
            "tables_count": len(tables),
            "has_notes": has_notes,
            "note_words": note_words,
        })

    summary = {
        "file": str(path.resolve()),
        "size_bytes": path.stat().st_size,
        "width_inches": round(width_in, 2),
        "height_inches": round(height_in, 2),
        "aspect_ratio": aspect_label,
        "total_slides": len(prs.slides),
        "overflow_count": slot_audit["overflow_count"],
        "slot_capacities": slot_audit["slot_capacities"],
        "slides": slides_info,
    }

    if as_json:
        print(json.dumps(summary, indent=2))
        return

    print(f"Presentation: {path.name}")
    print(f"Dimensions:   {summary['width_inches']} x {summary['height_inches']} in ({aspect_label})")
    print(f"Total Slides: {summary['total_slides']}")
    print("-" * 70)
    print(f"{'#':<4} {'Title':<40} {'Shapes':<8} {'Tables':<8} {'Notes'}")
    print("-" * 70)
    for s in slides_info:
        notes_str = f"Yes ({s['note_words']}w)" if s["has_notes"] else "No"
        title_cut = s["title"][:38] + ".." if len(s["title"]) > 40 else s["title"]
        print(f"{s['index']:<4} {title_cut:<40} {s['shapes_count']:<8} {s['tables_count']:<8} {notes_str}")


def read_presentation(
    pptx_path: str,
    output_format: str = "markdown",
    slide_spec: Optional[str] = None,
    max_slides: int = 20,
    no_notes: bool = False,
    out_file: Optional[str] = None,
) -> None:
    """Extract slides content and notes to Markdown or JSON."""
    path = Path(pptx_path)
    if not path.is_file():
        sys.stderr.write(f"Error: File not found: {pptx_path}\n")
        sys.exit(1)

    try:
        prs = Presentation(str(path))
    except Exception as e:
        sys.stderr.write(f"Error: Failed to open presentation: {e}\n")
        sys.exit(1)

    total_slides = len(prs.slides)
    selected_indices = parse_slide_range(slide_spec, total_slides)

    # Apply token guard
    if len(selected_indices) > max_slides:
        selected_indices = selected_indices[:max_slides]

    extracted_slides = []
    for idx in selected_indices:
        slide = prs.slides[idx - 1]
        title, badge, text_lines, tables = extract_shapes_text(slide.shapes)
        display_title = f"{title} [{badge}]" if (badge and title) else (title or badge or f"Slide {idx}")

        notes_text = ""
        if not no_notes and slide.has_notes_slide:
            notes_text = slide.notes_slide.notes_text_frame.text.strip()

        extracted_slides.append({
            "slide_index": idx,
            "title": display_title,
            "badge": badge,
            "text": text_lines,
            "tables": tables,
            "notes": notes_text,
        })

    if output_format == "json":
        res_text = json.dumps({"file": str(path.name), "slides": extracted_slides}, indent=2)
    else:
        doc_lines = [f"# Presentation: {path.name}", ""]
        for s in extracted_slides:
            doc_lines.append(f"## Slide {s['slide_index']}: {s['title']}")
            doc_lines.append("")
            for line in s["text"]:
                if re.match(r"^[-*]\s+", line):
                    doc_lines.append(f"- {re.sub(r'^[-*]\s+', '', line)}")
                else:
                    doc_lines.append(f"- {line}")
            if s["text"]:
                doc_lines.append("")

            for table in s["tables"]:
                if not table:
                    continue
                header = table[0]
                doc_lines.append("| " + " | ".join(header) + " |")
                doc_lines.append("| " + " | ".join(["---"] * len(header)) + " |")
                for row in table[1:]:
                    padded_row = row + [""] * (len(header) - len(row))
                    doc_lines.append("| " + " | ".join(padded_row[:len(header)]) + " |")
                doc_lines.append("")

            if s["notes"]:
                doc_lines.append("### Speaker Notes:")
                doc_lines.append(s["notes"])
                doc_lines.append("")

            doc_lines.append("---")
            doc_lines.append("")
        res_text = "\n".join(doc_lines)

    if out_file:
        out_path = Path(out_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(res_text, encoding="utf-8")
        print(f"Extracted content saved to: {out_file}")
    else:
        print(res_text)


# =====================================================================
# CLI Entrypoint
# =====================================================================

def main() -> None:
    """Execute PowerPoint tool commands."""
    parser = argparse.ArgumentParser(
        prog="pptx_tool",
        description="Inspect, read, and build modern 16:9 widescreen PowerPoint presentations.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommand: info
    p_info = subparsers.add_parser("info", help="Inspect presentation structure and slide metadata.")
    p_info.add_argument("pptx", help="Path to PowerPoint .pptx file.")
    p_info.add_argument("--json", action="store_true", help="Output summary in JSON format.")

    # Subcommand: inspect-deep
    p_deep = subparsers.add_parser("inspect-deep", help="Deep-inspect comments, grouped shapes, AlternateContent equations, shape geometry, and ppt/media/* sheet.")
    p_deep.add_argument("pptx", help="Path to PowerPoint .pptx file.")
    p_deep.add_argument("--media-sheet", help="Optional output PNG path for labeled ppt/media/* contact sheet.")
    p_deep.add_argument("--json", action="store_true", help="Output full report as JSON.")

    # Subcommand: read
    p_read = subparsers.add_parser("read", help="Read slide text and speaker notes into Markdown or JSON.")
    p_read.add_argument("pptx", help="Path to PowerPoint .pptx file.")
    p_read.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    p_read.add_argument("--slides", help="Slide selection (e.g. '1..5' or '1,3,7').")
    p_read.add_argument("--max-slides", type=int, default=20, help="Maximum slides to extract (token guard).")
    p_read.add_argument("--no-notes", action="store_true", help="Omit speaker notes.")
    p_read.add_argument("--out", help="Save extracted output to specified file.")

    # Subcommand: create
    p_create = subparsers.add_parser("create", help="Create modern widescreen presentation.")
    p_create.add_argument("output", help="Path to destination .pptx file.")
    p_create.add_argument("--from-json", help="Path to JSON presentation specification.")
    p_create.add_argument("--from-md", help="Path to Markdown presentation document.")
    p_create.add_argument("--template", help="Optional template ID from templates/registry.json or path to .pptx template.")
    p_create.add_argument("--theme", choices=list(THEMES.keys()), help="Color theme name.")
    p_create.add_argument("--title", help="Presentation title (for quick generation).")
    p_create.add_argument("--subtitle", help="Presentation subtitle.")
    p_create.add_argument("--author", help="Author name or organization.")
    p_create.add_argument("--date", help="Presentation date.")

    # Subcommand: templates (Curated Academic & Research Template Library)
    p_tpl = subparsers.add_parser("templates", help="List, inspect, or visually preview curated academic & research .pptx templates.")
    p_tpl.add_argument("action", nargs="?", default="list", choices=["list", "info", "gallery"], help="Action: 'list', 'info', or 'gallery' (PNG contact sheet).")
    p_tpl.add_argument("template_id", nargs="?", help="Template ID (e.g. 'hcmut-minimal-canva', 'kit-research-slide-library').")
    p_tpl.add_argument("--json", action="store_true", help="Output in JSON format.")

    # Subcommand: components (Slide-Element Component Library & Native Grafting)
    p_comp = subparsers.add_parser("components", help="Browse, preview (Vision PNG gallery), add, or graft native slide components.")
    p_comp.add_argument("action", nargs="?", default="list", choices=["list", "gallery", "add", "graft"], help="Action: list, gallery, add, or graft.")
    p_comp.add_argument("target", nargs="?", help="Source .pptx (for 'add') or target .pptx (for 'graft').")
    p_comp.add_argument("--category", help="Filter or assign component category (process_flow, comparison_grid, table, chart_data, figure_split, agenda_section, cover, narrative_closing).")
    p_comp.add_argument("--component", help="Component ID to graft (e.g. 'kit-research-slide-library:process_3_step').")
    p_comp.add_argument("--out", help="Optional destination .pptx path for 'graft' (defaults to in-place on target).")
    p_comp.add_argument("--slides", help="1-based slide selection for 'add' (e.g. '1,3,5' or '2..6').")
    p_comp.add_argument("--id", dest="prefix", help="Custom prefix/slug for 'add'.")
    p_comp.add_argument("--font", help="Optional font family to harmonize onto grafted slide (e.g. 'Arial').")
    p_comp.add_argument("--json", action="store_true", help="Output in JSON format.")

    # Subcommand: build-from-template (Native Template Cloning)
    p_bft = subparsers.add_parser(
        "build-from-template",
        aliases=["clone-template"],
        help="Clone and populate archetype slides directly from a curated .pptx template.",
    )
    p_bft.add_argument("output", help="Path to destination .pptx file.")
    p_bft.add_argument("--template", default="hcmut-minimal-canva", help="Template ID or .pptx path (default: hcmut-minimal-canva).")
    p_bft.add_argument("--from-json", help="Path to JSON slide specification.")
    p_bft.add_argument("--from-md", help="Path to Markdown slide specification.")

    # Subcommand: render (One-command PPTX -> PDF -> PNG vision pipeline)
    p_render = subparsers.add_parser("render", help="Export .pptx to .pdf via COM and rasterize slides to .png.")
    p_render.add_argument("pptx", help="Path to source .pptx file.")
    p_render.add_argument("--pdf", help="Optional destination .pdf path.")
    p_render.add_argument("--out-dir", help="Directory for output .png slide images.")
    p_render.add_argument("--dpi", type=int, default=150, help="Rasterization DPI (default: 150).")
    p_render.add_argument("--slides", help="Optional 1-based slide selection (e.g. '1..5' or '1,4,12').")
    p_render.add_argument("--json", action="store_true", help="Output result metadata as JSON.")

    # Subcommand: font-sync (Windows Registry + GDI32 + Matplotlib Google Font installer)
    p_fonts = subparsers.add_parser("font-sync", help="Ensure required Google Fonts are installed in Windows and Matplotlib.")
    p_fonts.add_argument("--fonts", help="Comma-separated font family names (e.g. 'Cabin,Calistoga,Be Vietnam Pro').")
    p_fonts.add_argument("--from-file", help="Extract required font families from a reference .pdf or .pptx file.")
    p_fonts.add_argument("--json", action="store_true", help="Output sync report as JSON.")

    # Subcommand: template-audit (Style DNA extractor for reference .pdf or .pptx)
    p_audit = subparsers.add_parser("template-audit", help="Extract Style DNA (dimensions, fonts, hex colors, backdrops, images) from .pdf or .pptx.")
    p_audit.add_argument("file", help="Path to reference .pdf or .pptx file.")
    p_audit.add_argument("--extract-images", help="Optional directory to save extracted embedded images.")
    p_audit.add_argument("--max-pages", type=int, default=50, help="Max pages/slides to scan (default: 50).")
    p_audit.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format (default: markdown).")
    p_audit.add_argument("--out", help="Optional file path to save the DNA report.")

    # Subcommand: pandoc (Delegate to local Pandoc --reference-doc with template registry resolution)
    p_pandoc = subparsers.add_parser("pandoc", help="Build .pptx from Markdown via local Pandoc CLI (--reference-doc=<template>).")
    p_pandoc.add_argument("input_md", help="Path to source Markdown file.")
    p_pandoc.add_argument("output", help="Path to destination .pptx file.")
    p_pandoc.add_argument("--template", default="pku-hcmut-editorial", help="Template ID from registry or .pptx path for --reference-doc.")
    p_pandoc.add_argument("--slide-level", type=int, default=2, help="Heading level that starts a new slide (default: 2).")

    # Subcommand: validate (Delegate to local OfficeCLI OpenXML schema validator)
    p_val = subparsers.add_parser("validate", help="Validate .pptx against OpenXML schema using OfficeCLI.")
    p_val.add_argument("pptx", help="Path to .pptx file to validate.")

    args = parser.parse_args()

    if args.command == "info":
        inspect_presentation(args.pptx, as_json=args.json)

    elif args.command == "inspect-deep":
        rep = inspect_deck_deep(args.pptx, media_sheet_out=args.media_sheet)
        if args.json:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        else:
            print(f"Deep Inspect: {rep['pptx']} ({rep['total_slides']} slides)")
            print(f"Comments: {rep['total_comments']} | AlternateContent: {rep['total_alternate_content']} | Groups: {rep['total_group_shapes']}")
            if rep["media_sheet_png"]:
                print(f"Media Sheet PNG: {rep['media_sheet_png']}")
            for s in rep["slides"]:
                if s["comments"] or s.get("notes") or s["alternate_content_count"] or s["media"]:
                    print(f"  S{s['slide']:02d}: shapes={s['shape_count']}, groups={s['group_shape_count']}, alt={s['alternate_content_count']}, comments={len(s['comments'])}, notes={len(s.get('notes', ''))}c, media={s['media']}")

    elif args.command == "read":
        read_presentation(
            pptx_path=args.pptx,
            output_format=args.format,
            slide_spec=args.slides,
            max_slides=args.max_slides,
            no_notes=args.no_notes,
            out_file=args.out,
        )

    elif args.command == "templates":
        reg = get_templates_registry()
        if args.action == "gallery":
            gal = generate_templates_gallery()
            if args.json:
                print(json.dumps(gal, indent=2, ensure_ascii=False))
            else:
                print(f"Master Template Gallery PNG: {gal['gallery_png']}")
                print("Per-template Montage PNGs:")
                for tid, mp in gal["montages"].items():
                    print(f"  - {tid:<32} -> {mp}")
        elif args.action == "info" and args.template_id:
            _, meta = resolve_template_path(args.template_id)
            if not meta:
                sys.stderr.write(f"Error: No metadata found for template '{args.template_id}'.\n")
                sys.exit(1)
            if args.json:
                print(json.dumps(meta, indent=2, ensure_ascii=False))
            else:
                print(f"Template ID:  {meta['id']}")
                print(f"Name:         {meta['name']}")
                print(f"File:         {meta['path']}")
                print(f"Montage PNG:  {meta.get('preview_montage', 'N/A')}")
                print(f"Origin:       {meta.get('origin', 'N/A')}")
                dims = meta.get("dimensions", {})
                print(f"Canvas Size:  {dims.get('width_pt')} x {dims.get('height_pt')} pt ({dims.get('width_inches')} x {dims.get('height_inches')} in)")
                print(f"Fonts:        {', '.join(meta.get('fonts', []))}")
                print("Archetypes:")
                for k, v in meta.get("archetypes", {}).items():
                    print(f"  - {k:<26} (Slide {v})")
        else:
            if args.json:
                print(json.dumps(reg, indent=2, ensure_ascii=False))
            else:
                print("Curated Academic & Research PowerPoint Templates:")
                print("-" * 95)
                print(f"{'#':<3} {'Template ID':<28} {'Slides':<8} {'Fonts':<22} {'Name'}")
                print("-" * 95)
                for idx, t in enumerate(reg.get("templates", []), start=1):
                    fonts_s = ", ".join(t.get("fonts", [])[:2])[:20]
                    print(f"{idx:<3} {t['id']:<28} {t.get('total_slides', 0):<8} {fonts_s:<22} {t['name']}")

    elif args.command == "components":
        if args.action == "list":
            idx = build_components_index(save=True)
            comps = idx["components"]
            if args.category:
                comps = [c for c in comps if c["category"] == args.category]
            if args.json:
                print(json.dumps({"categories": idx["categories"], "components": comps}, indent=2, ensure_ascii=False))
            else:
                print(f"Native Slide Components ({len(comps)} matched; categories: {idx['categories']}):")
                print("-" * 100)
                for c in comps:
                    print(f"  [{c['category']:<16}] {c['id']:<48} (Slide {c['slide_num']})")
        elif args.action == "gallery":
            gal = generate_components_gallery(category=args.category)
            if args.json:
                print(json.dumps(gal, indent=2, ensure_ascii=False))
            else:
                print("Component Gallery PNGs (inspect with Vision read_file):")
                for cat, gpath in gal["galleries"].items():
                    print(f"  - {cat:<18} -> {gpath}")
        elif args.action == "add":
            if not args.target or not args.category:
                sys.stderr.write("Error: 'components add' requires <source.pptx> and --category <cat>.\n")
                sys.exit(1)
            src_tmp = Presentation(str(Path(args.target)))
            sel = parse_slide_range(args.slides, len(src_tmp.slides)) if args.slides else None
            res = register_custom_components(
                source_pptx=args.target,
                category=args.category,
                slides=sel,
                prefix=args.prefix,
                render_fn=export_and_render_pptx,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"Registered {res['registered_count']} component(s) -> gallery: {res['gallery_png']}")
        elif args.action == "graft":
            if not args.target or not args.component:
                sys.stderr.write("Error: 'components graft' requires <target.pptx> and --component <id>.\n")
                sys.exit(1)
            res = graft_component_slide(
                target_pptx=args.target,
                component_id=args.component,
                output_pptx=args.out,
                font_family=args.font,
            )
            print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"Grafted '{res['component_id']}' as Slide {res['grafted_slide_index']} into {res['output_pptx']} ({res['copied_shapes']} shapes, {res['remapped_rels']} rels)")

    elif args.command in ("build-from-template", "clone-template"):
        if args.from_json:
            json_path = Path(args.from_json)
            if not json_path.is_file():
                sys.stderr.write(f"Error: JSON file not found: {args.from_json}\n")
                sys.exit(1)
            data = json.loads(json_path.read_text(encoding="utf-8"))
        elif args.from_md:
            md_path = Path(args.from_md)
            if not md_path.is_file():
                sys.stderr.write(f"Error: Markdown file not found: {args.from_md}\n")
                sys.exit(1)
            data = parse_markdown_presentation(md_path.read_text(encoding="utf-8"))
        else:
            sys.stderr.write("Error: Specify --from-json or --from-md for build-from-template.\n")
            sys.exit(1)
        saved = build_deck_from_template(args.template, data, args.output)
        print(f"Cloned presentation from template '{args.template}': {saved}")

    elif args.command == "render":
        src_path = Path(args.pptx)
        if not src_path.is_file():
            sys.stderr.write(f"Error: PPTX file not found: {args.pptx}\n")
            sys.exit(1)
        prs_tmp = Presentation(str(src_path))
        selected = parse_slide_range(args.slides, len(prs_tmp.slides)) if args.slides else None
        res = export_and_render_pptx(
            pptx_path=src_path,
            pdf_path=args.pdf,
            png_dir=args.out_dir,
            dpi=args.dpi,
            slides=selected,
        )
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"Exported PDF:   {res['pdf']}")
            print(f"Rendered PNGs:  {res['rendered_count']} slides at {res['dpi']} DPI -> {res['png_dir']}")

    elif args.command == "font-sync":
        families: List[str] = []
        if args.fonts:
            families.extend([f.strip() for f in args.fonts.split(",") if f.strip()])
        if args.from_file:
            families.extend(extract_fonts_from_file(args.from_file))
        if not families:
            families = ["Cabin", "Calistoga", "Be Vietnam Pro"]
        report = ensure_google_fonts(families)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(f"Already installed: {', '.join(report['already_installed']) or 'None'}")
            print(f"Downloaded & reg:  {', '.join(report['downloaded']) or 'None'}")
            if report["failed"]:
                print(f"Failed/Unknown:    {', '.join(report['failed'])}")
            print(f"Total TTF files:   {len(report['ttf_paths'])}")

    elif args.command == "template-audit":
        dna = audit_template_dna(args.file, extract_images_dir=args.extract_images, max_pages=args.max_pages)
        out_str = json.dumps(dna, indent=2, ensure_ascii=False) if args.format == "json" else format_template_dna_markdown(dna)
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(out_str, encoding="utf-8")
            print(f"Saved Style DNA report to: {args.out}")
        else:
            print(out_str)

    elif args.command == "pandoc":
        import shutil
        import subprocess
        md_p = Path(args.input_md)
        if not md_p.is_file():
            sys.stderr.write(f"Error: Markdown file not found: {args.input_md}\n")
            sys.exit(1)
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        pandoc_bin = shutil.which("pandoc") or r"~/AppData\Local\Pandoc\pandoc.EXE"
        cmd = [
            pandoc_bin,
            str(md_p),
            "-f",
            "markdown-yaml_metadata_block",
            "-t",
            "pptx",
            f"--slide-level={args.slide_level}",
            "-o",
            str(out_p),
        ]
        if args.template:
            tpl_path, _ = resolve_template_path(args.template)
            cmd.append(f"--reference-doc={tpl_path}")
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if res.returncode != 0:
            sys.stderr.write(f"Error running pandoc: {res.stderr}\n")
            sys.exit(res.returncode)
        print(f"Created presentation via Pandoc (--reference-doc={args.template}): {out_p}")

    elif args.command == "validate":
        import shutil
        import subprocess
        pptx_p = Path(args.pptx)
        if not pptx_p.is_file():
            sys.stderr.write(f"Error: PPTX file not found: {args.pptx}\n")
            sys.exit(1)
        officecli_bin = (
            shutil.which("officecli")
            or r"~/AppData\Local\Programs\Python\Python312\Scripts\officecli.exe"
        )
        res = subprocess.run(
            [officecli_bin, "validate", str(pptx_p)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        subprocess.run([officecli_bin, "close", str(pptx_p)], capture_output=True)
        sys.stdout.write(res.stdout)
        if res.stderr:
            sys.stderr.write(res.stderr)
        error_count = 1 if res.returncode != 0 else 0
        for opc_err in validate_pptx_opc_package(pptx_p):
            sys.stderr.write(f"{opc_err}\n")
            error_count += 1
        try:
            prs_v = Presentation(io.BytesIO(pptx_p.read_bytes()))
            slot_report = audit_slide_slot_capacities(prs_v)
            for ov in slot_report["overflows"]:
                sys.stderr.write(
                    f"[ERROR][Slot-Overflow] Slide {ov['slide']} shape {ov['shape_name']!r}: "
                    f"estimated {ov['estimated_lines']} lines > max {ov['max_lines']} lines at {ov['font_pt']}pt.\n"
                )
                error_count += 1
            for s_idx, sld in enumerate(prs_v.slides, start=1):
                bordered_cards = 0
                for shp in sld.shapes:
                    if getattr(shp, 'has_text_frame', False):
                        t_str = shp.text_frame.text or ''
                        if '—' in t_str:
                            sys.stderr.write(f'[WARN][Anti-Slop] Slide {s_idx}: Em dash (—) detected in shape {shp.name!r}.\n')
                        st = t_str.strip()
                        fill_type = getattr(getattr(shp, 'fill', None), 'type', None)
                        line_fill_type = getattr(getattr(getattr(shp, 'line', None), 'fill', None), 'type', None)
                        is_pill_shape = False
                        try:
                            if getattr(shp, 'shape_type', None) == 1:  # AUTO_SHAPE
                                is_pill_shape = getattr(shp, 'auto_shape_type', None) == MSO_SHAPE.ROUNDED_RECTANGLE
                        except Exception:
                            is_pill_shape = False
                        has_pill_chrome = (
                            fill_type not in (None, MSO_FILL.BACKGROUND)
                            or line_fill_type not in (None, MSO_FILL.BACKGROUND)
                            or is_pill_shape
                        )
                        if has_pill_chrome and 0 < len(st) <= 20 and st.isupper() and getattr(shp, 'height', 0) < Pt(28) and getattr(shp, 'top', 0) < Inches(1.2):
                            sys.stderr.write(f'[WARN][Anti-Slop] Slide {s_idx}: Eyebrow pill badge {st!r} detected above title.\n')
                    is_rounded_rect = False
                    try:
                        is_rounded_rect = (
                            getattr(shp, 'shape_type', None) == 1
                            and getattr(shp, 'auto_shape_type', None) == MSO_SHAPE.ROUNDED_RECTANGLE
                        )
                    except Exception:
                        is_rounded_rect = False
                    if is_rounded_rect or 'Card' in getattr(shp, 'name', ''):
                        bordered_cards += 1
                if bordered_cards >= 4:
                    sys.stderr.write(f'[WARN][Anti-Slop] Slide {s_idx}: Bento-grid micro-cards ({bordered_cards} card shapes) detected.\n')
            for layout_warn in validate_layout_warnings(prs_v):
                sys.stderr.write(f"{layout_warn}\n")
        except Exception as exc:
            sys.stderr.write(f"[ERROR][Validate] {exc}\n")
            error_count += 1
        sys.exit(1 if error_count > 0 else 0)

    elif args.command == "create":
        if args.from_json:
            json_path = Path(args.from_json)
            if not json_path.is_file():
                sys.stderr.write(f"Error: JSON file not found: {args.from_json}\n")
                sys.exit(1)
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            tpl_id = args.template or data.get("template")
            if tpl_id:
                saved = build_deck_from_template(tpl_id, data, args.output)
                print(f"Created presentation from template '{tpl_id}': {saved}")
            else:
                build_presentation_from_dict(data, args.output, theme_override=args.theme)
                print(f"Created presentation from JSON: {args.output}")

        elif args.from_md:
            md_path = Path(args.from_md)
            if not md_path.is_file():
                sys.stderr.write(f"Error: Markdown file not found: {args.from_md}\n")
                sys.exit(1)
            with open(md_path, "r", encoding="utf-8") as f:
                md_text = f.read()
            data = parse_markdown_presentation(md_text)
            if args.template:
                saved = build_deck_from_template(args.template, data, args.output)
                print(f"Created presentation from template '{args.template}': {saved}")
            else:
                build_presentation_from_dict(data, args.output, theme_override=args.theme)
                print(f"Created presentation from Markdown: {args.output}")

        elif args.title:
            data = {
                "theme": args.theme or "academic-minimal",
                "slides": [
                    {
                        "layout": "title",
                        "title": args.title,
                        "subtitle": args.subtitle,
                        "author": args.author,
                        "date": args.date,
                    }
                ],
            }
            if args.template:
                saved = build_deck_from_template(args.template, data, args.output)
                print(f"Created quick presentation from template '{args.template}': {saved}")
            else:
                build_presentation_from_dict(data, args.output, theme_override=args.theme)
                print(f"Created quick title presentation: {args.output}")
        else:
            sys.stderr.write("Error: Specify --from-json, --from-md, or --title to create presentation.\n")
            sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)
