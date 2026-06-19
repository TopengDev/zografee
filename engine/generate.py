#!/usr/bin/env python3
"""zografee engine — high-level generation patterns (built on gemini.py).

The cost-smart pipeline validated 2026-06-15:
  ideate()  -> N cheap flash variants to pick from
  finalize()-> Nano-Banana-Pro 4K re-render of the CHOSEN variant (true detail)
  refine()  -> flash image-edit pass (preserve design, polish)
"""
import os
import gemini


def ideate(base_prompt, outdir, n=3, variations=None, aspect="3:4",
           model=gemini.FLASH, prefix="var"):
    """Generate N ideation variants (cheap). Returns list of paths."""
    os.makedirs(outdir, exist_ok=True)
    variations = variations or [""] * n
    paths = []
    for i in range(n):
        extra = variations[i] if i < len(variations) else ""
        out = os.path.join(outdir, f"{prefix}-{chr(65 + i)}.png")
        gemini.generate(base_prompt + ((" " + extra) if extra else ""), out,
                        model=model, aspect=aspect)
        paths.append(out)
    return paths


def finalize(chosen_png, instruction, out, aspect="3:4", size="4K", model=gemini.PRO):
    """Re-render the chosen variant at native hi-res (preserves design + text)."""
    return gemini.edit(chosen_png, instruction, out, model=model, aspect=aspect, size=size)


def refine(image, instruction, out, aspect="3:4", model=gemini.FLASH):
    """Image-edit polish pass (keep composition, fix details)."""
    return gemini.edit(image, instruction, out, model=model, aspect=aspect)


# canonical instruction used for the hi-res final pass (keeps design + exact text)
FINALIZE_INSTRUCTION = (
    "Reproduce THIS image at the HIGHEST resolution with crisp, clean, detailed artwork. "
    "Keep the EXACT same composition, every element, and ALL text correctly spelled and unchanged. "
    "Keep the same palette and texture. Do NOT change the design — only maximize resolution, "
    "sharpness and fine detail."
)
