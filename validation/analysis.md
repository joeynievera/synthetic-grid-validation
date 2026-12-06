# ANALYSIS OF RESULTS

- Format: (Metric for prevalidated grid / Metric for automatically generated grid)

## Failures in both grids

- Buses per substation: (1.2/1.2) vs. Birchfield criteria of 1.7-3.5
- Load per bus: (42MW/26.9MW) vs. criteria of 6-18
- Generation capacity to load ration (2.1/2.5) vs. criteria of 1.2-1.6
- etc. etc., showing both grids fail with these specific Birchfield metrics (Buses per substation; Load per bus; Generation capacity to load ratio; Generator MaxQ/MaxP; Lines per substation; MST overlap)

## Divergence between grids

- Substations with load: (70 %/100 %)
- Substations with generation (13.3 % (pass)/32.5 % (fail))

## Overall

- Automatically generated grid performs better in more metrics than the prevalidated grid; where they fail is a failure of Birchfield metrics to apply to a non-Western country
- However, some metric failures, like the transformer reactance failure, is a construction flaw of the automated grid framework. Basically main thing is that the automated grid's demand model assigns load almost everywhere and its transformer branches share a single MVA rating across all 17 instances while V3 shows real variation
- Main thing is with MST and Delauney verification: these methods work in both the prevalidated grid and automated grid cases, but there are two levels: for Ghana's overall higher-voltage network they work fine but for the small, dense nodes Ghana has clustered around industrial and power generation areas, they don't work

## Feedback

### On Birchfield metrics

- Buses per substation as a metric doesn't apply to developing countries' fewer buses per site than large aggregate US data
- Load per bus should be expressed relative to total system capacity since developing countries have load spread across much fewer buses
- Some metrics like generation capacity to load ratio may be country specific; like Ghana has overcapacity in this regard possibly
- Lines per substation needs its own range because developing countries have smaller, less redundancy in their lines compared to heavily looped US systems

### Proposed new metrics

- Power demand vs power access
- Be able to flag parts of a grid with zero load
- System where an unusually uniform metric is flaagged
- Again, reiteration of usual cross-border dependency structure of non-Western countries; need a metric to take this into account
