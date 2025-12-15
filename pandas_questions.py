"""Plotting referendum results in pandas.

In short, we want to make beautiful map to report results of a referendum. In
some way, we would like to depict results with something similar to the maps
that you can find here:
https://github.com/x-datascience-datacamp/datacamp-assignment-pandas/blob/main/example_map.png

To do that, you will load the data as pandas.DataFrame, merge the info and
aggregate them by regions and finally plot them on a map using `geopandas`.
"""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter


DATA_DIR = Path("data")


def _normalize_dep_code(code):
    """Normalize department codes to match departments.csv"""
    s = str(code).strip()
    if s.isdigit() and len(s) == 1:
        return s.zfill(2)
    return s


def load_data():
    """Load data from the CSV files referendum/regions/departments."""
    referendum = pd.read_csv(DATA_DIR / "referendum.csv", sep=";")
    regions = pd.read_csv(DATA_DIR / "regions.csv")
    departments = pd.read_csv(DATA_DIR / "departments.csv")
    return referendum, regions, departments


def merge_regions_and_departments(regions, departments):
    """Merge regions and departments in one DataFrame.

    The columns in the final DataFrame should be:
    ['code_reg', 'name_reg', 'code_dep', 'name_dep']
    """
    reg = regions.copy()
    dep = departments.copy()

    reg = reg.rename(columns={"code": "code_reg", "name": "name_reg"})
    dep = dep.rename(
        columns={
            "region_code": "code_reg",
            "code": "code_dep",
            "name": "name_dep",
        }
    )

    reg["code_reg"] = reg["code_reg"].astype(str)
    dep["code_reg"] = dep["code_reg"].astype(str)
    dep["code_dep"] = dep["code_dep"].astype(str)

    merged = dep.merge(reg[["code_reg", "name_reg"]],
                       on="code_reg",
                       how="left")
    merged = merged[["code_reg", "name_reg", "code_dep", "name_dep"]]
    return merged


def merge_referendum_and_areas(referendum, regions_and_departments):
    """Merge referendum and regions_and_departments in one DataFrame.

    Drop DOM-TOM-COM departments and French abroad: codes containing 'Z'.
    """
    ref = referendum.copy()
    areas = regions_and_departments.copy()

    ref["Department code"] = (
        ref["Department code"].astype(str).map(_normalize_dep_code)
    )
    areas["code_dep"] = areas["code_dep"].astype(str)

    ref = ref[~ref["Department code"].str.contains("Z", na=False)]

    merged = (
        ref.merge(
            areas,
            left_on="Department code",
            right_on="code_dep",
            how="inner",
        )
        .dropna()
    )

    expected_cols = [
        "Department code",
        "Department name",
        "Town code",
        "Town name",
        "Registered",
        "Abstentions",
        "Null",
        "Choice A",
        "Choice B",
        "code_dep",
        "code_reg",
        "name_reg",
        "name_dep",
    ]
    return merged[expected_cols]


def compute_referendum_result_by_regions(referendum_and_areas):
    """Return a table with the absolute count for each region.

    Indexed by `code_reg` with columns:
    ['name_reg', 'Registered', 'Abstentions', 'Null', 'Choice A', 'Choice B']
    """
    df = referendum_and_areas.copy()
    count_cols = ["Registered", "Abstentions", "Null", "Choice A", "Choice B"]

    grouped = df.groupby(["code_reg", "name_reg"],
                         as_index=True)[count_cols].sum()
    grouped = grouped.reset_index(level="name_reg")
    return grouped


def plot_referendum_map(referendum_result_by_regions):
    """Plot a map with the results from the referendum.

    Load geographic data from region(s).geojson, merge with results, compute
    ratio = Choice A / (Choice A + Choice B), plot, and return GeoDataFrame.
    """
    candidates = [
        Path("regions.geojson"),
        Path("region.geojson"),
        DATA_DIR / "regions.geojson",
        DATA_DIR / "region.geojson",
    ]
    geo_path = next((p for p in candidates if p.exists()), candidates[0])

    gdf_regions = gpd.read_file(geo_path)

    possible_code_cols = ["code_reg", "code", "region_code"]
    code_col = next(
        (c for c in possible_code_cols if c in gdf_regions.columns),
        None,
    )
    if code_col is None:
        raise KeyError(
            "Cannot find a region code column in GeoJSON. "
            f"Available columns: {list(gdf_regions.columns)}"
        )

    gdf_regions = gdf_regions.copy()
    gdf_regions["code_reg"] = gdf_regions[code_col].astype(str)

    results = referendum_result_by_regions.reset_index().copy()
    results["code_reg"] = results["code_reg"].astype(str)

    gdf = gdf_regions.merge(results, on="code_reg", how="left")

    expressed = gdf["Choice A"] + gdf["Choice B"]
    gdf["ratio"] = gdf["Choice A"] / expressed

    fig, ax = plt.subplots(1, 1, figsize=(8, 7))

    gdf.plot(
        column="ratio",
        ax=ax,
        cmap="RdBu_r",
        legend=True,
        linewidth=0.6,
        edgecolor="white",
        legend_kwds={
            "label": "Share of Choice A among expressed ballots",
            "shrink": 0.75,
            "format": PercentFormatter(1.0),
        },
    )

    ax.set_title("Referendum results by region", fontsize=14)
    ax.set_axis_off()

    return gdf


if __name__ == "__main__":
    referendum, df_reg, df_dep = load_data()
    regions_and_departments = merge_regions_and_departments(df_reg, df_dep)
    referendum_and_areas = merge_referendum_and_areas(
        referendum, regions_and_departments
    )
    referendum_results = compute_referendum_result_by_regions(
        referendum_and_areas)
    print(referendum_results)

    plot_referendum_map(referendum_results)
    plt.show()
