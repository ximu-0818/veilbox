"""Injects VeilBox minimalist dark browser skin (userChrome.css) into Camoucat profiles."""

from __future__ import annotations

from pathlib import Path

from .models import BoxProfile

USER_CHROME_TEMPLATE = """/* VeilBox Minimalist Privacy Browser Theme — auto-injected per profile */
:root {{
  --toolbar-bgcolor: #0c1017 !important;
  --toolbar-color: #e6edf3 !important;
  --lwt-accent-color: #080a0f !important;
  --lwt-text-color: #e6edf3 !important;
  --tab-selected-bgcolor: #141a24 !important;
  --tab-selected-textcolor: #f0f6fc !important;
  --toolbar-field-background-color: #121720 !important;
  --toolbar-field-color: #edf2f7 !important;
  --toolbar-field-border-color: #222b3a !important;
  --toolbar-field-focus-background-color: #0e131b !important;
  --toolbar-field-focus-border-color: {accent} !important;
  --chrome-content-separator-color: #1b2331 !important;
  --arrowpanel-background: #111620 !important;
  --arrowpanel-color: #e6edf3 !important;
  --arrowpanel-border-color: #243044 !important;
}}

/* Strip default Mozilla account / Pocket / clutter chrome for a clean dedicated browser feel */
#fxa-toolbar-menu-button,
#save-to-pocket-button,
#firefox-view-button,
#alltabs-button,
.titlebar-spacer[type="pre-tabs"] {{
  display: none !important;
}}

/* Crisp unified tab bar */
#TabsToolbar {{
  background-color: #080a0f !important;
  padding-left: 6px !important;
}}

.tab-background[selected="true"] {{
  background: #141a24 !important;
  border: 1px solid #243044 !important;
  box-shadow: none !important;
}}

/* Subtle VeilBox ASCII-only profile badge pinned inside the URL bar (zero CJK tofu risk) */
#urlbar-container::before {{
  content: "{badge_text}";
  display: inline-flex;
  align-items: center;
  margin-right: 8px;
  padding: 2px 9px;
  border-radius: 5px;
  font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: {accent};
  background: rgba(16, 185, 129, 0.11);
  border: 1px solid rgba(16, 185, 129, 0.32);
  white-space: nowrap;
  align-self: center;
  flex-shrink: 0;
}}

#nav-bar {{
  background-color: #0c1017 !important;
  border-bottom: 1px solid #1b2331 !important;
  box-shadow: none !important;
}}

#urlbar-background {{
  border-radius: 7px !important;
}}
"""


def _ascii_safe(text: str, fallback: str) -> str:
    cleaned = "".join(ch for ch in text if 32 <= ord(ch) < 127 and ch not in {'"', "\\"}).strip()
    return cleaned or fallback


def inject_browser_skin(profile_dir: Path, box: BoxProfile) -> None:
    """Write chrome/userChrome.css inside the Camoucat profile dir for unified VeilBox look."""
    chrome_dir = profile_dir / "chrome"
    chrome_dir.mkdir(parents=True, exist_ok=True)

    accent = box.color if box.color.startswith("#") else "#10b981"
    safe_tag = _ascii_safe(box.tag or box.locale_font.primary_locale, "ISOLATED")
    tz_short = _ascii_safe(
        box.locale_font.timezone.split("/")[-1].replace("_", " ") if box.locale_font.timezone else "UTC",
        "UTC",
    )
    ephemeral_mark = " / TEMP" if box.ephemeral else ""
    badge = f"VEILBOX | {safe_tag} | {tz_short}{ephemeral_mark}"

    css = USER_CHROME_TEMPLATE.format(accent=accent, badge_text=badge)
    (chrome_dir / "userChrome.css").write_text(css, encoding="utf-8")
