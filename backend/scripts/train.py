"""Training scaffold for the Eco-Integrity dual-tower model.

This wires the contrastive alignment objective that teaches the two towers to agree on
consistent (image, text) pairs and disagree on mismatched ones. Run on a Python <= 3.12
environment with ``backend/requirements-ml.txt`` installed (GPU strongly recommended).

Expected dataset layout (see ``download_data.py``):

    data/
      train.csv   # columns: image_path, title, description, label  (label: 1=genuine)
      val.csv

Usage:
    python -m scripts.train --data data --epochs 5 --batch-size 32 \
        --out artifacts/dual_tower.keras
"""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train the dual-tower multimodal model.")
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, default=Path("artifacts/dual_tower.keras"))
    p.add_argument("--epochs", type=int, default=5)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--image-size", type=int, default=224)
    p.add_argument("--embedding-dim", type=int, default=256)
    p.add_argument("--text-preset", default="deberta_v3_base_en")
    return p.parse_args()


def build_dataset(csv_path: Path, image_size: int, batch_size: int):
    import pandas as pd
    import tensorflow as tf

    df = pd.read_csv(csv_path)

    def _load(row_image, row_text):
        raw = tf.io.read_file(row_image)
        img = tf.io.decode_image(raw, channels=3, expand_animations=False)
        img = tf.image.resize(img, (image_size, image_size)) / 255.0
        return {"image": img, "text": row_text}

    images = df["image_path"].astype(str).tolist()
    texts = (df["title"].fillna("") + ". " + df["description"].fillna("")).tolist()
    ds = tf.data.Dataset.from_tensor_slices((images, texts))
    ds = ds.map(_load, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.shuffle(2048).batch(batch_size).prefetch(tf.data.AUTOTUNE)
    return ds


def main() -> None:
    args = parse_args()

    import keras
    import tensorflow as tf

    from app.ml.model import DualTowerConfig, build_dual_tower_model, contrastive_loss

    cfg = DualTowerConfig(
        text_encoder_preset=args.text_preset,
        image_size=args.image_size,
        embedding_dim=args.embedding_dim,
    )
    model = build_dual_tower_model(cfg)
    loss_fn = contrastive_loss()
    optimizer = keras.optimizers.AdamW(learning_rate=args.lr)

    train_ds = build_dataset(args.data / "train.csv", args.image_size, args.batch_size)

    @tf.function
    def train_step(batch):
        with tf.GradientTape() as tape:
            out = model(batch, training=True)
            loss = loss_fn(out["image_embedding"], out["text_embedding"])
        grads = tape.gradient(loss, model.trainable_variables)
        optimizer.apply_gradients(zip(grads, model.trainable_variables))
        return loss

    for epoch in range(args.epochs):
        running = 0.0
        steps = 0
        for batch in train_ds:
            running += float(train_step(batch))
            steps += 1
        print(f"epoch {epoch + 1}/{args.epochs}  contrastive_loss={running / max(steps,1):.4f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    model.save(args.out)
    print(f"Saved dual-tower model → {args.out}")


if __name__ == "__main__":
    main()
