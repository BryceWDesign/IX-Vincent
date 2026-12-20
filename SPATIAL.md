# Structural and spatial abstraction (development session 6)

The native spatial engine infers bounded grid transformations from example pairs. It is an independent implementation, not a Zero dependency, pretrained model, ARC task-ID lookup or unrestricted program synthesizer. It may return no prediction.

## Use

    python -m vincent spatial examples/spatial_lab.json
    python -m vincent serve

Open the existing local chat and select Discover a grid rule, or type spatial lab. To construct your own experiment:

    new spatial rule
    grid sample: {"input":[[0,2,2],[0,0,0]],"output":[[2,2]]}
    grid predict: [[0,4,4,4],[0,0,0,0]]
    grid audit: {"input":[[0,5,5],[0,5,0]],"output":[[5,5],[5,0]]}

These are independent user declarations. A query does not mutate the training model. Audit seals the epoch; start a new model to train further. The syntax accepts rectangular JSON grids (1–30 rows/columns, colors integer 0–9). The editable Model panel can load an envelope:

    {"spatial":{"train":[{"input":[[1,0],[0,0]],"output":[[1]]}],"queries":[[[0,2],[0,0]]],"eligible":[]}}

Up to 12 training examples, 8 query grids, 8 eligible inquiry grids and 8 audit pairs are permitted. An eligible input has no label. An audit entry has an input and output; training/audit overlap is rejected, eligible duplicate/excluded inputs removed. Contradictory labels on one training input quarantine the entire model. Set representation to orientation inside the spatial object to add optional orientation-normalized motif hypotheses. The default is baseline, so all earlier spatial scores remain directly reproducible.

## Inverse construction

For each input, construct a scene, with either zero background or the unique most frequent color. When the mode is tied it has no defined background. Four lenses derive objects: four-neighbor monochromatic components, eight-neighbor monochromatic components, four-neighbor multicolor components, and whole-color groups. Selection operators use relative extrema in area, width, height, position, bounding area, sparsity and color diversity; frame contact or interior status; or whether a translation-normalized motif is unique or repeated. All ties are kept. No object ID is imported from a target.

Each candidate specifies a pixel geometry operation, or ordered object lens, selector, renderer and (for cropped renderings) optional orientation. Render operations include extraction, masks, erase, filled bounding boxes, outlines and enclosed hole fill. Whole-grid programs include dihedral transforms, scaling, tiling, successive identical row/column compression and half extraction. There are 3,731 fixed baseline programs; the optional orientation vocabulary adds 464, totaling 4,195. Undefined operations are not silently guessed; box operations reject overwriting different foreground colors.

For each generated candidate, the demonstrated output dimensions exclude incompatible programs. For survivors, aligned output cells constrain a single color function shared across **all** training pairs:

    g_i[r,c] = M(P(x_i)[r,c])

where P is a candidate structural program, x_i is an observed input, and M is the inferred color mapping to the demonstration output g_i. In code this is exact equality, not a loss-function optimization. A source color mapping to two different targets rules out a program. Identity is a defined function across the palette if all observed color mappings are identity; a learned nonidentity function is undefined on unseen input colors. The learned map counts toward program cost. Complexity costs are authored, not learned.

Fitting programs are projected to the finite interrogation domain (queries, eligible inputs and audit inputs, not labels). Identical behavior vectors share a minimum-cost witness, not a proven equivalent function for arbitrary grids. Full consensus requires every fitting projected behavior to agree and be defined. Preferred proposals require agreement of minimum-cost projected witnesses only. The pixel-only bank is a restricted comparison. Neither policy establishes that the true law lies in the candidate space. No fitting program, conflicting training, or disagreement results in withholding.

To choose an observation, partition distinct projected behavior vectors by each eligible input's predicted output. Rank by the expected number of target queries resolved (uniform behavior weighting), then worst-case elimination, then deterministic ordering. Inputs with an undefined predicted outcome under any projected behavior are not selected. This is a finite heuristic, not a calibrated probability. All output labels come from the caller or evaluator. Audit labels never fit or select hypotheses; if they contradict an issued prediction or no fitting behavior matches all audits, the related output policy bank withdraws all query forecasts. Pre-audit predictions remain in the record. Audit withdrawal is not autonomous detection of a new law.

## Orientation extension

An exact translation-normalized motif does not equate rotated or reflected shapes. The optional representation computes canonical occupancy coordinates over eight dihedral transforms and introduces two new relational selectors, oriented unique and oriented repeated motif. The original motif alternatives remain available so evidence can distinguish the two laws. The new selectors have one additional complexity cost. The extension was developed after authored controls, not by selecting individual ARC failures, and tested on fresh authored seeds. No default ARC benchmark score is attributed to the optional extension. It reduces some rotated-motif errors/abstentions but can reduce full-consensus coverage even when the original representation was suitable.

## Experimental evidence

See research/SESSION_6_REPORT.md, protocol JSONs, full records, and reproduction logs. The public ARC training/evaluation datasets are included solely as separate Apache-2.0 third-party research fixtures; see research/third_party/ARC-AGI-PROVENANCE.md. The Zero v10 comparison uses neutral archived outputs rescored on the same public evaluation data. It does not invoke or bundle Zero's solver. The benchmark coverage is low and the comparison does not establish general cognitive parity.
