import pytest

from ml.data_generation.config import GenerationConfig
from ml.data_generation.generator import SyntheticDataGenerator
from ml.features.config import FeatureConfig
from ml.features.pipeline import FeaturePipeline


@pytest.fixture()
def small_config() -> GenerationConfig:
    # Small but not tiny — large enough that rare patterns (new-account
    # abuse, geo mismatch, account takeover) actually show up at least
    # once, while still running fast in CI.
    return GenerationConfig(
        num_customers=600,
        avg_transactions_per_customer=25,
        num_fraud_rings=8,
        ring_size_min=3,
        ring_size_max=6,
    )


@pytest.fixture()
def generated_data(small_config):
    generator = SyntheticDataGenerator(small_config)
    return generator.generate()


@pytest.fixture(scope="module")
def training_features():
    """Moderate scale: large enough to have real positives in every
    split (train/val/test) after the time-aware split, small enough to
    train fast in tests. Module-scoped since training is comparatively
    expensive and several tests reuse the same underlying data."""
    gen_config = GenerationConfig(
        num_customers=600,
        avg_transactions_per_customer=25,
        num_fraud_rings=10,
        ring_size_min=3,
        ring_size_max=6,
    )
    data = SyntheticDataGenerator(gen_config).generate()
    return FeaturePipeline(FeatureConfig()).transform(data["transactions"], data["customers"])
