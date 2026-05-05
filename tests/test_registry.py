"""Smoke tests — no live API calls."""

from india_water_data import DATASETS, get_dataset, list_datasets
from india_water_data.datasets import Dataset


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


def test_suspended_sediment_path_has_trailing_space():
    # WRIS API quirk: the live endpoint has a trailing space — verified against
    # https://indiawris.gov.in/v3/api-docs. Removing it returns 404.
    assert get_dataset("suspended-sediment").path == "/Dataset/Suspended Sediment "
    assert get_dataset("suspended-sediment-basin").path == "/Dataset/Basin/Suspended Sediment "


def test_basin_river_water_level_has_no_space():
    # WRIS API quirk: basin uses "River WaterLevel" (no space) while admin
    # uses "River Water Level" (with space).
    assert get_dataset("river-water-level").path == "/Dataset/River Water Level"
    assert get_dataset("river-water-level-basin").path == "/Dataset/Basin/River WaterLevel"
