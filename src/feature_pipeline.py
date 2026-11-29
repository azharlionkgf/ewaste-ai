"""
Feature Harmonization Pipeline — Package Export
EcoReclaim AI Enterprise
"""

import sys
import pathlib

# Ensure root is in sys.path
_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.feature_pipeline import (
    FeatureHarmonizer,
    DatasetQualityAuditor,
    CANONICAL_SYNONYMS,
    IMAGE_FEATURE_ATTRIBUTES,
    ORDINAL_HIERARCHIES,
    harmonize_dataset,
    render_feature_harmonization_console
)

__all__ = [
    "FeatureHarmonizer",
    "DatasetQualityAuditor",
    "CANONICAL_SYNONYMS",
    "IMAGE_FEATURE_ATTRIBUTES",
    "ORDINAL_HIERARCHIES",
    "harmonize_dataset",
    "render_feature_harmonization_console"
]
