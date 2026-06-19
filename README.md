# zografee

Reference-driven, taste-converging **static content generation** engine.
(Greek *zographos*, "painter".) One microtool in a planned larger autonomous
content + multi-platform publishing framework. **North star: converge to
Christopher's taste.**

> Build status: **SHADOW JUDGE LIVE** — engine + ledger (Step 1), grounded across 7 posters / 5
> styles (Step 2), codified as the `/zografee` skill at `~/.claude/skills/zografee/`
> (Step 3), and a **shadow-mode taste judge** built + baselined (Step 4 — `judge/`). Settled
> architecture: **Gemini Pro (Nano Banana Pro) is THE design engine; Satori is demoted to a
> templating-only branch.** The judge (`judge/shadow.py`, Claude Sonnet vision) predicts
> Christopher's pick behind the human gate and is scored against it (seed backtest 66.7% top1).
> Next: accumulate shadow agreement → graduated per-facet autonomy → "dream" consolidation
> (Step 5). Full spec: `SKILL_DRAFT.md` + the skill's `SKILL.md`.

## Layout
```
zografee/
├── engine/
│   ├── gemini.py        # shared Gemini image client (key resolve, gen, edit, models)
│   ├── generate.py      # ideate (flash) / finalize (Pro 4K) / refine (image-edit)
│   ├── source_refs.py   # reference sourcing (browser route: Dribbble/Behance)
│   ├── fetch_fonts.py   # free Google Fonts -> Satori WOFF (old-FF-UA trick)
│   ├── imageutil.py     # ImageMagick: upscale, alpha-knockout, composite
│   └── render_satori.mjs# generalized Satori renderer (text/layout-led route)
├── ledger/
│   ├── ledger.py        # decision ledger (the taste training substrate)
│   ├── schema.md        # record schema
│   └── decisions.jsonl  # the log (appended every run)
├── judge/               # Step 4 — shadow-mode taste judge (predicts CT's pick, scored vs human)
│   ├── profile.json     # seeded faceted taste profile (reference-fidelity dominant)
│   ├── shadow.py        # Claude Sonnet vision: predict / log_prediction / record_human_pick / stats
│   ├── backtest.py      # replay judge on historical picks (seed baseline 66.7% top1)
│   └── shadow.jsonl     # shadow predictions + agreement log (written as real jobs run)
├── lib/presets.py       # platform dimensions + content-type routing (DRAFT)
├── jobs/<slug>/         # per job: brief.md, refs/, analysis.md, assets/, finals/, decisions.jsonl
├── SKILL_DRAFT.md       # living spec (not frozen)
└── package.json         # satori + @resvg/resvg-js
```

## Quickstart (manual SOP, pre-codification)
```bash
# 1. source a reference board (needs qutebrowser + qb_proxy + agent-browser)
python3 engine/source_refs.py "cozy coffee shop poster" jobs/<slug>/refs 8
#    -> present, Christopher PICKS -> ledger.log_decision(..., phase="reference_pick", why=...)

# 2. ideate finals (cheap flash)
python3 -c "import sys; sys.path.insert(0,'engine'); import generate; \
  generate.ideate('<style+content prompt>', 'jobs/<slug>/assets', n=3)"
#    -> present, Christopher PICKS -> ledger.log_decision(..., phase="final_pick", why=...)

# 3. hi-res final (Nano Banana Pro 4K)
python3 engine/gemini.py edit jobs/<slug>/assets/<chosen>.png "<finalize instruction>" \
  jobs/<slug>/finals/final-4k.png --model pro --size 4K

# fonts (Satori route only)
python3 engine/fetch_fonts.py "family=Caveat:wght@700&family=Inter:wght@400" jobs/<slug>/fonts
# satori compose (Satori route only)
node engine/render_satori.mjs jobs/<slug>/layout.json jobs/<slug>/finals/final.png
```

## Hard dependency notes
- Gemini key resolved from `~/.claude/secrets.env` then `~/.claude.json` (secrets.env has dropped the line before — .claude.json is the reliable source).
- Sourcing needs the qutebrowser/qb_proxy(9222)/agent-browser stack up.
- `magick` (ImageMagick 7) for image utils.
