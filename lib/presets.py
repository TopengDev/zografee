"""zografee — platform dimension presets + engine routing.

GROUNDED across 6 real posters / 5 styles; codified into the /zografee skill.
Gemini aspectRatio enum (validated subset): 1:1, 3:4, 4:3, 4:5, 9:16, 16:9, 2:3, 3:2.
"""

# platform -> output spec
DIMENSIONS = {
    "ig_post":      {"px": (1080, 1080), "aspect": "1:1"},
    "ig_portrait":  {"px": (1080, 1350), "aspect": "4:5"},
    "ig_story":     {"px": (1080, 1920), "aspect": "9:16"},
    "x_post":       {"px": (1600, 900),  "aspect": "16:9"},
    "og_image":     {"px": (1200, 630),  "aspect": "1.91:1"},
    "poster_3x4":   {"px": (1200, 1600), "aspect": "3:4"},
    "poster_a3":    {"px": (3508, 4961), "aspect": "3:4",
                     "note": "A-series portrait ~A3@300dpi; reach via Pro 4K (3584x4800) then fit"},
}

# ENGINE ROUTING — settled 2026-06-16: Gemini Pro is THE design engine for all
# reference-driven creative generation. Satori is demoted to a templating-only
# branch (same fixed layout x swapped data at scale). Designer vs print-shop.
ENGINE = {
    "creative": {"engine": "gemini-pro",
                 "note": "ALL reference-driven design: flash ideate -> Christopher picks -> Pro 4K final"},
    "templating": {"engine": "satori",
                   "note": "ONLY for deterministic data->layout at scale (price-card/product, personalized/user, brand-spec template)"},
}

# model policy (cost-smart): cheap flash to ideate, Nano Banana Pro 4K for the final
MODELS = {
    "ideate": "gemini-2.5-flash-image",
    "final":  "gemini-3-pro-image",   # imageSize 4K -> ~3584x4800 @ 3:4
    "final_size": "4K",
}

# fonts: relevant to the Satori TEMPLATING branch only (Gemini gen needs no font files).
FONT_SOURCES = [
    "google-fonts (WOFF via old-FF-UA CSS2 trick; Satori-compatible)",
    "fontshare (free premium display: Clash Display, General Sans; TTF via /v2/fonts/download zip)",
]
