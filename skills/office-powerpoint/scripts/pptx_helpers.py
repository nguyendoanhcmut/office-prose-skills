#!/usr/bin/env python3
"""Reusable PowerPoint & Academic Presentation Helpers (pptx_helpers.py).

Provides production-grade primitives for:
1. Anti-AI-slop academic/editorial layouts (borderless bleed backdrops, Z-order control,
   pure-white OpenXML-bordered tables, card-free natural typography hierarchy).
2. Aspect-ratio-preserving image placement (`add_pic_fit`) with automatic top/bottom/side
   banner cropping to avoid duplicate slide titles.
3. Windows + Matplotlib Google Font synchronization (`ensure_google_fonts`, `extract_fonts_from_file`)
   to prevent silent fallback to Calibri or DejaVu Sans.
4. Lock-safe `.pptx` saving (`save_pptx_safe`) when files are open in PowerPoint.
5. One-command `.pptx -> .pdf -> .png` vision rendering pipeline (`export_and_render_pptx`)
   using Windows PowerPoint COM (`win32com` / `comtypes` / PowerShell fallback) + `pymupdf`.
6. Reference `.pdf` & `.pptx` Style DNA extraction (`audit_template_dna`).
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

try:
    import pptx
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.oxml.xmlchemy import OxmlElement
    from pptx.util import Inches, Pt
except ImportError as exc:
    raise ImportError("python-pptx is required. Run: python -m pip install python-pptx") from exc


# =====================================================================
# 1. Color & Unit Conversion Utilities
# =====================================================================

def hex_to_rgb(hex_code: str) -> RGBColor:
    """Convert a 3-digit or 6-digit hex color string (with or without '#') to RGBColor."""
    clean = (hex_code or "000000").strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    if len(clean) != 6:
        clean = "000000"
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    return RGBColor(r, g, b)


def rgb_int_to_hex(color_int: int) -> str:
    """Convert a 24-bit integer color (from PyMuPDF span['color']) to '#RRGGBB'."""
    r = (color_int >> 16) & 255
    g = (color_int >> 8) & 255
    b = color_int & 255
    return f"#{r:02X}{g:02X}{b:02X}"


def rgb_float_to_hex(rgb_tuple: Optional[Sequence[float]]) -> Optional[str]:
    """Convert a normalized (0.0-1.0) RGB float tuple (from PyMuPDF drawing fill/color) to '#RRGGBB'."""
    if not rgb_tuple or len(rgb_tuple) < 3:
        return None
    r = max(0, min(255, int(round(rgb_tuple[0] * 255))))
    g = max(0, min(255, int(round(rgb_tuple[1] * 255))))
    b = max(0, min(255, int(round(rgb_tuple[2] * 255))))
    return f"#{r:02X}{g:02X}{b:02X}"


# =====================================================================
# 2. Google Font Synchronization (Windows Registry + GDI32 + Matplotlib)
# =====================================================================

KNOWN_GOOGLE_FONTS: Dict[str, List[Tuple[str, str, str]]] = {
    "cabin": [
        ("Cabin-Regular.ttf", "Cabin Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/cabin/Cabin%5Bwdth,wght%5D.ttf"),
        ("Cabin-Italic.ttf", "Cabin Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/cabin/Cabin-Italic%5Bwdth,wght%5D.ttf"),
    ],
    "calistoga": [
        ("Calistoga-Regular.ttf", "Calistoga Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/calistoga/Calistoga-Regular.ttf"),
    ],
    "be vietnam pro": [
        ("BeVietnamPro-Regular.ttf", "Be Vietnam Pro Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Regular.ttf"),
        ("BeVietnamPro-Bold.ttf", "Be Vietnam Pro Bold (TrueType)", "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf"),
        ("BeVietnamPro-Italic.ttf", "Be Vietnam Pro Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Italic.ttf"),
    ],
    "inter": [
        ("Inter-Regular.ttf", "Inter Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf"),
        ("Inter-Italic.ttf", "Inter Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/inter/Inter-Italic%5Bopsz,wght%5D.ttf"),
    ],
    "source sans 3": [
        ("SourceSans3-Regular.ttf", "Source Sans 3 Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/sourcesans3/SourceSans3%5Bwght%5D.ttf"),
        ("SourceSans3-Italic.ttf", "Source Sans 3 Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/sourcesans3/SourceSans3-Italic%5Bwght%5D.ttf"),
    ],
    "space grotesk": [
        ("SpaceGrotesk-Regular.ttf", "Space Grotesk Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf"),
    ],
    "plus jakarta sans": [
        ("PlusJakartaSans-Regular.ttf", "Plus Jakarta Sans Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf"),
        ("PlusJakartaSans-Italic.ttf", "Plus Jakarta Sans Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/plusjakartasans/PlusJakartaSans-Italic%5Bwght%5D.ttf"),
    ],
    "playfair display": [
        ("PlayfairDisplay-Regular.ttf", "Playfair Display Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf"),
        ("PlayfairDisplay-Italic.ttf", "Playfair Display Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf"),
    ],
    "merriweather": [
        ("Merriweather-Regular.ttf", "Merriweather Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/merriweather/Merriweather-Regular.ttf"),
        ("Merriweather-Bold.ttf", "Merriweather Bold (TrueType)", "https://github.com/google/fonts/raw/main/ofl/merriweather/Merriweather-Bold.ttf"),
    ],
    "montserrat": [
        ("Montserrat-Regular.ttf", "Montserrat Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"),
        ("Montserrat-Italic.ttf", "Montserrat Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat-Italic%5Bwght%5D.ttf"),
    ],
    "lora": [
        ("Lora-Regular.ttf", "Lora Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/lora/Lora%5Bwght%5D.ttf"),
        ("Lora-Italic.ttf", "Lora Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/lora/Lora-Italic%5Bwght%5D.ttf"),
    ],
    "roboto": [
        ("Roboto-Regular.ttf", "Roboto Regular (TrueType)", "https://github.com/google/fonts/raw/main/ofl/roboto/Roboto%5Bwdth,wght%5D.ttf"),
        ("Roboto-Italic.ttf", "Roboto Italic (TrueType)", "https://github.com/google/fonts/raw/main/ofl/roboto/Roboto-Italic%5Bwdth,wght%5D.ttf"),
    ],
}

# Standard Windows built-in fonts that never require downloading
SYSTEM_BUILTIN_FONTS = {
    "arial", "calibri", "times new roman", "segoe ui", "consolas", "tahoma",
    "verdana", "georgia", "trebuchet ms", "cambria", "candara", "corbel",
    "franklin gothic", "garamond", "impact", "lucida sans", "palatino linotype",
    "bahnschrift", "aptos", "century gothic", "comic sans ms", "courier new",
    "symbol", "wingdings",
}


def normalize_font_family(raw_name: str) -> str:
    """Clean PDF/PPTX font names (e.g., 'BCDFEE+Cabin-BoldItalic' -> 'Cabin')."""
    if not raw_name:
        return ""
    name = raw_name.strip()
    # Strip 6-letter PDF subset prefix like 'ABCDEF+'
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    # Strip style suffixes after hyphen or comma
    name = re.split(r"[-,]", name)[0].strip()
    # Add space between CamelCase for common Google fonts if needed (e.g., BeVietnamPro -> Be Vietnam Pro)
    camel_map = {
        "bevietnampro": "Be Vietnam Pro",
        "sourcesans3": "Source Sans 3",
        "sourcesanspro": "Source Sans 3",
        "spacegrotesk": "Space Grotesk",
        "plusjakartasans": "Plus Jakarta Sans",
        "playfairdisplay": "Playfair Display",
        "timesnewroman": "Times New Roman",
        "segoeui": "Segoe UI",
    }
    lower_compact = re.sub(r"\s+", "", name.lower())
    if lower_compact in camel_map:
        return camel_map[lower_compact]
    return name


def resolve_font_stack(css_or_font: str) -> str:
    """Resolve a CSS font-family stack or generic family to an installed PowerPoint-safe face."""
    generic_map = {
        "system-ui": ["Calibri", "Segoe UI", "Arial"],
        "-apple-system": ["Calibri", "Segoe UI", "Arial"],
        "blinkmacsystemfont": ["Calibri", "Segoe UI", "Arial"],
        "sans-serif": ["Calibri", "Arial", "Segoe UI"],
        "ui-sans-serif": ["Calibri", "Segoe UI", "Arial"],
        "inter": ["Inter", "Calibri", "Arial"],
        "sf pro": ["Calibri", "Segoe UI", "Arial"],
        "sf pro display": ["Calibri", "Segoe UI", "Arial"],
        "serif": ["Georgia", "Cambria", "Times New Roman"],
        "ui-serif": ["Georgia", "Cambria", "Times New Roman"],
        "monospace": ["Consolas", "Courier New"],
        "ui-monospace": ["Consolas", "Courier New"],
    }
    tokens = [t.strip().strip("'\"") for t in (css_or_font or "").split(",") if t.strip()]
    candidates: List[str] = []
    for tok in tokens:
        raw_low = tok.lower()
        if raw_low in generic_map:
            candidates.extend(generic_map[raw_low])
            continue
        norm = normalize_font_family(tok)
        if norm and norm.lower() in generic_map:
            candidates.extend(generic_map[norm.lower()])
            continue
        if norm:
            candidates.append(norm)
        if tok and tok != norm:
            candidates.append(tok)
    for cand in candidates:
        if cand.lower() in SYSTEM_BUILTIN_FONTS or is_font_installed_windows(cand):
            return cand
    return "Calibri"


def get_windows_user_fonts_dir() -> Path:
    """Return the per-user Windows Fonts folder (`%LOCALAPPDATA%\\Microsoft\\Windows\\Fonts`)."""
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    font_dir = Path(local_app_data) / "Microsoft" / "Windows" / "Fonts"
    font_dir.mkdir(parents=True, exist_ok=True)
    return font_dir


def is_font_installed_windows(family_name: str) -> List[Path]:
    """Return list of installed .ttf/.otf paths matching `family_name` in Windows or User Fonts."""
    norm = normalize_font_family(family_name)
    if not norm:
        return []
    slug = re.sub(r"[^a-z0-9]", "", norm.lower())
    search_dirs = [
        get_windows_user_fonts_dir(),
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    ]
    matches: List[Path] = []
    for d in search_dirs:
        if not d.exists():
            continue
        for p in d.iterdir():
            if p.suffix.lower() in (".ttf", ".otf", ".ttc"):
                stem_slug = re.sub(r"[^a-z0-9]", "", p.stem.lower())
                if stem_slug.startswith(slug):
                    matches.append(p)
    return matches


def _fetch_google_font_ttf_urls_from_css(family_name: str) -> List[Tuple[str, str, str]]:
    """Fallback resolver that queries Google Fonts CSS API with a legacy User-Agent to get .ttf URLs."""
    encoded = urllib.parse.quote_plus(family_name)
    css_urls = [
        f"https://fonts.googleapis.com/css?family={encoded}:400,400i,700,700i",
        f"https://fonts.googleapis.com/css?family={encoded}",
    ]
    # Legacy User-Agent forces Google Fonts to serve .ttf instead of .woff2
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 6.1; rv:52.0) Gecko/20100101 Firefox/52.0"}
    safe_family = re.sub(r"[^A-Za-z0-9]", "", family_name.title())

    for css_url in css_urls:
        try:
            req = urllib.request.Request(css_url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                css_text = resp.read().decode("utf-8", errors="ignore")
            blocks = re.findall(r"@font-face\s*\{([^}]+)\}", css_text)
            results: List[Tuple[str, str, str]] = []
            for idx, blk in enumerate(blocks):
                url_m = re.search(r"url\((https://[^)]+\.ttf)\)", blk)
                if not url_m:
                    continue
                ttf_url = url_m.group(1)
                weight_m = re.search(r"font-weight:\s*(\d+|bold|normal)", blk)
                style_m = re.search(r"font-style:\s*(italic|normal)", blk)
                weight = weight_m.group(1) if weight_m else "400"
                style = style_m.group(1) if style_m else "normal"
                suffix = "Regular"
                if weight in ("700", "bold") and style == "italic":
                    suffix = "BoldItalic"
                elif weight in ("700", "bold"):
                    suffix = "Bold"
                elif style == "italic":
                    suffix = "Italic"
                elif idx > 0:
                    suffix = f"W{weight}"
                filename = f"{safe_family}-{suffix}.ttf"
                reg_label = f"{family_name} {suffix} (TrueType)"
                results.append((filename, reg_label, ttf_url))
            if results:
                return results
        except Exception:
            continue
    return []


def _register_font_windows(ttf_path: Path, reg_label: str) -> None:
    """Register a .ttf file in HKCU Fonts Registry and load it into the current GDI session."""
    if sys.platform != "win32":
        return
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, reg_label, 0, winreg.REG_SZ, str(ttf_path))
    except Exception as exc:
        sys.stderr.write(f"[pptx_helpers] font registry skipped: {exc}\n")

    try:
        ctypes.windll.gdi32.AddFontResourceW(str(ttf_path))
    except Exception as exc:
        sys.stderr.write(f"[pptx_helpers] gdi32 font load skipped: {exc}\n")


def _broadcast_wm_fontchange() -> None:
    """Broadcast WM_FONTCHANGE so running Windows apps (like PowerPoint COM) detect new fonts."""
    if sys.platform != "win32":
        return
    try:
        HWND_BROADCAST = 0xFFFF
        WM_FONTCHANGE = 0x001D
        SMTO_ABORTIFHUNG = 0x0002
        ctypes.windll.user32.SendMessageTimeoutW(
            HWND_BROADCAST, WM_FONTCHANGE, 0, 0, SMTO_ABORTIFHUNG, 1000, None
        )
    except Exception as exc:
        sys.stderr.write(f"[pptx_helpers] WM_FONTCHANGE broadcast skipped: {exc}\n")


def ensure_google_fonts(
    families: Sequence[str],
    register_matplotlib: bool = True,
) -> Dict[str, Any]:
    """Ensure every font family in `families` is installed in Windows and registered in Matplotlib.

    Returns a dictionary reporting `already_installed`, `downloaded`, `failed`, and `ttf_paths`.
    """
    user_font_dir = get_windows_user_fonts_dir()
    already_installed: List[str] = []
    downloaded: List[str] = []
    failed: List[str] = []
    all_ttf_paths: List[str] = []
    newly_added = False

    for raw_family in families:
        family = normalize_font_family(raw_family)
        if not family:
            continue
        lower_key = family.lower()
        if lower_key in SYSTEM_BUILTIN_FONTS:
            already_installed.append(family)
            continue

        existing = is_font_installed_windows(family)
        if existing:
            already_installed.append(family)
            for p in existing:
                all_ttf_paths.append(str(p))
                _register_font_windows(p, f"{family} ({p.stem}) (TrueType)")
            continue

        # Resolve download URLs from known table or Google Fonts CSS API
        specs = KNOWN_GOOGLE_FONTS.get(lower_key) or _fetch_google_font_ttf_urls_from_css(family)
        if not specs:
            failed.append(family)
            continue

        family_ok = False
        for filename, reg_label, url in specs:
            target_path = user_font_dir / filename
            try:
                if not target_path.exists() or target_path.stat().st_size < 1024:
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=25) as resp:
                        data = resp.read()
                    target_path.write_bytes(data)
                _register_font_windows(target_path, reg_label)
                all_ttf_paths.append(str(target_path))
                family_ok = True
                newly_added = True
            except Exception:
                continue

        if family_ok:
            downloaded.append(family)
        else:
            failed.append(family)

    if newly_added:
        _broadcast_wm_fontchange()

    # Register in matplotlib if requested
    matplotlib_registered: List[str] = []
    if register_matplotlib and all_ttf_paths:
        try:
            import matplotlib
            import matplotlib.font_manager as fm
            for ttf in all_ttf_paths:
                try:
                    fm.fontManager.addfont(ttf)
                    matplotlib_registered.append(Path(ttf).name)
                except Exception:
                    continue
            # Prepend the first requested non-builtin family to font.sans-serif
            for raw_family in families:
                clean_fam = normalize_font_family(raw_family)
                if clean_fam:
                    current_sans = list(matplotlib.rcParams.get("font.sans-serif", []))
                    if clean_fam not in current_sans:
                        matplotlib.rcParams["font.sans-serif"] = [clean_fam] + current_sans
                    matplotlib.rcParams["axes.unicode_minus"] = False
                    break
        except Exception as exc:
            sys.stderr.write(f"[pptx_helpers] matplotlib font registration skipped: {exc}\n")

    return {
        "already_installed": already_installed,
        "downloaded": downloaded,
        "failed": failed,
        "ttf_paths": all_ttf_paths,
        "matplotlib_registered": matplotlib_registered,
    }


def extract_fonts_from_file(file_path: Union[str, Path]) -> List[str]:
    """Inspect a `.pdf` or `.pptx` file and return all unique normalized font family names."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = path.suffix.lower()
    families: Counter = Counter()

    if ext == ".pdf":
        import pymupdf as fitz
        doc = fitz.open(str(path))
        for page in doc:
            text_dict = page.get_text("dict")
            for block in text_dict.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        raw_font = span.get("font", "")
                        txt = span.get("text", "").strip()
                        if raw_font and txt:
                            fam = normalize_font_family(raw_font)
                            if fam:
                                families[fam] += len(txt)
        doc.close()

    elif ext == ".pptx":
        prs = Presentation(str(path))
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for p in shape.text_frame.paragraphs:
                        if p.font and p.font.name:
                            families[normalize_font_family(p.font.name)] += 1
                        for r in p.runs:
                            if r.font and r.font.name:
                                families[normalize_font_family(r.font.name)] += max(1, len(r.text.strip()))
                if shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            for p in cell.text_frame.paragraphs:
                                if p.font and p.font.name:
                                    families[normalize_font_family(p.font.name)] += 1
                                for r in p.runs:
                                    if r.font and r.font.name:
                                        families[normalize_font_family(r.font.name)] += max(1, len(r.text.strip()))
    else:
        raise ValueError(f"Unsupported file extension '{ext}'. Expected .pdf or .pptx.")

    return [fam for fam, _ in families.most_common() if fam]


# =====================================================================
# 3. Lock-Safe PPTX Saving & COM PDF/PNG Rendering Pipeline
# =====================================================================

def save_pptx_safe(prs: Presentation, pptx_path: Union[str, Path]) -> Path:
    """Save `prs` to `pptx_path`. If locked by PowerPoint, automatically save to `<stem>_v2.pptx`."""
    target = Path(pptx_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        prs.save(str(target))
        return target
    except (PermissionError, OSError):
        stem = target.stem
        # Strip existing _vN suffix if present
        base_stem = re.sub(r"_v\d+$", "", stem)
        for ver in range(2, 25):
            candidate = target.parent / f"{base_stem}_v{ver}{target.suffix}"
            try:
                prs.save(str(candidate))
                return candidate
            except (PermissionError, OSError):
                continue
        raise


def export_pptx_to_pdf(
    pptx_path: Union[str, Path],
    pdf_path: Optional[Union[str, Path]] = None,
) -> Path:
    """Export a `.pptx` file to `.pdf` using Windows PowerPoint COM automation.

    Automatically copies the source `.pptx` to a temporary file before opening in PowerPoint
    so locked/open presentations never cause PermissionError or COM conflicts.
    """
    src = Path(pptx_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"PPTX file not found: {src}")

    dest_pdf = Path(pdf_path).resolve() if pdf_path else src.with_suffix(".pdf")
    dest_pdf.parent.mkdir(parents=True, exist_ok=True)

    # Create a lock-free temporary copy of the PPTX and a temporary output PDF path
    tmp_dir = Path(tempfile.mkdtemp(prefix="pptx_render_"))
    tmp_pptx = tmp_dir / src.name
    tmp_pdf = tmp_dir / "rendered_out.pdf"
    shutil.copy2(str(src), str(tmp_pptx))

    exported_ok = False
    last_error: Optional[Exception] = None

    # Tier 1: win32com.client
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        app = win32com.client.Dispatch("PowerPoint.Application")
        had_open_decks = app.Presentations.Count > 0
        # Open(FileName, ReadOnly=-1, Untitled=0, WithWindow=0)
        deck = app.Presentations.Open(str(tmp_pptx), -1, 0, 0)
        try:
            deck.SaveAs(str(tmp_pdf), 32)  # ppSaveAsPDF = 32
            exported_ok = tmp_pdf.is_file() and tmp_pdf.stat().st_size > 0
        finally:
            deck.Close()
            if not had_open_decks:
                try:
                    app.Quit()
                except Exception as exc:
                    sys.stderr.write(f"[pptx_helpers] PowerPoint Quit skipped: {exc}\n")
    except Exception as exc:
        last_error = exc

    # Tier 2: comtypes.client fallback
    if not exported_ok:
        try:
            import comtypes.client
            app = comtypes.client.CreateObject("PowerPoint.Application")
            deck = app.Presentations.Open(str(tmp_pptx), -1, 0, 0)
            try:
                deck.SaveAs(str(tmp_pdf), 32)
                exported_ok = tmp_pdf.is_file() and tmp_pdf.stat().st_size > 0
            finally:
                deck.Close()
        except Exception as exc:
            last_error = exc

    # Tier 3: PowerShell COM fallback
    if not exported_ok:
        try:
            ps_script = (
                f"$ErrorActionPreference = 'Stop'; "
                f"$app = New-Object -ComObject PowerPoint.Application; "
                f"$deck = $app.Presentations.Open('{str(tmp_pptx)}', -1, 0, 0); "
                f"$deck.SaveAs('{str(tmp_pdf)}', 32); "
                f"$deck.Close();"
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            exported_ok = tmp_pdf.is_file() and tmp_pdf.stat().st_size > 0
        except Exception as exc:
            last_error = exc

    if not exported_ok:
        shutil.rmtree(str(tmp_dir), ignore_errors=True)
        raise RuntimeError(f"Failed to export PPTX to PDF via PowerPoint COM: {last_error}")

    # Copy tmp_pdf to dest_pdf (or fallback _v2.pdf if dest_pdf is locked in a PDF viewer)
    final_pdf = dest_pdf
    try:
        shutil.copy2(str(tmp_pdf), str(dest_pdf))
    except (PermissionError, OSError):
        base_stem = re.sub(r"_v\d+$", "", dest_pdf.stem)
        for ver in range(2, 25):
            candidate = dest_pdf.parent / f"{base_stem}_v{ver}.pdf"
            try:
                shutil.copy2(str(tmp_pdf), str(candidate))
                final_pdf = candidate
                break
            except (PermissionError, OSError):
                continue

    shutil.rmtree(str(tmp_dir), ignore_errors=True)
    return final_pdf


def render_pdf_to_pngs(
    pdf_path: Union[str, Path],
    out_dir: Union[str, Path],
    dpi: int = 150,
    slides: Optional[Sequence[int]] = None,
    prefix: str = "slide_",
) -> List[Path]:
    """Rasterize pages of `pdf_path` to PNG files in `out_dir` using PyMuPDF."""
    import pymupdf as fitz

    pdf_file = Path(pdf_path).resolve()
    if not pdf_file.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_file}")

    target_dir = Path(out_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(pdf_file))
    total = len(doc)
    selected = list(slides) if slides else list(range(1, total + 1))
    png_paths: List[Path] = []

    for slide_num in selected:
        if 1 <= slide_num <= total:
            page = doc[slide_num - 1]
            pix = page.get_pixmap(dpi=dpi)
            out_png = target_dir / f"{prefix}{slide_num:02d}.png"
            pix.save(str(out_png))
            png_paths.append(out_png)

    doc.close()
    return png_paths


def export_and_render_pptx(
    pptx_path: Union[str, Path],
    pdf_path: Optional[Union[str, Path]] = None,
    png_dir: Optional[Union[str, Path]] = None,
    dpi: int = 150,
    slides: Optional[Sequence[int]] = None,
    prefix: str = "slide_",
) -> Dict[str, Any]:
    """One-command pipeline: export `.pptx` to `.pdf` via COM and rasterize slides to `.png`."""
    src_pptx = Path(pptx_path).resolve()
    out_pdf = export_pptx_to_pdf(src_pptx, pdf_path=pdf_path)
    target_png_dir = Path(png_dir).resolve() if png_dir else (src_pptx.parent / f"{src_pptx.stem}_slides_png")
    png_files = render_pdf_to_pngs(out_pdf, target_png_dir, dpi=dpi, slides=slides, prefix=prefix)
    return {
        "pptx": str(src_pptx),
        "pdf": str(out_pdf),
        "png_dir": str(target_png_dir),
        "dpi": dpi,
        "rendered_count": len(png_files),
        "png_files": [str(p) for p in png_files],
    }


# =====================================================================
# 4. Z-Order & Anti-Slop Shape / Backdrop / Image / Table Primitives
# =====================================================================

def send_to_back(slide, shape) -> None:
    """Move `shape` to the bottom of the slide's Z-order so photos and text sit on top of it."""
    sp_tree = slide.shapes._spTree
    el = shape._element
    sp_tree.remove(el)
    # Index 0 is <p:nvGrpSpPr>, Index 1 is <p:grpSpPr>; shapes start at Index 2
    sp_tree.insert(2, el)


def bring_to_front(slide, shape) -> None:
    """Move `shape` to the very top of the slide's Z-order."""
    sp_tree = slide.shapes._spTree
    el = shape._element
    sp_tree.remove(el)
    sp_tree.append(el)


def add_bleed_backdrop(
    slide,
    x_pt: float = 126.0,
    y_top_pt: float = 482.0,
    w_pt: float = 1166.0,
    slide_height_pt: float = 810.0,
    bleed_bottom_pt: float = 45.0,
    fill_hex: str = "FFF1A8",
    radius: float = 0.08,
    send_back: bool = True,
    y_pt: Optional[float] = None,
    h_pt: Optional[float] = None,
):
    """Add a borderless rounded rectangle that bleeds past the bottom edge of the slide.

    Replicates the signature human/Canva/academic layout where a warm yellow (`#FFF1A8`) or
    pastel rounded block anchors the bottom half of the slide without any stroke border,
    allowing a photo to overlap its top-right corner and regular-weight bullets to sit inside.
    """
    actual_y = y_pt if y_pt is not None else y_top_pt
    actual_h = h_pt if h_pt is not None else ((slide_height_pt - actual_y) + bleed_bottom_pt)
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Pt(x_pt),
        Pt(actual_y),
        Pt(w_pt),
        Pt(actual_h),
    )
    shape.name = "Bleed Backdrop"
    shape.fill.solid()
    shape.fill.fore_color.rgb = hex_to_rgb(fill_hex)
    shape.line.fill.background()  # Completely borderless
    try:
        shape.adjustments[0] = radius
    except Exception:
        radius = 0.0
    if send_back:
        send_to_back(slide, shape)
    return shape


def add_pic_fit(
    slide,
    img_path: Union[str, Path],
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    crop_top_ratio: float = 0.0,
    crop_bottom_ratio: float = 0.0,
    crop_left_ratio: float = 0.0,
    crop_right_ratio: float = 0.0,
    align: str = "center",
):
    """Insert an image fitted inside `(x_pt, y_pt, w_pt, h_pt)` preserving exact aspect ratio.

    Supports optional `crop_*_ratio` (`0.0` to `0.5`) to cleanly strip duplicate baked-in title
    banners or footers from extracted reference diagrams before fitting.
    """
    from PIL import Image

    src_path = Path(img_path)
    if not src_path.is_file():
        return None

    use_path = src_path
    with Image.open(str(src_path)) as im:
        iw, ih = im.size
        if any(r > 0.0 for r in (crop_top_ratio, crop_bottom_ratio, crop_left_ratio, crop_right_ratio)):
            left_px = int(round(iw * max(0.0, min(0.45, crop_left_ratio))))
            top_px = int(round(ih * max(0.0, min(0.45, crop_top_ratio))))
            right_px = int(round(iw * (1.0 - max(0.0, min(0.45, crop_right_ratio)))))
            bottom_px = int(round(ih * (1.0 - max(0.0, min(0.45, crop_bottom_ratio)))))
            if right_px > left_px + 10 and bottom_px > top_px + 10:
                cropped = im.crop((left_px, top_px, right_px, bottom_px))
                iw, ih = cropped.size
                crop_tag = f"crop_{left_px}_{top_px}_{right_px}_{bottom_px}"
                cache_dir = Path(tempfile.gettempdir()) / "pptx_cropped_assets"
                cache_dir.mkdir(parents=True, exist_ok=True)
                digest = hashlib.md5(f"{src_path.resolve()}_{crop_tag}".encode("utf-8")).hexdigest()[:10]
                use_path = cache_dir / f"{src_path.stem}_{digest}.png"
                if not use_path.exists():
                    cropped.save(str(use_path))

    scale = min(w_pt / float(iw), h_pt / float(ih))
    final_w = iw * scale
    final_h = ih * scale

    align_key = align.lower().strip()
    if "left" in align_key:
        dx = x_pt
    elif "right" in align_key:
        dx = x_pt + (w_pt - final_w)
    else:
        dx = x_pt + (w_pt - final_w) / 2.0

    if "top" in align_key:
        dy = y_pt
    elif "bottom" in align_key:
        dy = y_pt + (h_pt - final_h)
    else:
        dy = y_pt + (h_pt - final_h) / 2.0

    return slide.shapes.add_picture(
        str(use_path),
        Pt(dx),
        Pt(dy),
        width=Pt(final_w),
        height=Pt(final_h),
    )


def add_svg_pic_fit(
    slide,
    svg_path: Union[str, Path],
    png_fallback_path: Union[str, Path],
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    align: str = "center",
):
    """Embed a PNG fallback with an `asvg:svgBlip` vector SVG companion for PowerPoint 2016+."""
    pic = add_pic_fit(slide, png_fallback_path, x_pt, y_pt, w_pt, h_pt, align=align)
    if pic is None:
        return None

    svg_p = Path(svg_path) if svg_path else None
    if svg_p is None or not svg_p.is_file():
        return pic

    try:
        from lxml import etree
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
        from pptx.opc.package import Part
        from pptx.opc.packuri import PackURI
        from pptx.oxml.ns import qn

        svg_bytes = svg_p.read_bytes()
        digest = hashlib.sha1(svg_bytes).hexdigest()[:12]
        svg_uri = PackURI(f"/ppt/media/svg_{digest}.svg")
        pkg = slide.part.package

        svg_part = None
        for part in pkg.iter_parts():
            if part.partname == svg_uri:
                svg_part = part
                break
        if svg_part is None:
            svg_part = Part(svg_uri, "image/svg+xml", pkg, blob=svg_bytes)

        r_id = slide.part.relate_to(svg_part, RT.IMAGE)
        blip = pic._element.blipFill.blip
        ext_lst = blip.find(qn("a:extLst"))
        if ext_lst is None:
            ext_lst = OxmlElement("a:extLst")
            blip.append(ext_lst)

        ext = OxmlElement("a:ext")
        ext.set("uri", "{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
        asvg_ns = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
        r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        svg_blip = etree.Element(f"{{{asvg_ns}}}svgBlip", nsmap={"asvg": asvg_ns})
        svg_blip.set(f"{{{r_ns}}}embed", r_id)
        ext.append(svg_blip)
        ext_lst.append(ext)
    except Exception as exc:
        sys.stderr.write(f"[WARN] svgBlip companion skipped for {svg_p.name}: {exc}\n")

    return pic


def set_cell_border(
    cell,
    color_hex: str = "D9D9D9",
    width_pt: float = 0.75,
    sides: Sequence[str] = ("L", "R", "T", "B"),
) -> None:
    """Apply thin OpenXML cell borders (`a:lnL/R/T/B`) to a `python-pptx` table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    clean_hex = color_hex.strip().lstrip("#").upper()
    w_emu = str(int(round(width_pt * 12700)))

    # In CT_TableCellProperties (a:tcPr), lnL, lnR, lnT, lnB must precede fill elements
    canonical_order = ("a:lnL", "a:lnR", "a:lnT", "a:lnB")
    requested = {f"a:ln{s.upper()}" for s in sides}
    new_lines = {}
    for side_tag in canonical_order:
        existing = tcPr.find(pptx.oxml.ns.qn(side_tag))
        if side_tag in requested:
            if existing is not None:
                tcPr.remove(existing)
            ln = OxmlElement(side_tag)
            ln.set("w", w_emu)
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")

            solidFill = OxmlElement("a:solidFill")
            srgbClr = OxmlElement("a:srgbClr")
            srgbClr.set("val", clean_hex)
            solidFill.append(srgbClr)
            ln.append(solidFill)

            prstDash = OxmlElement("a:prstDash")
            prstDash.set("val", "solid")
            ln.append(prstDash)
            new_lines[side_tag] = ln
        elif existing is not None:
            tcPr.remove(existing)
            new_lines[side_tag] = existing

    insert_pos = 0
    for side_tag in canonical_order:
        if side_tag in new_lines:
            tcPr.insert(insert_pos, new_lines[side_tag])
            insert_pos += 1


def add_minimal_table(
    slide,
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths_pt: Optional[Sequence[float]] = None,
    font_name: str = "Cabin",
    header_size_pt: float = 18.0,
    body_size_pt: float = 17.0,
    border_hex: str = "D9D9D9",
    border_width_pt: float = 0.75,
    header_bg_hex: str = "FFFFFF",
    body_bg_hex: str = "FFFFFF",
    header_text_hex: str = "000000",
    body_text_hex: str = "000000",
    bold_first_col: bool = False,
):
    """Add a minimalist academic table (`#FFFFFF` cells, black text, thin `#D9D9D9` OpenXML grid).

    Avoids the dark-navy header and heavy zebra-striping AI-slop pattern.
    """
    num_rows = len(rows) + 1
    num_cols = len(headers)
    t_shape = slide.shapes.add_table(
        num_rows,
        num_cols,
        Pt(x_pt),
        Pt(y_pt),
        Pt(w_pt),
        Pt(h_pt),
    )
    t_shape.name = "Minimal Academic Table"
    table = t_shape.table

    if col_widths_pt and len(col_widths_pt) == num_cols:
        for idx, cw in enumerate(col_widths_pt):
            table.columns[idx].width = Pt(cw)

    # Style header row
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = hex_to_rgb(header_bg_hex)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_cell_border(cell, color_hex=border_hex, width_pt=border_width_pt)
        tf = cell.text_frame
        tf.word_wrap = True
        tf.margin_left = Pt(8)
        tf.margin_right = Pt(8)
        tf.margin_top = Pt(5)
        tf.margin_bottom = Pt(5)
        p = tf.paragraphs[0]
        p.text = str(h_text)
        p.alignment = PP_ALIGN.CENTER
        p.font.name = font_name
        p.font.size = Pt(header_size_pt)
        p.font.bold = True
        p.font.color.rgb = hex_to_rgb(header_text_hex)

    # Style body rows
    for r_idx, row_data in enumerate(rows):
        for c_idx in range(num_cols):
            val = str(row_data[c_idx]) if c_idx < len(row_data) else ""
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = hex_to_rgb(body_bg_hex)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_border(cell, color_hex=border_hex, width_pt=border_width_pt)
            tf = cell.text_frame
            tf.word_wrap = True
            tf.margin_left = Pt(8)
            tf.margin_right = Pt(8)
            tf.margin_top = Pt(5)
            tf.margin_bottom = Pt(5)
            p = tf.paragraphs[0]
            p.text = val
            p.alignment = PP_ALIGN.CENTER if (c_idx == 0 and len(val) <= 12) else PP_ALIGN.LEFT
            p.font.name = font_name
            p.font.size = Pt(body_size_pt)
            p.font.bold = bool(bold_first_col and c_idx == 0)
            p.font.color.rgb = hex_to_rgb(body_text_hex)

    return t_shape


def add_academic_header(
    slide,
    title: str,
    subtitle: Optional[str] = None,
    x_pt: float = 78.0,
    y_pt: float = 38.0,
    w_pt: float = 1284.0,
    h_pt: float = 100.0,
    font_name: str = "Cabin",
    size_pt: float = 39.3,
    color_hex: str = "003B73",
    bold: bool = True,
    align: str = "center",
):
    """Add a clean, borderless, divider-free academic slide title (`#003B73` navy by default)."""
    box = slide.shapes.add_textbox(Pt(x_pt), Pt(y_pt), Pt(w_pt), Pt(h_pt))
    box.name = "Slide Title"
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.text = title
    align_key = align.lower().strip()
    if align_key == "left":
        p.alignment = PP_ALIGN.LEFT
    elif align_key == "right":
        p.alignment = PP_ALIGN.RIGHT
    else:
        p.alignment = PP_ALIGN.CENTER
    p.font.name = font_name
    p.font.size = Pt(size_pt)
    p.font.bold = bold
    p.font.color.rgb = hex_to_rgb(color_hex)
    if subtitle:
        ps = tf.add_paragraph()
        ps.text = subtitle
        ps.alignment = p.alignment
        ps.font.name = font_name
        ps.font.size = Pt(max(14.0, size_pt * 0.45))
        ps.font.bold = False
        ps.font.color.rgb = hex_to_rgb("333333")
    return box


def add_natural_paragraphs(
    slide,
    x_pt: float,
    y_pt: float,
    w_pt: float,
    h_pt: float,
    items: Optional[Sequence[Union[str, Tuple[str, str], Dict[str, Any]]]] = None,
    paragraphs: Optional[Sequence[Union[str, Tuple[str, str], Dict[str, Any]]]] = None,
    prefix_style: Optional[str] = None,
    font_name: str = "Cabin",
    default_size_pt: float = 21.0,
    default_color_hex: str = "000000",
    space_after_pt: float = 8.0,
    line_spacing: float = 1.15,
):
    """Render card-free natural academic typography hierarchy in a single clean text frame.

    Each item in `items` can be:
    - A plain string: `"• Regular weight bullet without forced bold prefix"`
    - A `(style_kind, text)` tuple where `style_kind` is one of:
        * `"lead_navy"`     -> Bold `#003B73` navy section lead (`default_size_pt + 2.5`)
        * `"lead_red"`      -> Bold `#E91D2C` red section lead (`default_size_pt + 2.0`)
        * `"lead_blue"`     -> Bold `#2AA5FF` sky blue section lead (`default_size_pt + 2.0`)
        * `"sub_bold"`      -> Bold `#000000` black sub-header (`default_size_pt`)
        * `"bullet"`        -> Regular `#000000` bullet with `• ` prefix (`default_size_pt`)
        * `"sub_bullet"`    -> Regular `#000000` indented sub-bullet (`default_size_pt - 1.5`)
        * `"highlight_red"` -> Bold `#E91D2C` red callout line (`default_size_pt`)
        * `"caption"`       -> Italic `#444444` caption (`default_size_pt - 4.0`)
    - A dictionary: `{"text": "...", "bold": False, "color": "#000000", "size": 21.0, "runs": [...]}`
    """
    box = slide.shapes.add_textbox(Pt(x_pt), Pt(y_pt), Pt(w_pt), Pt(h_pt))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)

    style_presets = {
        "lead_navy": {"bold": True, "color": "003B73", "size": default_size_pt + 2.5, "prefix": ""},
        "lead_red": {"bold": True, "color": "E91D2C", "size": default_size_pt + 2.0, "prefix": ""},
        "lead_blue": {"bold": True, "color": "2AA5FF", "size": default_size_pt + 2.0, "prefix": ""},
        "sub_bold": {"bold": True, "color": "000000", "size": default_size_pt, "prefix": ""},
        "bullet": {"bold": False, "color": default_color_hex, "size": default_size_pt, "prefix": "• "},
        "sub_bullet": {"bold": False, "color": default_color_hex, "size": max(14.0, default_size_pt - 1.5), "prefix": "   + "},
        "highlight_red": {"bold": True, "color": "E91D2C", "size": default_size_pt, "prefix": ""},
        "caption": {"bold": False, "italic": True, "color": "444444", "size": max(12.0, default_size_pt - 4.0), "prefix": ""},
    }

    seq_items = items if items is not None else (paragraphs or [])
    for idx, item in enumerate(seq_items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after_pt)
        p.line_spacing = line_spacing

        if isinstance(item, str):
            r = p.add_run()
            if prefix_style == "number" and not re.match(r"^\d+[\.\)]", item.strip()):
                r.text = f"{idx + 1}. {item}"
            elif prefix_style == "bullet" and not item.lstrip().startswith(("•", "-", "*")):
                r.text = f"• {item}"
            else:
                r.text = item
            r.font.name = font_name
            r.font.size = Pt(default_size_pt)
            r.font.bold = False
            r.font.color.rgb = hex_to_rgb(default_color_hex)

        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            kind = str(item[0]).lower().strip()
            text_val = str(item[1])
            preset = style_presets.get(kind, {"bold": False, "color": default_color_hex, "size": default_size_pt, "prefix": ""})
            prefix = preset.get("prefix", "")
            if prefix and text_val.lstrip().startswith(("•", "-", "+", "*")):
                prefix = ""
            r = p.add_run()
            r.text = f"{prefix}{text_val}"
            r.font.name = font_name
            r.font.size = Pt(float(preset.get("size", default_size_pt)))
            r.font.bold = bool(preset.get("bold", False))
            r.font.italic = bool(preset.get("italic", False))
            r.font.color.rgb = hex_to_rgb(str(preset.get("color", default_color_hex)))

        elif isinstance(item, dict):
            runs = item.get("runs")
            if runs and isinstance(runs, list):
                for run_spec in runs:
                    r = p.add_run()
                    r.text = str(run_spec.get("text", ""))
                    r.font.name = str(run_spec.get("font", font_name))
                    r.font.size = Pt(float(run_spec.get("size", item.get("size", default_size_pt))))
                    r.font.bold = bool(run_spec.get("bold", False))
                    r.font.italic = bool(run_spec.get("italic", False))
                    r.font.color.rgb = hex_to_rgb(str(run_spec.get("color", item.get("color", default_color_hex))))
            else:
                r = p.add_run()
                bullet_prefix = "• " if item.get("bullet") and not str(item.get("text", "")).startswith("•") else ""
                r.text = f"{bullet_prefix}{item.get('text', '')}"
                r.font.name = str(item.get("font", font_name))
                r.font.size = Pt(float(item.get("size", default_size_pt)))
                r.font.bold = bool(item.get("bold", False))
                r.font.italic = bool(item.get("italic", False))
                r.font.color.rgb = hex_to_rgb(str(item.get("color", default_color_hex)))

    return box


# =====================================================================
# 5. Reference PDF / PPTX Template Style DNA Extractor
# =====================================================================

def audit_template_dna(
    file_path: Union[str, Path],
    extract_images_dir: Optional[Union[str, Path]] = None,
    max_pages: int = 50,
) -> Dict[str, Any]:
    """Extract the complete visual Style DNA from a reference `.pdf` or `.pptx` slide deck.

    Identifies:
    - Exact slide canvas dimensions in `pt` and `inches` (`1440 x 810 pt` vs `960 x 540 pt`)
    - Font families, weights, and exact size distributions
    - Dominant text hex colors with sample text roles (headings vs body vs callouts)
    - Vector shape fills & strokes, automatically detecting borderless bleed backdrops
      (like `#FFF1A8`) and minimalist pure-white table grids
    - Embedded images (with optional extraction to `extract_images_dir`)
    """
    path = Path(file_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Template file not found: {path}")

    ext = path.suffix.lower()
    if ext == ".pdf":
        return _audit_pdf_dna(path, extract_images_dir=extract_images_dir, max_pages=max_pages)
    elif ext == ".pptx":
        return _audit_pptx_dna(path, extract_images_dir=extract_images_dir, max_pages=max_pages)
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Expected .pdf or .pptx.")


def _audit_pdf_dna(
    pdf_path: Path,
    extract_images_dir: Optional[Union[str, Path]] = None,
    max_pages: int = 50,
) -> Dict[str, Any]:
    import pymupdf as fitz

    doc = fitz.open(str(pdf_path))
    total_pages = len(doc)
    scan_pages = min(total_pages, max_pages)

    first_rect = doc[0].rect if total_pages > 0 else fitz.Rect(0, 0, 960, 540)
    width_pt = round(first_rect.width, 2)
    height_pt = round(first_rect.height, 2)
    width_in = round(width_pt / 72.0, 3)
    height_in = round(height_pt / 72.0, 3)

    font_counts: Counter = Counter()
    raw_font_counts: Counter = Counter()
    font_sizes_by_family: Dict[str, List[float]] = {}
    text_color_counts: Counter = Counter()
    text_color_samples: Dict[str, List[str]] = {}
    fill_color_counts: Counter = Counter()
    stroke_color_counts: Counter = Counter()

    bleed_backdrops: List[Dict[str, Any]] = []
    white_grid_pages: List[int] = []
    card_free_pages: List[int] = []
    extracted_images: List[Dict[str, Any]] = []

    img_out_dir: Optional[Path] = None
    if extract_images_dir:
        img_out_dir = Path(extract_images_dir).resolve()
        img_out_dir.mkdir(parents=True, exist_ok=True)

    seen_xrefs = set()

    for p_idx in range(scan_pages):
        page = doc[p_idx]
        p_num = p_idx + 1

        # 1. Text spans
        t_dict = page.get_text("dict")
        for b in t_dict.get("blocks", []):
            if b.get("type") != 0:
                continue
            for line in b.get("lines", []):
                for span in line.get("spans", []):
                    txt = span.get("text", "").strip()
                    if not txt:
                        continue
                    raw_f = span.get("font", "Unknown")
                    fam = normalize_font_family(raw_f)
                    sz = round(float(span.get("size", 0.0)), 1)
                    col_hex = rgb_int_to_hex(int(span.get("color", 0)))

                    raw_font_counts[raw_f] += len(txt)
                    font_counts[fam] += len(txt)
                    font_sizes_by_family.setdefault(fam, []).append(sz)
                    text_color_counts[col_hex] += len(txt)
                    samples = text_color_samples.setdefault(col_hex, [])
                    if len(samples) < 3 and len(txt) > 3 and txt not in samples:
                        samples.append(txt[:50])

        # 2. Vector drawings
        drawings = page.get_drawings()
        non_white_fills_on_page = 0
        grid_lines_on_page = 0
        for d in drawings:
            r = d.get("rect")
            fill_hex = rgb_float_to_hex(d.get("fill"))
            stroke_hex = rgb_float_to_hex(d.get("color"))
            if fill_hex:
                fill_color_counts[fill_hex] += 1
                if fill_hex != "#FFFFFF":
                    non_white_fills_on_page += 1
            if stroke_hex:
                stroke_color_counts[stroke_hex] += 1
                if r and (r.width < 2.0 or r.height < 2.0):
                    grid_lines_on_page += 1

            # Detect borderless bleed backdrop (wide shape reaching or bleeding past bottom edge)
            if r and fill_hex and fill_hex != "#FFFFFF" and stroke_hex is None:
                if r.width >= width_pt * 0.45 and r.y1 >= height_pt - 5.0 and r.y0 > height_pt * 0.25:
                    bleed_backdrops.append({
                        "page": p_num,
                        "fill_hex": fill_hex,
                        "bbox_pt": [round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1)],
                        "width_pt": round(r.width, 1),
                        "height_pt": round(r.height, 1),
                    })

        if grid_lines_on_page >= 6:
            white_grid_pages.append(p_num)
        if non_white_fills_on_page == 0:
            card_free_pages.append(p_num)

        # 3. Embedded Images
        for img_idx, img_info in enumerate(page.get_images(full=True)):
            xref = img_info[0]
            rects = page.get_image_rects(xref)
            bbox = [round(rects[0].x0, 1), round(rects[0].y0, 1), round(rects[0].x1, 1), round(rects[0].y1, 1)] if rects else None
            saved_file = None
            if img_out_dir and xref not in seen_xrefs:
                try:
                    base_img = doc.extract_image(xref)
                    img_ext = base_img.get("ext", "png")
                    out_name = f"s{p_num:02d}_img{img_idx + 1}_xref{xref}.{img_ext}"
                    out_path = img_out_dir / out_name
                    out_path.write_bytes(base_img["image"])
                    saved_file = str(out_path)
                    seen_xrefs.add(xref)
                except Exception:
                    saved_file = None
            extracted_images.append({
                "page": p_num,
                "xref": xref,
                "width_px": img_info[2],
                "height_px": img_info[3],
                "bbox_pt": bbox,
                "saved_path": saved_file,
            })

    doc.close()

    fonts_summary = []
    for fam, char_count in font_counts.most_common():
        sizes = sorted(set(font_sizes_by_family.get(fam, [])))
        installed = bool(is_font_installed_windows(fam)) or (fam.lower() in SYSTEM_BUILTIN_FONTS)
        fonts_summary.append({
            "family": fam,
            "char_count": char_count,
            "installed_in_windows": installed,
            "distinct_sizes_pt": sizes[:12],
            "min_size_pt": min(sizes) if sizes else None,
            "max_size_pt": max(sizes) if sizes else None,
        })

    text_colors_summary = [
        {
            "hex": hex_col,
            "char_count": cnt,
            "samples": text_color_samples.get(hex_col, []),
        }
        for hex_col, cnt in text_color_counts.most_common(12)
    ]

    fill_colors_summary = [
        {"hex": hex_col, "shape_count": cnt}
        for hex_col, cnt in fill_color_counts.most_common(12)
    ]

    return {
        "source_file": str(pdf_path),
        "format": "pdf",
        "total_slides": total_pages,
        "dimensions": {
            "width_pt": width_pt,
            "height_pt": height_pt,
            "width_inches": width_in,
            "height_inches": height_in,
            "aspect_ratio": "16:9 Widescreen" if abs((width_pt / max(1.0, height_pt)) - (16.0 / 9.0)) < 0.08 else "Custom",
        },
        "fonts": fonts_summary,
        "raw_font_variants": dict(raw_font_counts.most_common(15)),
        "text_colors": text_colors_summary,
        "fill_colors": fill_colors_summary,
        "stroke_colors": [{"hex": k, "count": v} for k, v in stroke_color_counts.most_common(10)],
        "detected_motifs": {
            "bleed_backdrops_count": len(bleed_backdrops),
            "bleed_backdrops_samples": bleed_backdrops[:8],
            "minimal_table_grid_pages": white_grid_pages,
            "card_free_white_pages": card_free_pages,
        },
        "images_count": len(extracted_images),
        "images": extracted_images,
    }


def _audit_pptx_dna(
    pptx_path: Path,
    extract_images_dir: Optional[Union[str, Path]] = None,
    max_pages: int = 50,
) -> Dict[str, Any]:
    prs = Presentation(str(pptx_path))
    width_pt = round(prs.slide_width.pt, 2)
    height_pt = round(prs.slide_height.pt, 2)
    width_in = round(prs.slide_width.inches, 3)
    height_in = round(prs.slide_height.inches, 3)

    font_counts: Counter = Counter()
    font_sizes_by_family: Dict[str, List[float]] = {}
    text_color_counts: Counter = Counter()
    text_color_samples: Dict[str, List[str]] = {}
    fill_color_counts: Counter = Counter()
    bleed_backdrops: List[Dict[str, Any]] = []
    extracted_images: List[Dict[str, Any]] = []

    img_out_dir: Optional[Path] = None
    if extract_images_dir:
        img_out_dir = Path(extract_images_dir).resolve()
        img_out_dir.mkdir(parents=True, exist_ok=True)

    for s_idx, slide in enumerate(prs.slides):
        if s_idx >= max_pages:
            break
        s_num = s_idx + 1
        for sh_idx, shape in enumerate(slide.shapes):
            # Check shape fill
            try:
                if shape.fill and shape.fill.type == 1:  # MSO_FILL.SOLID
                    rgb = shape.fill.fore_color.rgb
                    if rgb:
                        f_hex = f"#{rgb}"
                        fill_color_counts[f_hex] += 1
                        if (shape.top.pt + shape.height.pt) >= height_pt - 5.0 and shape.width.pt >= width_pt * 0.45:
                            bleed_backdrops.append({
                                "page": s_num,
                                "fill_hex": f_hex,
                                "bbox_pt": [
                                    round(shape.left.pt, 1),
                                    round(shape.top.pt, 1),
                                    round(shape.left.pt + shape.width.pt, 1),
                                    round(shape.top.pt + shape.height.pt, 1),
                                ],
                            })
            except Exception as exc:
                sys.stderr.write(f"[pptx_helpers] shape fill inspect skipped: {exc}\n")

            # Check picture
            if shape.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
                try:
                    image = shape.image
                    saved_file = None
                    if img_out_dir:
                        ext = image.ext or "png"
                        out_path = img_out_dir / f"s{s_num:02d}_pic{sh_idx + 1}.{ext}"
                        out_path.write_bytes(image.blob)
                        saved_file = str(out_path)
                    extracted_images.append({
                        "page": s_num,
                        "width_px": image.size[0] if image.size else None,
                        "height_px": image.size[1] if image.size else None,
                        "bbox_pt": [
                            round(shape.left.pt, 1),
                            round(shape.top.pt, 1),
                            round(shape.left.pt + shape.width.pt, 1),
                            round(shape.top.pt + shape.height.pt, 1),
                        ],
                        "saved_path": saved_file,
                    })
                except Exception as exc:
                    sys.stderr.write(f"[pptx_helpers] picture inspect skipped: {exc}\n")

            # Check text frames
            text_frames = []
            if shape.has_text_frame:
                text_frames.append(shape.text_frame)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        text_frames.append(cell.text_frame)

            for tf in text_frames:
                for p in tf.paragraphs:
                    for r in p.runs:
                        txt = r.text.strip()
                        if not txt:
                            continue
                        fam = normalize_font_family(r.font.name or p.font.name or "Inherited")
                        font_counts[fam] += len(txt)
                        sz = r.font.size.pt if r.font.size else (p.font.size.pt if p.font.size else None)
                        if sz:
                            font_sizes_by_family.setdefault(fam, []).append(round(float(sz), 1))
                        try:
                            if r.font.color and r.font.color.rgb:
                                c_hex = f"#{r.font.color.rgb}"
                                text_color_counts[c_hex] += len(txt)
                                samples = text_color_samples.setdefault(c_hex, [])
                                if len(samples) < 3 and len(txt) > 3 and txt not in samples:
                                    samples.append(txt[:50])
                        except Exception:
                            continue

    fonts_summary = []
    for fam, char_count in font_counts.most_common():
        sizes = sorted(set(font_sizes_by_family.get(fam, [])))
        installed = bool(is_font_installed_windows(fam)) or (fam.lower() in SYSTEM_BUILTIN_FONTS) or (fam == "Inherited")
        fonts_summary.append({
            "family": fam,
            "char_count": char_count,
            "installed_in_windows": installed,
            "distinct_sizes_pt": sizes[:12],
        })

    return {
        "source_file": str(pptx_path),
        "format": "pptx",
        "total_slides": len(prs.slides),
        "dimensions": {
            "width_pt": width_pt,
            "height_pt": height_pt,
            "width_inches": width_in,
            "height_inches": height_in,
            "aspect_ratio": "16:9 Widescreen" if abs((width_pt / max(1.0, height_pt)) - (16.0 / 9.0)) < 0.08 else "Custom",
        },
        "fonts": fonts_summary,
        "text_colors": [
            {"hex": k, "char_count": v, "samples": text_color_samples.get(k, [])}
            for k, v in text_color_counts.most_common(12)
        ],
        "fill_colors": [{"hex": k, "shape_count": v} for k, v in fill_color_counts.most_common(12)],
        "detected_motifs": {
            "bleed_backdrops_count": len(bleed_backdrops),
            "bleed_backdrops_samples": bleed_backdrops[:8],
        },
        "images_count": len(extracted_images),
        "images": extracted_images,
    }


def format_template_dna_markdown(dna: Dict[str, Any]) -> str:
    """Format the dictionary from `audit_template_dna` into a concise Markdown report."""
    dims = dna.get("dimensions", {})
    lines = [
        f"# Style DNA Report: `{Path(dna.get('source_file', '')).name}`",
        "",
        f"- **Format**: `{dna.get('format', '').upper()}` ({dna.get('total_slides', 0)} slides)",
        f"- **Canvas Size**: `{dims.get('width_pt')} x {dims.get('height_pt')} pt` (`{dims.get('width_inches')} x {dims.get('height_inches')} in`, {dims.get('aspect_ratio')})",
        "",
        "## 1. Typography DNA",
        "| Font Family | Character Count | Installed in Windows | Sizes (pt) |",
        "| --- | --- | --- | --- |",
    ]
    for f in dna.get("fonts", []):
        sizes_str = ", ".join(str(s) for s in f.get("distinct_sizes_pt", [])) or "N/A"
        inst_str = "Yes" if f.get("installed_in_windows") else "**NO (Run `font-sync`)**"
        lines.append(f"| `{f.get('family')}` | {f.get('char_count')} | {inst_str} | {sizes_str} |")

    lines.extend([
        "",
        "## 2. Dominant Text Colors",
        "| Hex Color | Char Count | Sample Text |",
        "| --- | --- | --- |",
    ])
    for tc in dna.get("text_colors", []):
        samp = " / ".join(tc.get("samples", []))
        lines.append(f"| `{tc.get('hex')}` | {tc.get('char_count')} | {samp} |")

    lines.extend([
        "",
        "## 3. Dominant Shape Fill Colors",
        "| Hex Color | Shape Count |",
        "| --- | --- |",
    ])
    for fc in dna.get("fill_colors", []):
        lines.append(f"| `{fc.get('hex')}` | {fc.get('shape_count')} |")

    motifs = dna.get("detected_motifs", {})
    lines.extend([
        "",
        "## 4. Detected Layout Motifs",
        f"- **Borderless Bleed Backdrops**: `{motifs.get('bleed_backdrops_count', 0)}` detected",
    ])
    for bb in motifs.get("bleed_backdrops_samples", [])[:4]:
        lines.append(f"  - Slide {bb.get('page')}: fill `{bb.get('fill_hex')}`, bbox `{bb.get('bbox_pt')} pt`")
    if "minimal_table_grid_pages" in motifs:
        lines.append(f"- **Minimalist Table Grid Slides**: `{motifs.get('minimal_table_grid_pages')}`")
    if "card_free_white_pages" in motifs:
        lines.append(f"- **Card-Free Pure White Slides**: `{motifs.get('card_free_white_pages')}`")
    lines.append(f"- **Embedded Raster Images**: `{dna.get('images_count', 0)}`")

    return "\n".join(lines)


# =====================================================================
# 6. Curated Template Library & Native Slide Cloning Engine
# =====================================================================

def get_templates_dir() -> Path:
    """Return path to `office-powerpoint/templates/`."""
    return Path(__file__).resolve().parent.parent / "templates"


def get_templates_registry() -> Dict[str, Any]:
    """Load `templates/registry.json` if present, or scan `.pptx` files in `templates/`."""
    tpl_dir = get_templates_dir()
    reg_file = tpl_dir / "registry.json"
    if reg_file.is_file():
        try:
            return json.loads(reg_file.read_text(encoding="utf-8"))
        except Exception as exc:
            sys.stderr.write(f"[pptx_helpers] registry read fallback: {exc}\n")
    # Fallback scan
    entries = []
    if tpl_dir.exists():
        for p in sorted(tpl_dir.glob("*.pptx")):
            entries.append({
                "id": p.stem,
                "name": p.stem.replace("-", " ").title(),
                "file": p.name,
                "path": str(p.resolve()),
                "archetypes": {"cover": 1, "content": 2},
            })
    return {"default_template": "hcmut-minimal-canva", "total_templates": len(entries), "templates": entries}


def resolve_template_path(template_id_or_path: str) -> Tuple[Path, Optional[Dict[str, Any]]]:
    """Resolve a template ID (e.g. `hcmut-minimal-canva`) or file path to `(Path, metadata_dict)`."""
    reg = get_templates_registry()
    key = template_id_or_path.strip()
    for entry in reg.get("templates", []):
        if entry.get("id", "").lower() == key.lower() or entry.get("file", "").lower() == key.lower():
            p = Path(entry.get("path") or (get_templates_dir() / entry["file"]))
            if p.is_file():
                return p.resolve(), entry

    candidate = Path(key)
    if candidate.is_file():
        return candidate.resolve(), None

    tpl_candidate = get_templates_dir() / (key if key.endswith(".pptx") else f"{key}.pptx")
    if tpl_candidate.is_file():
        return tpl_candidate.resolve(), None

    raise FileNotFoundError(
        f"Template '{template_id_or_path}' not found. Run `pptx_tool.py templates list` to see available templates."
    )


from pptx_opc_clone import clone_slide_private_parts, patch_slide_chart_data


def duplicate_slide(prs: Presentation, source_slide_index: int):
    """Clone `prs.slides[source_slide_index]` (0-based) onto the end of `prs` with all shapes and images."""
    import copy

    source_slide = prs.slides[source_slide_index]
    new_slide = prs.slides.add_slide(source_slide.slide_layout)

    # Clear auto-generated empty placeholders on the new slide so cloned shapes don't double up
    for shp in list(new_slide.shapes):
        new_slide.shapes._spTree.remove(shp._element)

    rel_map = clone_slide_private_parts(prs, source_slide, new_slide)
    r_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

    for child in source_slide.shapes._spTree:
        tag_local = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag_local in ("nvGrpSpPr", "grpSpPr"):
            continue
        cloned_el = copy.deepcopy(child)
        for elem in cloned_el.iter():
            for attr_k, attr_v in list(elem.attrib.items()):
                if attr_k.startswith(r_ns) and attr_v in rel_map:
                    elem.attrib[attr_k] = rel_map[attr_v]
        new_slide.shapes._spTree.append(cloned_el)

    return new_slide


def delete_slide(prs: Presentation, slide_index: int) -> None:
    """Remove slide at 0-based `slide_index` from `prs`."""
    xml_slides = prs.slides._sldIdLst
    slides = list(xml_slides)
    if 0 <= slide_index < len(slides):
        sldId = slides[slide_index]
        rId = sldId.rId
        xml_slides.remove(sldId)
        try:
            prs.part.drop_rel(rId)
        except Exception:
            return


def replace_shape_text_preserving_style(
    shape,
    new_content: Union[str, Sequence[str]],
    default_font: str = "Calibri",
) -> None:
    """Replace text inside `shape` while preserving the first paragraph's font, size, color, and alignment."""
    if not shape.has_text_frame:
        return
    tf = shape.text_frame
    if not tf.paragraphs:
        tf.text = str(new_content)
        return

    p0 = tf.paragraphs[0]
    r0 = p0.runs[0] if p0.runs else None
    font_name = (r0.font.name if r0 and r0.font.name else p0.font.name) or default_font
    font_size = (r0.font.size if r0 and r0.font.size else p0.font.size)
    font_bold = (r0.font.bold if r0 and r0.font.bold is not None else p0.font.bold)
    font_italic = (r0.font.italic if r0 and r0.font.italic is not None else p0.font.italic)
    font_color = None
    try:
        if r0 and r0.font.color and r0.font.color.rgb:
            font_color = r0.font.color.rgb
        elif p0.font.color and p0.font.color.rgb:
            font_color = p0.font.color.rgb
    except Exception:
        font_color = None
    align = p0.alignment
    space_after = p0.space_after
    line_spacing = p0.line_spacing

    lines = [new_content] if isinstance(new_content, str) else [str(x) for x in new_content]
    tf.clear()
    for idx, line_text in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        if align is not None:
            p.alignment = align
        if space_after is not None:
            p.space_after = space_after
        if line_spacing is not None:
            p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line_text
        if font_name:
            r.font.name = font_name
        if font_size:
            r.font.size = font_size
        if font_bold is not None:
            r.font.bold = font_bold
        if font_italic is not None:
            r.font.italic = font_italic
        if font_color is not None:
            r.font.color.rgb = font_color


def build_deck_from_template(
    template_id_or_path: str,
    spec_data: Dict[str, Any],
    output_path: Union[str, Path],
) -> Path:
    """Build a presentation by cloning and populating archetype slides from a `.pptx` template.

    `spec_data` contains `"slides": [...]` where each slide dict can specify:
    - `"archetype"`: named archetype from the template's `registry.json` (e.g. `"cover"`, `"agenda"`,
      `"section_1"`, `"bleed_split_photo"`, `"pure_white_narrative"`, `"photo_plus_white_table"`,
      `"white_table_with_note"`, `"full_schematic"`, `"split_text_diagram"`,
      `"black_bordered_table"`, `"two_col_pros_cons"`, `"thank_you"`) OR `"source_slide"` (1-based int).
    - `"title"`, `"subtitle"`, `"course_title"`, `"students"`, `"lecturer"`, `"date"`, `"pagenum"`
    - `"items"` / `"body"`: list of bullet strings or natural paragraph tuples/dicts
    - `"bleed_items"`: list of bullet strings placed inside the `#FFF1A8` bleed backdrop (`tpl_bleed_text`)
    - `"agenda"`: list of up to 5 agenda row titles (`tpl_agenda_1` .. `tpl_agenda_5`)
    - `"left_header"`, `"left_items"`, `"right_header"`, `"right_items"` (for 2-column slides)
    - `"headers"`, `"rows"` (for table slides `tpl_table`)
    - `"image"` (path to image to replace `tpl_photo`), plus optional `"crop_top_ratio"`
    - `"note"` (bottom summary callout `tpl_note`) and `"notes"` (speaker notes)
    """
    tpl_path, tpl_meta = resolve_template_path(template_id_or_path)
    archetype_map: Dict[str, int] = (tpl_meta or {}).get("archetypes", {})

    prs = Presentation(str(tpl_path))
    seed_count = len(prs.slides)
    slides_spec = spec_data.get("slides", [])
    if not slides_spec:
        raise ValueError("Template build specification must contain at least one slide in 'slides'.")

    # Ensure fonts used by the template are installed in Windows
    tpl_fonts = (tpl_meta or {}).get("fonts", ["Calibri"])
    default_font = next((f for f in tpl_fonts if f and f != "Inherited"), "Calibri")
    slide_h_in = float(prs.slide_height) / 914400.0
    font_scale = slide_h_in / 7.5
    ensure_google_fonts([f for f in tpl_fonts if f and f != "Inherited"])

    for s_idx, s_spec in enumerate(slides_spec, start=1):
        arch = str(s_spec.get("archetype", s_spec.get("layout", "pure_white_narrative"))).lower().strip()
        src_1based = s_spec.get("source_slide")
        if not src_1based:
            # Map common layout aliases to template archetypes
            alias_map = {
                "title": "cover",
                "section": "section_1",
                "bleed": "bleed_split_photo",
                "content": "pure_white_narrative",
                "bullets": "pure_white_narrative",
                "table": "white_table_with_note",
                "split": "two_col_pros_cons",
                "comparison": "two_col_pros_cons",
                "figure": "full_schematic",
                "diagram": "split_text_diagram",
            }
            mapped_arch = alias_map.get(arch, arch)
            src_1based = archetype_map.get(mapped_arch) or archetype_map.get(arch) or min(2, seed_count)

        src_0based = max(0, min(seed_count - 1, int(src_1based) - 1))
        slide = duplicate_slide(prs, src_0based)

        # Index shapes on the cloned slide by name
        named_shapes = {sh.name: sh for sh in slide.shapes if sh.name}

        # 1. Populate text shapes by semantic name
        field_to_shape = [
            ("title", "tpl_title"),
            ("subtitle", "tpl_subtitle"),
            ("course_title", "tpl_course_title"),
            ("students", "tpl_students"),
            ("lecturer", "tpl_lecturer"),
            ("date", "tpl_date"),
            ("note", "tpl_note"),
            ("left_header", "tpl_left_header"),
            ("right_header", "tpl_right_header"),
            ("citation", "tpl_citation"),
            ("footer", "tpl_footer"),
        ]
        slide_font = str(s_spec.get("font_name", default_font))
        for field_key, shape_name in field_to_shape:
            if field_key in s_spec and s_spec[field_key] is not None and shape_name in named_shapes:
                replace_shape_text_preserving_style(named_shapes[shape_name], s_spec[field_key], default_font=slide_font)

        # Fallback if template doesn't use `tpl_title` naming (e.g. external GitHub templates)
        if "title" in s_spec and s_spec["title"] and "tpl_title" not in named_shapes:
            for sh in slide.shapes:
                if sh.has_text_frame and ("title" in sh.name.lower() or sh == slide.shapes[0]):
                    replace_shape_text_preserving_style(sh, s_spec["title"], default_font=slide_font)
                    break

        # Page number
        pagenum_val = s_spec.get("pagenum", s_idx)
        if "tpl_pagenum" in named_shapes and pagenum_val is not None:
            replace_shape_text_preserving_style(named_shapes["tpl_pagenum"], str(pagenum_val), default_font=slide_font)

        # Agenda items (1..5)
        agenda_items = s_spec.get("agenda", [])
        for a_idx, a_text in enumerate(agenda_items[:5], start=1):
            sh_name = f"tpl_agenda_{a_idx}"
            if sh_name in named_shapes:
                replace_shape_text_preserving_style(named_shapes[sh_name], str(a_text), default_font=slide_font)

        # Body items (`tpl_body`, `tpl_bleed_text`, `tpl_left_body`, `tpl_right_body`)
        for items_key, target_sh_name in [
            ("items", "tpl_body"),
            ("body", "tpl_body"),
            ("bleed_items", "tpl_bleed_text"),
            ("left_items", "tpl_left_body"),
            ("right_items", "tpl_right_body"),
        ]:
            val = s_spec.get(items_key)
            if not val:
                continue
            if target_sh_name in named_shapes:
                old_sh = named_shapes[target_sh_name]
                # If items contain structured tuples/dicts, replace textbox using add_natural_paragraphs at exact bbox
                if isinstance(val, list) and any(isinstance(x, (tuple, list, dict)) for x in val):
                    x_pt, y_pt, w_pt, h_pt = old_sh.left.pt, old_sh.top.pt, old_sh.width.pt, old_sh.height.pt
                    slide.shapes._spTree.remove(old_sh._element)
                    new_box = add_natural_paragraphs(
                        slide, x_pt, y_pt, w_pt, h_pt, val,
                        font_name=slide_font,
                        default_size_pt=float(s_spec.get("body_size_pt", round(16.0 * font_scale, 1))),
                    )
                    new_box.name = target_sh_name
                    named_shapes[target_sh_name] = new_box
                else:
                    lines = [
                        (x if str(x).lstrip().startswith(("•", "-", "+")) else f"•  {x}")
                        for x in (val if isinstance(val, list) else [val])
                    ]
                    replace_shape_text_preserving_style(old_sh, lines, default_font=slide_font)
            else:
                sys.stderr.write(
                    f"[WARN][TemplateBuild] Slide {s_idx} (archetype={arch!r}): dropped field {items_key!r} — "
                    f"no matching shape {target_sh_name!r} on cloned template slide.\n"
                )

        # Table replacement (`tpl_table`)
        if "headers" in s_spec and "rows" in s_spec:
            if "tpl_table" in named_shapes:
                old_tbl_sh = named_shapes["tpl_table"]
                x_pt, y_pt, w_pt, h_pt = old_tbl_sh.left.pt, old_tbl_sh.top.pt, old_tbl_sh.width.pt, old_tbl_sh.height.pt
                slide.shapes._spTree.remove(old_tbl_sh._element)
                border_hex = s_spec.get("border_hex", "000000" if "black" in arch else "D9D9D9")
                border_w = float(s_spec.get("border_width_pt", 1.5 if border_hex == "000000" else 0.75))
                new_tbl = add_minimal_table(
                    slide, x_pt, y_pt, w_pt, h_pt,
                    headers=s_spec["headers"],
                    rows=s_spec["rows"],
                    col_widths_pt=s_spec.get("col_widths_pt"),
                    font_name=slide_font,
                    header_size_pt=float(s_spec.get("header_size_pt", round(14.0 * font_scale, 1))),
                    body_size_pt=float(s_spec.get("body_size_pt", round(13.0 * font_scale, 1))),
                    border_hex=border_hex,
                    border_width_pt=border_w,
                )
                new_tbl.name = "tpl_table"
            else:
                sys.stderr.write(
                    f"[WARN][TemplateBuild] Slide {s_idx} (archetype={arch!r}): dropped field 'headers'/'rows' — "
                    "no matching shape 'tpl_table' on cloned template slide.\n"
                )
        elif "headers" in s_spec or "rows" in s_spec:
            if "tpl_table" not in named_shapes:
                sys.stderr.write(
                    f"[WARN][TemplateBuild] Slide {s_idx} (archetype={arch!r}): dropped partial table fields — "
                    "no matching shape 'tpl_table' on cloned template slide.\n"
                )

        # Image replacement (`tpl_photo`)
        img_file = s_spec.get("image")
        if img_file:
            if "tpl_photo" not in named_shapes:
                sys.stderr.write(
                    f"[WARN][TemplateBuild] Slide {s_idx} (archetype={arch!r}): dropped field 'image' — "
                    "no matching shape 'tpl_photo' on cloned template slide.\n"
                )
            elif Path(img_file).is_file():
                old_pic = named_shapes["tpl_photo"]
                x_pt, y_pt, w_pt, h_pt = old_pic.left.pt, old_pic.top.pt, old_pic.width.pt, old_pic.height.pt
                slide.shapes._spTree.remove(old_pic._element)
                new_pic = add_pic_fit(
                    slide, img_file, x_pt, y_pt, w_pt, h_pt,
                    crop_top_ratio=float(s_spec.get("crop_top_ratio", 0.0)),
                    crop_bottom_ratio=float(s_spec.get("crop_bottom_ratio", 0.0)),
                )
                if new_pic:
                    new_pic.name = "tpl_photo"

        if s_spec.get("chart"):
            patch_slide_chart_data(slide, s_spec["chart"])

        # Speaker notes
        notes_val = s_spec.get("notes")
        if notes_val:
            slide.notes_slide.notes_text_frame.text = str(notes_val).strip()

    # Delete the original seed template slides (0 .. seed_count - 1)
    for _ in range(seed_count):
        delete_slide(prs, 0)

    return save_pptx_safe(prs, output_path)


def fetch_image_safe(
    url: str,
    out_path: Union[str, Path],
    referer: Optional[str] = None,
    timeout: int = 15,
) -> Dict[str, Any]:
    """Download an image URL with browser headers and magic-byte validation (guards against 403/HTML error pages)."""
    import ssl
    import urllib.error
    import urllib.parse
    import urllib.request

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    parsed = urllib.parse.urlparse(url)
    ref = referer or f"{parsed.scheme}://{parsed.netloc}/"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Referer": ref,
    }
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            data = resp.read()
    except urllib.error.HTTPError as exc:
        return {"ok": False, "path": "", "status": exc.code, "error": f"HTTP {exc.code}: {exc.reason}", "url": url}
    except Exception as exc:
        return {"ok": False, "path": "", "status": 0, "error": str(exc), "url": url}

    # Validate image magic bytes (PNG, JPEG, GIF, WEBP, BMP) so HTML 403/captcha pages are never saved as images
    magic_ok = (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or data.startswith((b"GIF87a", b"GIF89a"))
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
        or data.startswith(b"BM")
    )
    if not magic_ok or len(data) < 64:
        return {
            "ok": False,
            "path": "",
            "status": status,
            "error": "Downloaded payload failed image magic-byte check (likely HTML/error page).",
            "url": url,
        }

    dest.write_bytes(data)
    return {"ok": True, "path": str(dest), "status": status, "bytes": len(data), "url": url}
