"""india-water-data: Python client and CLI for the India WRIS API."""

__version__ = "0.1.0"

from india_water_data.client import WrisClient
from india_water_data.config import Config
from india_water_data.datasets import DATASETS, Dataset, get_dataset, list_datasets

__all__ = [
    "Config",
    "DATASETS",
    "Dataset",
    "WrisClient",
    "__version__",
    "get_dataset",
    "list_datasets",
]
