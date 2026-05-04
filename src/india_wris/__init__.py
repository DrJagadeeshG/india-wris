"""india-wris: Python client and CLI for the India WRIS API."""

__version__ = "0.1.0"

from india_wris.client import WrisClient
from india_wris.config import Config
from india_wris.datasets import DATASETS, Dataset, get_dataset, list_datasets

__all__ = [
    "Config",
    "DATASETS",
    "Dataset",
    "WrisClient",
    "__version__",
    "get_dataset",
    "list_datasets",
]
