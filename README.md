<p align="center">
  <img src="assets/ors_logo.png" alt="Georgia Tech ECE Opportunity Research Scholars' Program" width="600">
</p>

<h1 align="center">Synthetic Grid Validation</h1>

## Contents
- [Contents](#contents)
- [Repository Layout](#repository-layout)
- [Requirements](#requirements)
- [Synthetic Grid Validation from Texas A\&M](#synthetic-grid-validation-from-texas-am)
  - [Getting Started](#getting-started)
  - [Grid Rankings](#grid-rankings)
  - [Input Files](#input-files)
  - [Validation Criteria](#validation-criteria)
  - [Reading the Output](#reading-the-output)
  - [Adding a New Grid](#adding-a-new-grid)

## Repository Layout
| Folder / File | Description |
| --- | --- |
| [`TAMU_Birchfield_Grids/`](TAMU_Birchfield_Grids/) | Each grid available on the [Electric Grid Test Case Repository](https://electricgrids.engr.tamu.edu/) has a folder and its own validation_automation script. |
| [`California/`](California/) | Validation of the California Test System (CATS) |
| [`analysis_tools/`](analysis_tools/) | Contains various tools for analyzing international grids. This directory has its own README and toolchain; navigate to within for a more detailed overview. |
| [`USA-overall/`](USA-overall/) |  |
| [`PowerIO_aux_to_m.py`](PowerIO_aux_to_m.py) | Converts a PowerWorld `.aux` file to a MATPOWER `.m` file |
| [`TopologyVerification.m`](TopologyVerification.m) | MATLAB version of the topology checks |

## Requirements
pandas, powerio, NumPy, NetworkX, SciPy.

The `.aux` case files are stored with [Git LFS](https://git-lfs.com/), so pull them after cloning:

```shell
git clone https://github.gatech.edu/mpainter8/synthetic-grid-validation.git
cd synthetic-grid-validation
git lfs pull
```

## Synthetic Grid Validation from Texas A&M
Many of the grids in this repository come from the [TAMU Electric Grid Test Case Repository](https://electricgrids.engr.tamu.edu/) by Texas A&M University's energy and power group researchers. The criteria and pass/fail ranges come from:

> A. B. Birchfield, E. Schweitzer, M. H. Athari, T. Xu, T. J. Overbye, A. Scaglione, Z. Wang,
> "A Metric-Based Validation Process to Assess the Realism of Synthetic Power Grids,"
> *Energies*, vol. 10, no. 8, p. 1233, 2017. [doi:10.3390/en10081233](https://www.mdpi.com/1996-1073/10/8/1233)

### Getting Started
Run a script from inside its folder. Results are written to `validation_output_<region>.md` in the same folder.

```shell
cd TAMU_Birchfield_Grids/texas
python validation_automation_texas.py
```

### Grid Rankings
| Rank | Grid | Case file | Percentage |
| :---: | --- | --- | :---: |
| 1 | [illinois](TAMU_Birchfield_Grids/illinois/validation_output_illinois.md) | `ACTIVSg200.aux` | 91.7% |
| 2 | [western](TAMU_Birchfield_Grids/western/validation_output_western.md) | `ACTIVSg10k.aux` | 86.0% |
| 3 | [syntheticUSA](TAMU_Birchfield_Grids/syntheticUSA/validation_output_syntheticUSA.md) | `case_SyntheticUSA.m` | 80.6% |
| 4 | [northeastern](TAMU_Birchfield_Grids/northeastern/validation_output_northeastern.md) | `ACTIVSg25k.aux` | 78.8% |
| 5 | [southcarolina](TAMU_Birchfield_Grids/southcarolina/validation_output_southcarolina.md) | `ACTIVSg500.aux` | 72.2% |
| 6 | [eastern](TAMU_Birchfield_Grids/eastern/validation_output_eastern.md) | `ACTIVSg70k.aux` | 69.4% |
| 7 | [eastwest](TAMU_Birchfield_Grids/eastwest/validation_output_eastwest.md) | `Synthetic_East_West_US.aux` | 67.3% |
| 8 | [texas](TAMU_Birchfield_Grids/texas/validation_output_texas.md) | `Texas7k_20210804.AUX` | 62.0% |
| 9 | [memphis](TAMU_Birchfield_Grids/memphis/validation_output_memphis.md) | `MemphisCase2026_Mar7.AUX` | 51.9% |
| 10 | [midwest](TAMU_Birchfield_Grids/midwest/validation_output_midwest.md) | `Midwest24k_20220923.AUX` | 47.2% |
| 11 | [california](California/validation_output_california.md) | `CaliforniaTestSystem.aux` | 42.6% |
| 12 | [florida](TAMU_Birchfield_Grids/florida/validation_output_florida.md) | `Florida_Branches.csv` | 41.2% |
| 13 | [hawaii](TAMU_Birchfield_Grids/hawaii/validation_output_hawaii.md) | `Hawaii40_20231026.AUX` | 27.8% |

Ranked by percentage of criteria met. Click a grid to see its full report.

Pass frequencies by grid (above) and criteria (below) are determined in [this sheet](USA Grid Criteria Passing - Sheet1.csv) by calculating the percentage of grids that fall within the threshhold range for each criteria. The first 10 criteria listed can only have pass/fail rates of 0 or 1 because there is a binary answer for whether the grid passes, but criteria 11-18 may contain more than one subcriteria based on how many kV levels are included in a given grid and are thus incorporated as fractions of how many kV levels that criteria is true for (e.g. in the Illinois grid, Criteria 13 Line Reactance per km fails for the 115 kV subgrid but passes for the 230 kV subgrid, thus Illinois contributes 0.5/13=3.8% toward the total pass rate for criteria 13 instead of the 1/13=7.7% that it would contribute if 100% of kV levels fit within the threshold).

### Validation Criteria
| # | Criterion | Expected range | Pass frequency |
| --- | --- | --- | --- |
| 1 | Buses per substation | 1.7 – 3.5 | 53.8% |
| 2 | Bus nominal kV | < 200 kV: > 85%; > 201 kV: 7 – 25% | 61.5% |
| 3 | Substations with load | 75 – 90% | 69.2% |
| 4 | Load per bus | 6 – 18 MW | 76.9% |
| 5 | Generator capacity / load | 1.2 – 1.6 | 61.5% |
| 6 | Substations with generators | 5 – 25% | 84.6% |
| 7 | Generator capacities | > 25 MW: ≥ 40%; > 200 MW: 5 – 20% | 53.8% |
| 8 | Committed generators | 60 – 80% | 46.2% |
| 9 | Dispatched generators | ≥ 50% | 69.2% |
| 10 | Generator Q/P ratio | ≥ 70% in range | 30.8% |
| 11 | Transformer X | ≥ 80% in range | 67.2% |
| 12 | Transformer MVA and X/R | ≥ 80% in range | 31.5% |
| 13 | Line reactance per km | ≥ 80% in range | 55.6% |
| 14 | Line X/R and MVA | ≥ 70% in range | 83.3% |
| 15 | Lines per substation | 1.1 – 1.4 | 86.9% |
| 16 | Lines on MST | 45 – 55% | 73.9% |
| 17 | Delaunay neighbors | 1: 65 – 80%; 2: 15 – 25%; 3+: 3 – 10% | 38.2% |
| 18 | Line length / MST length | 1.4 – 2.6 | 89.1% |

Criteria 1–10 are checked once per grid. Criteria 11–18 are checked at each line voltage level in the script's `voltageLevels` list, so the total number of criteria differs between grids.

### Input Files
Each grid folder contains:
- `<Region>_Buses.csv`, `<Region>_Substations.csv`, `<Region>_Generators.csv` exported from PowerWorld
- A case file (`.aux` or `.m`) parsed with PowerIO for branch data and substation coordinates

Notes:
- PowerWorld CSV exports have an extra title row, so the scripts read them with `skiprows=1`.
- Column names differ between exports (e.g. `Nom kV` vs `NomkV`), so check them when adding a grid.
- Florida's `.pwb` can't be read by PowerIO, so its branches come from `Florida_Branches.csv`.
- The California Test System was produced by a different research group than the TAMU grids, and is therefore parsed in a significantly different manner.

### Reading the Output
Each `validation_output_<region>.md` lists, for every criterion, the measured value, the expected range, how far off it is (if not met), and **Met** or **Not Met**. A summary table at the end gives the totals.

### Adding a New Grid
1. Download the case from the [TAMU repository](https://electricgrids.engr.tamu.edu/) and export the bus, substation, and generator CSVs from PowerWorld.
2. Copy a similar grid folder and rename the script to `validation_automation_<region>.py`.
3. Update the file names, CSV column names, and `voltageLevels`.
4. Run the script and add the grid to the [rankings](#grid-rankings).
