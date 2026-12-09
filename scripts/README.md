# MOGNN-TF: pipeline scripts

End-to-end order of execution. Every command runs from the **repository root**
with the package importable (`pip install -e .`, or `PYTHONPATH=src`, which the
Makefile sets). Each step matches a `make` target, given in brackets.

## 1. Download the TCGA Pan-Cancer matrices (`make data-download`)

```bash
python scripts/download_pancan.py --out data/raw/tcga_pancan
```
Downloads from the UCSC Xena hubs the EB++ gene expression, the EB++ miRNA
expression, the GISTIC2 copy number and the iCluster subtypes. Each file is
checked against the SHA-256 of the file used in the published work; the script
exits with status 1 if a file is missing or does not match.

## 2. Raw files to parquet (`make data-download`)

```bash
python scripts/preprocessing/omics/prepare_pancan.py \
    --src data/raw/tcga_pancan \
    --out data/raw/tcga_pancan/processed
```

## 3. Per-omics cleaning, common samples (`make data-omics`)

```bash
python scripts/preprocessing/omics/process_data_pancan.py
```
No `--normalization` here: min-max scaling is fitted on the training fold only,
inside the training pipeline.

## 4. Prior knowledge: gene-gene, miRNA-target, TF-target (`make data-priors`)

```bash
# 4a. Download BioGRID, miRDB and TFLink
python scripts/preprocessing/priors/get_raw_data.py

# 4b. RefSeq -> gene symbol for the miRDB targets: frozen snapshot (May 2026)
mkdir -p data/prior_knowledge
cp resources/refseq2gene_mappings.tsv data/prior_knowledge/refseq2gene_mappings.tsv

# 4c. Adjacency matrices: gene-gene, miRNA-gene, miRNA-miRNA, TF-gene
python scripts/preprocessing/priors/load_interaction.py
```
The published runs used the RefSeq mapping of May 2026, frozen in
`resources/`. `python scripts/preprocessing/priors/refseq2gene.py` re-queries
mygene.info instead (`REFRESH_REFSEQ=1 make data-priors`, needs
`pip install mygene`); the live service now returns a slightly different mapping.

## 5. Training inputs (`make data-wrap`)

```bash
python scripts/preprocessing/omics/data_wrapper.py
```
Writes `data/training/` (expression, CNV, top-100 miRNA, subtype labels and the
three adjacency matrices).

## 6. Stratified splits (`make data-splits`)

```bash
python scripts/make_splits.py --seeds 42 43 44 45 46
```
60/20/20 splits stratified by iCluster subtype, one folder per split seed, written
once before training.

## 7. Data check (`make data-verify`)

```bash
python scripts/verify_data.py --strict
```
Hashes every prepared file against `resources/data_manifest.json`, the data the
published results were computed on.

## 8. Training (`make train-final`)

```bash
python scripts/train.py --config configs/config_final.yml
```
`configs/config_final.yml` is the final configuration (GCN backbone, 700 genes,
100 miRNA, 200 TF, weighted sampler with gamma = 0.98); `configs/config.yml` is the
starting baseline before tuning (`make train`).

## 9. Hyperparameter search (`make optuna`)

```bash
python scripts/run_optuna.py --config configs/config.yml \
    --n-trials 35 --timeout-hours 10 --study-name pancan_optuna_full
```

## 10. Ablations (`make ablation`, or one target per table)

```bash
python scripts/run_sweep.py --config configs/config_final.yml --sweep configs/sweep_baseline.yml
# likewise sweep_genes, sweep_sampler, sweep_tf, sweep_split_ratio;
# each has a *_smoke.yml variant for a quick check
```

Split stability (five split seeds):

```bash
python scripts/run_split_stability.py --split-seeds 42 43 44 45 46
```

## 11. Aggregation and statistical tests (`make analysis`)

```bash
python scripts/collect_results.py --base_dir . --dataset pancan --out_dir analysis
cd analysis && python ../scripts/analysis/analize_metrics.py
```
Friedman and Wilcoxon-Holm tests on the runs found under `results/`.
