"""Reproducible components for Locus multimodal variant prioritization."""

from .release import ReleaseManifest

__all__ = ["MultimodalVariantModel", "ReleaseManifest"]


def __getattr__(name: str):
    """Load Torch-backed components only when a model caller explicitly needs them."""
    if name == "MultimodalVariantModel":
        from .model import MultimodalVariantModel
        return MultimodalVariantModel
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
