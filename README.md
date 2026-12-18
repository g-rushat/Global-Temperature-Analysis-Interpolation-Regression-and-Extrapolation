# Global Temperature Analysis: Interpolation, Regression and Extrapolation

A Python project analysing global temperature anomaly data through data cleaning,
linear interpolation, and least-squares regression, with model fit assessed using
R-squared and RMSE before extending the fitted trend through extrapolation.

## Overview

The program retrieves the global temperature-anomaly dataset from
[Our World in Data](https://ourworldindata.org/grapher/temperature-anomaly),
filters the global observations, and analyses the resulting time series.

It demonstrates three main operations:

1. **Data preparation:** identifies the year and temperature-anomaly columns,
   converts values to numeric form, removes invalid rows, sorts observations,
   and removes duplicate years.
2. **Linear interpolation:** temporarily hides user-selected observed years and
   estimates their values using linear interpolation. The original values are
   retained for comparison.
3. **Least-squares regression and extrapolation:** constructs a two-column
   design matrix, solves the normal equations, computes fitted values and
   residuals, checks the least-squares orthogonality condition, and calculates
   R-squared and RMSE. The fitted linear trend is then extrapolated to 2030
   and 2050.

## Repository structure

```text
climate-interpolation-analysis/
├── README.md
├── requirements.txt
├── .gitignore
├── src/
│   └── main.py
├── examples/
│   ├── climate_trend.png
│   ├── interpolation_demo.png
│   ├── future_predictions.csv
│   └── interpolation_results.csv
└── outputs/                 # Created automatically when the program runs
```

The files in `examples/` are reference outputs from a previous execution.
They let readers inspect the generated graphs and CSVs without running the
program. New execution results are written to `outputs/`.

## Requirements

- Python 3.9 or later
- NumPy
- pandas
- Matplotlib

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run

From the repository root:

```bash
python src/main.py
```

The program attempts to download the latest available dataset. If both
configured download URLs fail, it uses a small built-in demonstration dataset.
It then prompts for years to hide for the interpolation demonstration. Press
Enter to use the default selection.

The program creates the `outputs/` directory automatically if it does not
already exist. Generated CSV files and graphs are saved there, leaving the
reference files in `examples/` unchanged.

You can also copy `main.py` into another Python project or save it as a
standalone script and run it from an IDE. When run as a standalone file, the
`outputs/` directory is created beside that script. In an IDE console where
the script path is unavailable, it is created in the current working
directory.

## Outputs

| File | Description |
|---|---|
| `climate_trend.png` | Observed values, fitted linear trend, and extrapolated estimates |
| `interpolation_demo.png` | Observed and interpolated values for selected years |
| `future_predictions.csv` | Linear-trend estimates for 2030 and 2050 |
| `interpolation_results.csv` | Original, filled, and interpolation-indicator columns |

## Methodological notes and limitations

- The interpolation demonstration deliberately masks selected observations
  that are already present in the dataset. It is a demonstration of
  interpolation, not a reconstruction of independently verified missing data.
- The regression is an unweighted straight-line fit to the selected historical
  observations. It does not model climate-system dynamics, forcing scenarios,
  uncertainty ranges, or changes in the rate of warming.
- The 2030 and 2050 values are mathematical extrapolations of that fitted
  historical line. They are not official climate projections or reliable
  forecasts.
- R-squared and RMSE describe fit to the data used to estimate the line; they
  do not establish out-of-sample predictive accuracy.
- The fallback values are embedded demonstration data and are used only when
  the live download cannot be loaded. Results produced from fallback data
  should not be interpreted as a current analysis of the live dataset.

## Data source

The live dataset is provided by Our World in Data:

https://ourworldindata.org/grapher/temperature-anomaly

Because the program downloads the dataset at runtime, results can change as
the source dataset is updated.
