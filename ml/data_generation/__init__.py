"""Synthetic transaction dataset generator.

See `data/DATASET_CARD.md` for a full description of the methodology,
schema, and the fraud patterns this generator deliberately encodes.
"""

from ml.data_generation.config import GenerationConfig
from ml.data_generation.generator import SyntheticDataGenerator

__all__ = ["GenerationConfig", "SyntheticDataGenerator"]
