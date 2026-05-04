"""Smoke tests — no live API calls."""

from india_wris import DATASETS, get_dataset, list_datasets
from india_wris.datasets import Dataset


def test_total_dataset_count():
    # 14 admin + 13 basin = 27
    assert len(DATASETS) == 27


def test_admin_hierarchy_count():
    assert len(list_datasets("admin")) == 14


def test_basin_hierarchy_count():
    # All admin parameters except groundwater-level
    assert len(list_datasets("basin")) == 13


def test_groundwater_only_in_admin():
    assert "groundwater-level" in DATASETS
    assert "groundwater-level-basin" not in DATASETS


def test_get_dataset_known():
    ds = get_dataset("rainfall")
    assert isinstance(ds, Dataset)
    assert ds.path == "/Dataset/RainFall"
    assert ds.geo_field == "stateName"
    assert ds.sub_geo_field == "districtName"


def test_get_dataset_basin():
    ds = get_dataset("rainfall-basin")
    assert ds.path == "/Dataset/Basin/RainFall"
    assert ds.geo_field == "basinName"
    assert ds.sub_geo_field == "tributaryName"


def test_get_dataset_unknown_raises():
    import pytest
    with pytest.raises(KeyError):
        get_dataset("nope")
