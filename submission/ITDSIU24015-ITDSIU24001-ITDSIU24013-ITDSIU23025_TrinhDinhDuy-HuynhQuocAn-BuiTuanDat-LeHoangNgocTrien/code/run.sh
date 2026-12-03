#!/usr/bin/env bash
# IT160IU Data Mining - Fall 2026 submission runner (UNIX/macOS). Requires Java 17+.
# Run from this code/ directory.  Usage:
#   ./run.sh             -> compile + preprocess + train/eval both models + predict + cluster + seqmine
#   ./run.sh <cmd> ...   -> forward a custom DmClassifier subcommand
# NOTE: this file uses strict LF (\n) line endings only.
set -e
cd "$(dirname "$0")"
LOG="-Djava.util.logging.config.file=logging.properties"
CP="classes:lib/*"

if [ $# -gt 0 ]; then
  javac -encoding UTF-8 -cp "lib/*" -d classes java/DmClassifier.java
  exec java "$LOG" -cp "$CP" DmClassifier "$@"
fi

echo "=== COMPILE DmClassifier.java ==="
javac -encoding UTF-8 -cp "lib/*" -d classes java/DmClassifier.java

echo "=== PREPROCESS (integrity audit + drop leaky stab) ==="
java "$LOG" -cp "$CP" DmClassifier preprocess --input datasets/Data_for_UCI_named.csv --clean-arff datasets/grid_stability_clean.arff

echo "=== TRAIN DECISIONTREE (J48 baseline) ==="
java "$LOG" -cp "$CP" DmClassifier train --algo j48 --train datasets/grid_stability_train.arff --model models/DECISIONTREE
echo "=== EVAL DECISIONTREE (10-fold CV seed 1) ==="
java "$LOG" -cp "$CP" DmClassifier eval --algo j48 --train datasets/grid_stability_train.arff --folds 10 --seed 1

echo "=== TRAIN RANDOMFOREST (Remove p1..p4 + RF -I 100 -S 1) ==="
java "$LOG" -cp "$CP" DmClassifier train --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets/grid_stability_train.arff --model models/RANDOMFOREST
echo "=== EVAL RANDOMFOREST (10-fold CV seed 1) ==="
java "$LOG" -cp "$CP" DmClassifier eval --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets/grid_stability_train.arff --folds 10 --seed 1

echo "=== PREDICT DECISIONTREE on 12-feature holdout ==="
java "$LOG" -cp "$CP" DmClassifier predict --model models/DECISIONTREE --test datasets/grid_stability_test.arff
echo "=== PREDICT RANDOMFOREST on 12-feature holdout ==="
java "$LOG" -cp "$CP" DmClassifier predict --model models/RANDOMFOREST --test datasets/grid_stability_test.arff

echo "=== CLUSTER SimpleKMeans K=4 (no_p) ==="
java "$LOG" -cp "$CP" DmClassifier cluster --data datasets/grid_stability_train.arff --k 4 --seed 42 --drop-cols p1,p2,p3,p4
echo "=== SEQMINE intra-episode reaction cascade ==="
java "$LOG" -cp "$CP" DmClassifier seqmine --train datasets/grid_stability_train.arff --test datasets/grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3

echo DONE