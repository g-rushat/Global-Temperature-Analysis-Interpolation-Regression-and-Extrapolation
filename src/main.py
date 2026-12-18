from pathlib import Path
from urllib.request import Request, urlopen
from io import BytesIO

import numpy as np
import pandas as pd
import matplotlib

# Save plots to files; this also works in terminals without a GUI.
matplotlib.use("Agg")
import matplotlib.pyplot as plt


DATA_URLS = [
    "https://ourworldindata.org/grapher/temperature-anomaly.csv"
    "?v=1&csvType=full&useColumnShortNames=false",
    "https://ourworldindata.org/grapher/temperature-anomaly.csv"
    "?v=1&csvType=full&useColumnShortNames=true",
]

START_YEAR = 1980
END_YEAR = 2026
FUTURE_YEARS = [2030, 2050]

def get_output_dir():
    """
    Resolve the runtime output directory.

    When this file is run from the repository's src/ directory, outputs are
    created at the repository root. If the file is copied elsewhere and run
    as a standalone script, outputs are created beside that script. In IDE
    consoles where __file__ is unavailable, the current working directory is
    used.
    """
    try:
        script_dir = Path(__file__).resolve().parent
    except NameError:
        script_dir = Path.cwd()

    project_root = script_dir.parent if script_dir.name == "src" else script_dir
    return project_root / "outputs"


OUTPUT_DIR = get_output_dir()


def fallback_data():
    """Embedded demonstration values used only if the live download fails."""
    years = np.arange(1990, 2025)
    anomalies = np.array([
        0.45, 0.41, 0.22, 0.23, 0.31,
        0.45, 0.33, 0.46, 0.40, 0.39,
        0.42, 0.55, 0.63, 0.62, 0.53,
        0.67, 0.63, 0.66, 0.54, 0.65,
        0.72, 0.61, 0.65, 0.67, 0.74,
        0.90, 1.01, 0.92, 0.85, 0.98,
        1.01, 0.85, 0.89, 1.18, 1.28,
    ])
    return pd.DataFrame({"year": years, "anomaly": anomalies})


def clean_dataset(raw):
    """Find the year, global entity, and temperature value columns."""
    raw = raw.copy()
    raw.columns = [
        str(col).replace("\\ufeff", "").strip()
        for col in raw.columns
    ]
    lookup = {col.lower(): col for col in raw.columns}

    year_col = lookup.get("year")
    entity_col = lookup.get("entity")

    # OWID may call the central value "Average"; lower/upper bounds
    # are uncertainty bounds, not the central temperature series.
    value_candidates = [
        col for col in raw.columns
        if "temperature" in col.lower() and "anomal" in col.lower()
    ]
    if not value_candidates:
        value_candidates = [
            col for col in raw.columns
            if col.strip().lower() in {
                "average", "temperature_anomaly", "temperature anomaly"
            }
        ]

    if year_col is None or not value_candidates:
        raise ValueError(
            "Could not identify the year/temperature columns. "
            f"Dataset columns: {raw.columns.tolist()}"
        )

    value_col = value_candidates[0]

    if entity_col is not None:
        raw = raw[
            raw[entity_col].astype(str).str.strip().str.lower().eq("world")
        ].copy()

    result = raw[[year_col, value_col]].copy()
    result.columns = ["year", "anomaly"]
    result["year"] = pd.to_numeric(result["year"], errors="coerce")
    result["anomaly"] = pd.to_numeric(result["anomaly"], errors="coerce")
    result = result.dropna(subset=["year", "anomaly"]).sort_values("year")
    result["year"] = result["year"].astype(int)
    result = result.drop_duplicates(subset=["year"], keep="last")
    return result.reset_index(drop=True)


def load_data():
    """Try live OWID data, then use fallback values if unavailable."""
    for url in DATA_URLS:
        try:
            request = Request(
                url,
                headers={"User-Agent": "Climate-Interpolation-Analysis/1.0"}
            )
            with urlopen(request, timeout=15) as response:
                raw_bytes = response.read()

            raw = pd.read_csv(BytesIO(raw_bytes))
            print("Dataset columns:", raw.columns.tolist())
            data = clean_dataset(raw)
            data = data[
                (data["year"] >= START_YEAR)
                & (data["year"] <= END_YEAR)
            ].copy()

            if len(data) >= 20:
                print("Data source: Our World in Data (live download).")
                return data.reset_index(drop=True)
        except Exception as error:
            print("Live dataset attempt failed:", error)

    print("\nCould not load the live dataset.")
    print("Using the built-in demonstration dataset instead.")
    data = fallback_data()
    data = data[
        (data["year"] >= START_YEAR)
        & (data["year"] <= END_YEAR)
    ].copy()
    if len(data) < 20:
        raise ValueError("Fallback data does not contain enough observations.")
    return data.reset_index(drop=True)


def choose_missing_years(data):
    """
    Offer the user a menu of available years to hide for interpolation.
    The user can select one or more options, or enter year numbers directly.
    """
    available = set(data["year"].astype(int).tolist())
    choices = sorted(
        year for year in [1995, 2000, 2005, 2010, 2015, 2020]
        if year in available
    )

    if not choices:
        choices = sorted(data["year"].astype(int).tolist())[::5]

    print("\nINTERPOLATION DEMO: choose years to temporarily hide")
    print("The selected observations will be hidden, then estimated by interpolation.")
    for index, year in enumerate(choices, start=1):
        print(f"{index}. {year}")

    print("\nEnter option numbers separated by commas (e.g. 2,4).")
    print("You can also type actual years separated by commas (e.g. 2000,2010).")
    print("Press Enter to use the default years.")
    default_years = [year for year in [2000, 2010, 2020] if year in available]
    if not default_years:
        default_years = choices[:2]

    raw_input = input(f"Your choice [default: {','.join(map(str, default_years))}]: ").strip()

    if not raw_input:
        selected = default_years
    else:
        try:
            tokens = [token.strip() for token in raw_input.split(",") if token.strip()]
            numbers = [int(token) for token in tokens]
            if all(1 <= number <= len(choices) for number in numbers):
                selected = [choices[number - 1] for number in numbers]
            else:
                # If input includes a year, treat the numbers as year values.
                selected = numbers
        except ValueError:
            print("Invalid input. Using default missing years.")
            selected = default_years

    selected = sorted(set(
        year for year in selected
        if year in available
        and data["year"].min() < year < data["year"].max()
    ))

    if not selected:
        print("No valid year selected; using default available years.")
        selected = default_years

    print("Years selected for interpolation:", selected)
    return selected


def interpolate_missing_values(data, missing_years):
    """Hide selected data points and fill them with linear interpolation."""
    demo = data.copy()
    demo.loc[demo["year"].isin(missing_years), "anomaly"] = np.nan
    demo["interpolated"] = demo["anomaly"].isna()

    known = demo["anomaly"].notna().to_numpy()
    years = demo["year"].to_numpy(dtype=float)
    # copy=True prevents read-only array assignment errors.
    values = demo["anomaly"].to_numpy(dtype=float, copy=True)

    if known.sum() < 2:
        raise ValueError("At least two known values are required for interpolation.")

    values[~known] = np.interp(
        years[~known],
        years[known],
        values[known]
    )
    demo["filled_anomaly"] = values
    return demo


def fit_least_squares(data):
    """Fit T = a + b(year - mean_year) using the normal equations."""
    years = data["year"].to_numpy(dtype=float)
    y = data["anomaly"].to_numpy(dtype=float)

    year_center = years.mean()
    x = years - year_center
    X = np.column_stack([np.ones(len(x)), x])

    # (X^T X) beta = X^T y
    XT_X = X.T @ X
    XT_y = X.T @ y
    beta = np.linalg.solve(XT_X, XT_y)

    fitted = X @ beta
    residuals = y - fitted
    ss_res = np.sum(residuals ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r_squared = 1 - ss_res / ss_tot if ss_tot else float("nan")
    rmse = np.sqrt(np.mean(residuals ** 2))

    # In least squares, X^T residuals should be approximately zero.
    projection_check = X.T @ residuals

    return {
        "X": X,
        "XT_X": XT_X,
        "XT_y": XT_y,
        "beta": beta,
        "year_center": year_center,
        "fitted": fitted,
        "residuals": residuals,
        "projection_check": projection_check,
        "r_squared": r_squared,
        "rmse": rmse,
    }


def predict(model, years):
    years = np.asarray(years, dtype=float)
    return (
        model["beta"][0]
        + model["beta"][1] * (years - model["year_center"])
    )


def save_results(data, demo, model):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    predictions = pd.DataFrame({
        "year": FUTURE_YEARS,
        "predicted_anomaly_C": predict(model, FUTURE_YEARS),
    })
    predictions.to_csv(OUTPUT_DIR / "future_predictions.csv", index=False)
    demo[["year", "anomaly", "filled_anomaly", "interpolated"]].to_csv(
        OUTPUT_DIR / "interpolation_results.csv", index=False
    )

    # First graph
    future_line = np.arange(
        int(data["year"].min()),
        max(int(data["year"].max()), max(FUTURE_YEARS)) + 1
    )
    plt.figure(figsize=(10, 6))
    plt.scatter(data["year"], data["anomaly"], s=18, label="Observed data")
    plt.plot(future_line, predict(model, future_line), label="Least-squares trend")
    plt.scatter(
        FUTURE_YEARS, predict(model, FUTURE_YEARS),
        marker="x", s=70, label="Future estimates"
    )
    plt.axvline(data["year"].max(), linestyle="--", label="End of observed data")
    plt.xlabel("Year")
    plt.ylabel("Global temperature anomaly (°C)")
    plt.title("Climate Change: Interpolation and Extrapolation")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "climate_trend.png", dpi=180)
    plt.close()

    # Second graph shows the user-selected interpolation values.
    plt.figure(figsize=(10, 5.5))
    plt.plot(demo["year"], demo["filled_anomaly"], label="Filled series")
    known_rows = demo[~demo["interpolated"]]
    missing_rows = demo[demo["interpolated"]]
    plt.scatter(
        known_rows["year"], known_rows["anomaly"],
        s=18, label="Observed values"
    )
    if not missing_rows.empty:
        plt.scatter(
            missing_rows["year"], missing_rows["filled_anomaly"],
            marker="x", s=70, label="Interpolated values"
        )
    plt.xlabel("Year")
    plt.ylabel("Global temperature anomaly (°C)")
    plt.title("User-Selected Missing Years and Interpolation")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "interpolation_demo.png", dpi=180)
    plt.close()

    return predictions


def main():
    print("=" * 60)
    print("INTERPOLATION, EXTRAPOLATION, AND CLIMATE CHANGE")
    print("=" * 60)

    data = load_data()
    print(f"Loaded {len(data)} observations from {data['year'].min()} to {data['year'].max()}.")

    missing_years = choose_missing_years(data)
    demo = interpolate_missing_values(data, missing_years)

    # Fit to the original data except the deliberately hidden values.
    model = fit_least_squares(data)

    print("\nMATRIX REPRESENTATION")
    print("Design matrix X shape:", model["X"].shape)
    print("X^T X =")
    print(model["XT_X"])
    print("X^T y =")
    print(model["XT_y"])

    print("\nLEAST-SQUARES MODEL")
    print(
        f"T_hat(year) = {model['beta'][0]:.5f} + "
        f"{model['beta'][1]:.5f} * (year - {model['year_center']:.2f})"
    )
    print(f"Trend = {model['beta'][1] * 10:.4f} °C/decade")

    print("\nPROJECTION CHECK")
    print("X^T(y - y_hat), approximately [0, 0]:")
    print(model["projection_check"])

    print("\nMODEL QUALITY")
    print(f"R-squared = {model['r_squared']:.5f}")
    print(f"RMSE = {model['rmse']:.5f} °C")

    print("\nINTERPOLATION RESULTS")
    for year in missing_years:
        row = demo.loc[demo["year"] == year].iloc[0]
        original = data.loc[data["year"] == year, "anomaly"].iloc[0]
        print(
            f"{year}: estimated {row['filled_anomaly']:.4f} °C; "
            f"original {original:.4f} °C"
        )

    predictions = save_results(data, demo, model)
    print("\nFUTURE LINEAR EXTRAPOLATIONS")
    print(predictions.to_string(index=False))

    print("\nFiles created:")
    print("outputs/interpolation_results.csv")
    print("outputs/future_predictions.csv")
    print("outputs/climate_trend.png")
    print("outputs/interpolation_demo.png")
    print("\nNote: extrapolations are mathematical trend estimates, not official forecasts.")


if __name__ == "__main__":
    main()
