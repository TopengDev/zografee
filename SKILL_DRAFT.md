# zografee — SKILL SPEC (Step-2 grounded; codification-ready)

> **Status:** Step 2 DONE — grounded across **6 real posters / 5 distinct styles**
> (illustrated · editorial-light · dark-glow · duotone · gritty-halftone · editorial-collage).
> Architecture is settled and *simpler* than the original draft. Ready to codify as
> `/zografee` (Step 3) whenever Christopher wants.

## Purpose
Reference-driven, taste-converging generation of **high-quality static content**.
One microtool in a planned larger autonomous content + publishing framework.
**North star: converge to Christopher's taste** (his decisions = ground truth;
engagement metrics, if ever used, are informational only — never override taste).

## The flow (every static-content request)
0. **Intake + triage** — medium, platform → dimensions (`lib/presets.py`), purpose, brand, copy intent, facets.
1. **Reference** — EITHER:
   - **Auto-source:** `engine/source_refs.py` (browser: Dribbble/Behance; direct-CDP-WS extraction is the robust path) → **CURATION GATE** → present 3–5 board → **PICK gate**.
   - **User-supplied:** Christopher drops a reference → skip the hunt, go to step 2.
   - **Curation gate (relay ONLY if ALL pass):** (1) single self-contained design of the target type (REJECT branding-collateral grids, UI/mockup collages, style guides, diagrams, multi-panel showcases); (2) aesthetically strong; (3) on-brief; (4) unambiguous. **Quality over filling slots.** Never relay raw thumbnails — vet at full size.
2. **Measured analysis** — `engine/analyze_ref.py` + high-zoom + structured `analysis.md`. MEASURE, don't eyeball (see Discipline). Record: exact palette, the typographic-scale spec (block-footprint %s + tier ratios), left-margin alignment, treatment, mood, copy mapping.
3. **Ideate** — `gemini-2.5-flash-image` (cheap) → 2–3 variants from the analysis + brief copy.
4. **PICK gate** — Christopher picks (or requests edits).
5. **Finalize** — `gemini-3-pro-image` @ `imageSize:4K` re-render of the chosen variant (preserves design + exact copy; ~3584×4800). Deliver in correct dimensions.

Every PICK / edit / rejection → `ledger.log_decision(...)` with the **why** (the taste substrate).

## Engine = Gemini Pro (the 2026-06-16 architecture decision)
**`gemini-3-pro-image` (Nano Banana Pro) is THE design-generation engine.** Across 6 posters it nailed dark-glow, gritty halftone-collage, AND a precise editorial cover (two-tone high-contrast serif + star-in-the-O + bitmap statue) — one shot each, **keeping exact supplied copy verbatim every time.**
- Ideate cheap on `gemini-2.5-flash-image`; finalize on `gemini-3-pro-image` 4K.
- Prompt the exact copy + measured palette/style explicitly; pick the best variant.
- All via direct REST (`engine/gemini.py`), retry-on-transient; MCP bypassed.

### Satori — DEMOTED to a narrow branch
`render_satori.mjs` (+ the ImageMagick stage tricks) is **NOT** the creative path. It is kept ONLY for **programmatic templating**: stamping the SAME fixed layout N× with swapped data/copy (price-card per product, personalized poster per user, exact brand-spec template). That's *data→layout at scale*, deterministic + free per render — a different job than reference→art. The old "Satori for exact type/copy" rule is obsolete (Pro handles both).
> Mental model: **Gemini Pro = the designer · Satori = the print shop.**

## The measured-analysis discipline (what survives, hard-won)
Applies to ANALYSIS + verification (not to a build). Vision perceives semantically/low-res; design is metric — so measure.
- **Palette:** exact hex via `analyze_ref.py` (caught warm-cream vs the real cool off-white; off-black vs pure black).
- **Proportion = BLOCK FOOTPRINT + space-fill + structure**, not a single cap-height ratio. Measure each text block's % of canvas + tier ratios; replicate structural tricks (e.g. wrapping a long hero word to dominate). Reference scales can be extreme (dominant headline, fine-print body).
- **Alignment is measured too:** every element's left-edge x (usually one shared margin); inline marker rows vertically centered on one axis.
- **NEVER trust a measurement without viewing the trimmed crop** — `threshold+trim` silently returns crop-box height / catches multiple lines.
- **Compare sizes at NATIVE scale** (both images on one canvas, crops shown without resizing) — the only reliable size check.
- **Verify the output against the reference** (sample bg/colors, native-scale side-by-side) before declaring done.

## Facets (taste is contextual, not global)
`{content_type, brand, audience, platform, style_tags[]}`. Presets emerge per facet.

## Per-job structure
`jobs/<slug>/` → `brief` + `refs/` + `analysis.md` + `assets/` + `finals/` + `decisions.jsonl`.

## Autonomy roadmap (earned, not switched)
1. **Instrument** (DONE) — log every decision + why (ledger now holds 14 real records).
2. **Seed** the taste profile from existing memory (feedback/brand/design).
3. **Shadow judge** — LLM-vision critic predicts the pick behind the human gate; track agreement %.
4. **Graduated autonomy** — per content_type, flip the gate once agreement clears ~85%; below-confidence escalates; hard brand/quality rules auto-reject.
5. **Consolidation ("dream")** — scheduled pass maintains taste profile + craft playbook; recency-weighted + small exploration budget (taste is a moving target).

## Engine inventory
- `engine/gemini.py` — Gemini client (key resolve, generate, edit/finalize, retries). **primary**
- `engine/generate.py` — ideate / finalize(Pro 4K) / refine. **primary**
- `engine/analyze_ref.py` — measured palette, tonal field, grain, `typographic_scale()`, `tier_height()`. **primary**
- `engine/source_refs.py` — browser reference sourcing. **primary**
- `engine/imageutil.py` — ImageMagick (duotone, knockout, upscale, dither). **support**
- `engine/fetch_fonts.py` — Google/Fontshare fonts. **templating-only now**
- `engine/render_satori.mjs` + `lib/presets.py` — Satori renderer. **templating-only branch**
- `ledger/` — decision ledger (taste substrate).

## Grounded vs TBD
- **Grounded (6 jobs):** the Gemini-Pro flow, measured-analysis + verification discipline, curation gate, ledger, per-job structure, 4K finalize, cost-smart flash→Pro.
- **TBD:** the shadow judge + graduated autonomy (needs more accumulated ledger data); the templating branch (build when a real data→layout-at-scale job appears).
