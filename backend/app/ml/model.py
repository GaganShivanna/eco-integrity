"""Dual-tower multimodal model built on the TensorFlow 3 / KerasHub ecosystem.

The network has two encoders ("towers"):

* **Image tower** — a KerasCV (now KerasHub) convolutional/ViT backbone that turns a
  product photo into a visual feature vector.
* **Text tower** — a KerasNLP **DeBERTa-v3** encoder that turns the listing title +
  description into a semantic feature vector.

Both vectors are projected into a **shared, L2-normalised embedding space** so that the
cosine similarity between them is a direct measure of image/text agreement. A low
similarity ⇒ the picture and the words disagree ⇒ likely fraud.

A lightweight **caption head** decodes the fused multimodal embedding into alt-text
tokens for the accessibility pipeline.

This module is import-safe even when TensorFlow is not installed: the heavy imports are
performed lazily inside :func:`build_dual_tower_model`. The FastAPI service never imports
TF at module load time — see ``app.ml.inference`` for the runtime guard.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DualTowerConfig:
    text_encoder_preset: str = "deberta_v3_base_en"
    image_size: int = 224
    embedding_dim: int = 256
    vocab_size: int = 30000          # caption decoder vocabulary
    max_caption_len: int = 40
    dropout: float = 0.1


def _import_keras():
    """Import keras + keras_hub, tolerating the legacy keras_cv/keras_nlp split."""
    import keras  # noqa: WPS433  (lazy by design)

    try:
        import keras_hub  # the merged KerasCV + KerasNLP distribution
        return keras, keras_hub
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ImportError(
            "keras_hub is required for the real dual-tower model. "
            "Install backend/requirements-ml.txt on Python <= 3.12."
        ) from exc


def build_image_tower(cfg: DualTowerConfig):
    """KerasCV/KerasHub image backbone → projection into the shared space."""
    keras, keras_hub = _import_keras()
    layers = keras.layers

    image_in = keras.Input(
        shape=(cfg.image_size, cfg.image_size, 3), name="image"
    )
    # A pretrained backbone from the KerasCV side of KerasHub.
    backbone = keras_hub.models.Backbone.from_preset(
        "efficientnetv2_b0_imagenet",
        load_weights=True,
    )
    backbone.trainable = False  # freeze for transfer learning by default
    feats = backbone(image_in)
    pooled = layers.GlobalAveragePooling2D(name="image_pool")(feats)
    x = layers.Dense(cfg.embedding_dim * 2, activation="gelu")(pooled)
    x = layers.Dropout(cfg.dropout)(x)
    x = layers.Dense(cfg.embedding_dim, name="image_projection")(x)
    image_embedding = layers.UnitNormalization(name="image_embedding")(x)
    return keras.Model(image_in, image_embedding, name="image_tower")


def build_text_tower(cfg: DualTowerConfig):
    """KerasNLP DeBERTa-v3 encoder → projection into the shared space."""
    keras, keras_hub = _import_keras()
    layers = keras.layers

    # DeBERTa-v3 classifier-less backbone + its matching preprocessor.
    preprocessor = keras_hub.models.DebertaV3Preprocessor.from_preset(
        cfg.text_encoder_preset,
        sequence_length=192,
    )
    backbone = keras_hub.models.DebertaV3Backbone.from_preset(
        cfg.text_encoder_preset
    )
    backbone.trainable = True  # fine-tune the language tower

    text_in = keras.Input(shape=(), dtype="string", name="text")
    tokens = preprocessor(text_in)
    sequence = backbone(tokens)
    # Mean-pool the contextual token embeddings.
    pooled = layers.GlobalAveragePooling1D(name="text_pool")(sequence)
    x = layers.Dense(cfg.embedding_dim * 2, activation="gelu")(pooled)
    x = layers.Dropout(cfg.dropout)(x)
    x = layers.Dense(cfg.embedding_dim, name="text_projection")(x)
    text_embedding = layers.UnitNormalization(name="text_embedding")(x)
    return keras.Model(text_in, text_embedding, name="text_tower")


def build_caption_head(cfg: DualTowerConfig):
    """Decode a fused multimodal embedding into alt-text tokens.

    A compact transformer decoder conditioned on the fused (image⊕text) context. For
    brevity this returns logits over the caption vocabulary; training wiring lives in
    ``scripts/train.py``.
    """
    keras, keras_hub = _import_keras()
    layers = keras.layers

    context = keras.Input(shape=(cfg.embedding_dim,), name="context")
    dec_tokens = keras.Input(shape=(cfg.max_caption_len,), dtype="int32", name="dec_in")

    tok_emb = layers.Embedding(cfg.vocab_size, cfg.embedding_dim, name="cap_embed")(
        dec_tokens
    )
    pos = keras_hub.layers.PositionEmbedding(
        sequence_length=cfg.max_caption_len, name="cap_pos"
    )(tok_emb)
    seq = tok_emb + pos
    ctx = layers.RepeatVector(cfg.max_caption_len)(context)
    seq = layers.Concatenate(axis=-1)([seq, ctx])
    seq = keras_hub.layers.TransformerDecoder(
        intermediate_dim=cfg.embedding_dim * 4,
        num_heads=4,
        dropout=cfg.dropout,
        name="cap_decoder",
    )(seq)
    logits = layers.Dense(cfg.vocab_size, name="cap_logits")(seq)
    return keras.Model([context, dec_tokens], logits, name="caption_head")


def build_dual_tower_model(cfg: DualTowerConfig | None = None):
    """Assemble the full multimodal model.

    Returns a ``keras.Model`` mapping ``{image, text}`` to a dict containing the two
    L2-normalised embeddings and their cosine similarity. The caption head is exposed as
    a sub-model attribute so it can be invoked autoregressively at inference time.
    """
    keras, _ = _import_keras()
    cfg = cfg or DualTowerConfig()

    image_tower = build_image_tower(cfg)
    text_tower = build_text_tower(cfg)
    caption_head = build_caption_head(cfg)

    image_in = image_tower.input
    text_in = text_tower.input
    img_emb = image_tower.output
    txt_emb = text_tower.output

    # Cosine similarity (both embeddings are already unit-normalised).
    similarity = keras.layers.Dot(axes=1, name="similarity")([img_emb, txt_emb])
    fused = keras.layers.Average(name="fused_context")([img_emb, txt_emb])

    model = keras.Model(
        inputs={"image": image_in, "text": text_in},
        outputs={
            "image_embedding": img_emb,
            "text_embedding": txt_emb,
            "similarity": similarity,
            "fused_context": fused,
        },
        name="eco_integrity_dual_tower",
    )
    # Attach the decoder so callers can run captioning from the fused context.
    model.caption_head = caption_head
    model.config = cfg
    return model


def contrastive_loss(temperature: float = 0.07):
    """Symmetric InfoNCE loss used to align the two towers during training.

    Matching (image, text) pairs are positives; every other pair in the batch is a
    negative. This is what teaches the model that consistent listings have high
    similarity and mismatched (fraudulent) listings have low similarity.
    """
    keras, _ = _import_keras()
    import keras.ops as ops

    def loss_fn(image_emb, text_emb):
        logits = ops.matmul(image_emb, ops.transpose(text_emb)) / temperature
        labels = ops.arange(ops.shape(logits)[0])
        loss_i = keras.losses.sparse_categorical_crossentropy(
            labels, logits, from_logits=True
        )
        loss_t = keras.losses.sparse_categorical_crossentropy(
            labels, ops.transpose(logits), from_logits=True
        )
        return ops.mean(loss_i + loss_t) / 2.0

    return loss_fn
