"""One Gradio theme for the whole app: the design tokens of design/DESIGN_NOTES.md as theme variables (light and dark identical: the app is dark only).
Everything the old tabs use (buttons, inputs, dropdowns, checkboxes, tables, accordions, tabs) inherits it. Detail CSS is static/shell.css."""
import os
import gradio as gr

T = dict(bg="#171614", rail="#141311", raise_="#1e1c19", sunk="#12110f", pop="#242220", line="rgba(255,244,228,.08)", line2="rgba(255,244,228,.14)", text="#ebe6dd", mute="#aea89b",
         faint="#948e82", clay="#d08a5c", clay2="#e6b48f", ok="#93b57a", warn="#d6a24a", bad="#d4695a")
CLAY = gr.themes.Color(c50="#fbf1e9", c100="#f4dcc9", c200="#ecc6a7", c300="#e6b48f", c400="#dba173", c500="#d08a5c", c600="#b87348", c700="#96593a", c800="#6f4330", c900="#4a2d21", c950="#2e1b14", name="clay")
NEUTRAL = gr.themes.Color(c50="#ebe6dd", c100="#d8d2c7", c200="#aea89b", c300="#948e82", c400="#6d685f", c500="#4f4b44", c600="#37342f", c700="#2a2825", c800="#242220", c900="#1e1c19", c950="#171614", name="warmgrey")
FONT = ["Inter", "SF Pro Text", "Segoe UI", "system-ui", "sans-serif"]
MONO = ["JetBrains Mono", "SF Mono", "ui-monospace", "DejaVu Sans Mono", "monospace"]


def theme():
    t = gr.themes.Base(primary_hue=CLAY, neutral_hue=NEUTRAL, font=FONT, font_mono=MONO, radius_size=gr.themes.sizes.radius_md, text_size=gr.themes.sizes.text_md)
    v = {
        "body_background_fill": T["bg"], "body_text_color": T["text"], "body_text_color_subdued": T["mute"],
        "background_fill_primary": T["raise_"], "background_fill_secondary": T["sunk"],
        "border_color_primary": T["line2"], "border_color_accent": T["clay"], "border_color_accent_subdued": T["line2"],
        "block_background_fill": T["raise_"], "block_border_color": T["line"], "block_border_width": "1px", "block_radius": "12px", "block_shadow": "none",
        "block_label_background_fill": "transparent", "block_label_text_color": T["mute"], "block_label_text_size": "12px", "block_label_text_weight": "500", "block_label_border_width": "0px",
        "block_title_text_color": T["mute"], "block_title_text_size": "12px", "block_title_text_weight": "500",
        "block_info_text_color": T["faint"],
        "panel_background_fill": T["raise_"], "panel_border_color": T["line"],
        "input_background_fill": T["sunk"], "input_background_fill_focus": T["sunk"], "input_background_fill_hover": T["sunk"], "input_border_color": T["line2"],
        "input_border_color_focus": T["clay"], "input_border_color_hover": "rgba(255,244,228,.28)", "input_border_width": "1px", "input_shadow": "none", "input_shadow_focus": "0 0 0 2px rgba(208,138,92,.25)",
        "button_primary_background_fill": T["clay"], "button_primary_background_fill_hover": T["clay2"], "button_primary_border_color": T["clay"], "button_primary_border_color_hover": T["clay2"],
        "button_primary_text_color": "#1a1209", "button_primary_text_color_hover": "#1a1209", "button_primary_shadow": "none",
        "button_secondary_background_fill": T["pop"], "button_secondary_background_fill_hover": "#2c2926", "button_secondary_border_color": T["line2"], "button_secondary_border_color_hover": "rgba(255,244,228,.28)",
        "button_secondary_text_color": T["text"], "button_secondary_text_color_hover": T["text"], "button_secondary_shadow": "none",
        "button_cancel_background_fill": "rgba(212,105,90,.12)", "button_cancel_background_fill_hover": "rgba(212,105,90,.2)", "button_cancel_border_color": "rgba(212,105,90,.5)", "button_cancel_border_color_hover": T["bad"],
        "button_cancel_text_color": T["bad"], "button_cancel_text_color_hover": T["bad"],
        "checkbox_background_color": T["sunk"], "checkbox_background_color_selected": T["clay"], "checkbox_border_color": T["line2"], "checkbox_border_color_selected": T["clay"], "checkbox_border_color_focus": T["clay"],
        "checkbox_label_background_fill": "transparent", "checkbox_label_background_fill_hover": "transparent", "checkbox_label_background_fill_selected": "transparent", "checkbox_label_border_color": "transparent",
        "checkbox_label_border_color_hover": "transparent", "checkbox_label_text_color": T["text"], "checkbox_label_text_color_selected": T["text"], "checkbox_check": "none",
        "slider_color": T["clay"], "color_accent": T["clay"], "color_accent_soft": "rgba(208,138,92,.14)",
        "link_text_color": T["clay2"], "link_text_color_hover": T["clay"], "link_text_color_active": T["clay2"], "link_text_color_visited": T["clay2"],
        "code_background_fill": T["sunk"], "error_background_fill": "rgba(212,105,90,.12)", "error_border_color": "rgba(212,105,90,.5)", "error_text_color": T["bad"],
        "table_border_color": T["line"], "table_even_background_fill": T["raise_"], "table_odd_background_fill": "#1a1815", "table_row_focus": "rgba(208,138,92,.10)", "table_text_color": T["text"], "table_radius": "8px",
        "accordion_text_color": T["text"], "shadow_drop": "none", "shadow_drop_lg": "0 12px 36px rgba(0,0,0,.45)",
    }
    both = {}
    for k, val in v.items():
        both[k] = val
        both[k + "_dark"] = val
    ok = {k: x for k, x in both.items() if hasattr(t, k)}
    return t.set(**ok)


def css():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "shell.css"), encoding="utf-8") as f:
        return f.read()
