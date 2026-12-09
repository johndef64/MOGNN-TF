"""Generate the stratified train/val/test split indices for one or more split seeds.

The experiment runner creates a missing split on the fly; this explicit step writes them
once, before any training, so that parallel jobs never race to create the same files.
It calls the same generator as the runner (multiomics_gnn.pancancer_prediction.utils.split),
so the indices are identical: 60/20/20, stratified by iCluster label.

    python scripts/make_splits.py                       # seeds 42-46
    python scripts/make_splits.py --seeds 42 43
"""

import argparse
import os

from multiomics_gnn.pancancer_prediction.utils.split import generate_stratified_shuffle_indices

LABELS = "data/training/molecular_subtype.csv"
SPLITS_ROOT = "data/training/splits"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44, 45, 46])
    ap.add_argument("--labels", default=LABELS)
    ap.add_argument("--out", default=SPLITS_ROOT)
    args = ap.parse_args()

    if not os.path.exists(args.labels):
        raise SystemExit(f"{args.labels} not found: run the data preprocessing (make data-wrap) first.")
    for seed in args.seeds:
        out_dir = os.path.join(args.out, f"splits_seed_{seed}")
        if os.path.exists(os.path.join(out_dir, "common_trimmed_shuffle_index_train.tsv")):
            print(f"[splits] seed {seed}: already present, skipping ({out_dir})")
            continue
        os.makedirs(out_dir, exist_ok=True)
        generate_stratified_shuffle_indices(labels_csv=args.labels, out_dir=out_dir, random_state=seed)
        print(f"[splits] seed {seed}: written to {out_dir}")


if __name__ == "__main__":
    main()
