"""Dataset preparation scaffold.

Produces the train/val CSV manifests the training script expects. Replace
``iter_listings`` with a loader for your real catalogue (e.g. an export of product
images + titles + descriptions, with a genuine/fraudulent label).

Usage:
    python -m scripts.download_data --out data
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def iter_listings():
    """Yield (image_path, title, description, label).

    Stub: point this at your catalogue export. ``label`` is 1 for genuine listings and
    0 for known mismatched/fraudulent ones (used for evaluation; the contrastive loss
    itself only needs genuine pairs).
    """
    raise NotImplementedError(
        "Implement iter_listings() to yield your (image_path, title, description, label)."
    )


def write_manifest(rows, out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["image_path", "title", "description", "label"])
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--val-split", type=float, default=0.1)
    args = parser.parse_args()

    rows = list(iter_listings())
    split = int(len(rows) * (1 - args.val_split))
    write_manifest(rows[:split], args.out / "train.csv")
    write_manifest(rows[split:], args.out / "val.csv")
    print(f"Wrote {split} train / {len(rows) - split} val rows to {args.out}")


if __name__ == "__main__":
    main()
