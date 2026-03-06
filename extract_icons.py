"""
extract_icons.py
----------------
Opens set1.jpeg and set2.jpeg, auto-detects the grid separators,
crops each icon cell, and saves them to the 'icons/' sub-folder.

Output file naming:  icons/set1_r1c1.png,  icons/set1_r1c2.png, …
"""

import os
import numpy as np
from PIL import Image

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
OUT_DIR   = os.path.join(BASE_DIR, "icons")
os.makedirs(OUT_DIR, exist_ok=True)

# ── Helpers ─────────────────────────────────────────────────────────────────

def cluster(indices: np.ndarray, gap: int = 5):
    """Return the centroid of each run of consecutive indices."""
    if len(indices) == 0:
        return []
    groups, cur = [], [int(indices[0])]
    for idx in indices[1:]:
        if idx - cur[-1] <= gap:
            cur.append(int(idx))
        else:
            groups.append(cur)
            cur = [int(idx)]
    groups.append(cur)
    return [int(round(sum(g) / len(g))) for g in groups]


def find_separators(arr_1d: np.ndarray, threshold_pct: float = 0.02):
    """Find positions where variance is below threshold_pct * max."""
    thresh = arr_1d.max() * threshold_pct
    return cluster(np.where(arr_1d < thresh)[0])


def extract_cells(img_path: str, prefix: str):
    img = Image.open(img_path).convert("RGB")
    arr = np.array(img)
    H, W = arr.shape[:2]

    # ── Find row separators ──────────────────────────────────────────────────
    row_var   = arr.var(axis=1).mean(axis=1)   # per-row mean channel variance
    sep_rows  = find_separators(row_var)
    print(f"\n{prefix}: separator rows  → {sep_rows}")

    # ── Find column separators per row band ──────────────────────────────────
    # Use the first interior band to detect columns
    r0, r1    = sep_rows[0], sep_rows[1]
    band      = arr[r0:r1, :]
    col_var   = band.var(axis=0).mean(axis=1)   # per-column mean channel var
    sep_cols  = find_separators(col_var)
    print(f"{prefix}: separator cols  → {sep_cols}")

    # ── Build cell boundary lists ─────────────────────────────────────────────
    # Separators are the *edges* of cells (the thin white dividers)
    # Cell i occupies  sep[i] … sep[i+1]
    row_bounds = list(zip(sep_rows[:-1], sep_rows[1:]))
    col_bounds = list(zip(sep_cols[:-1], sep_cols[1:]))

    print(f"{prefix}: grid  {len(row_bounds)} rows × {len(col_bounds)} cols  "
          f"= {len(row_bounds) * len(col_bounds)} icons")

    saved = []
    for ri, (y0, y1) in enumerate(row_bounds, start=1):
        for ci, (x0, x1) in enumerate(col_bounds, start=1):
            cell  = img.crop((x0, y0, x1, y1))
            fname = f"{prefix}_r{ri}c{ci}.png"
            fpath = os.path.join(OUT_DIR, fname)
            cell.save(fpath)
            saved.append(fname)

    return saved


# ── Main ─────────────────────────────────────────────────────────────────────

results = {}
for filename, prefix in [("set1.jpeg", "set1"), ("set2.jpeg", "set2")]:
    full_path = os.path.join(BASE_DIR, filename)
    saved = extract_cells(full_path, prefix)
    results[prefix] = saved

print("\n── Saved files ─────────────────────────────────────────────────────")
for prefix, files in results.items():
    print(f"\n{prefix}:")
    for f in files:
        print(f"  icons/{f}")

print(f"\nTotal: {sum(len(v) for v in results.values())} icons saved to '{OUT_DIR}'")
