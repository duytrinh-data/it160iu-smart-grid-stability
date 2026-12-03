@echo off
setlocal
rem IT160IU Data Mining - Fall 2026 submission runner (Windows). Requires Java 17+.
rem Run from this code/ directory.  Usage:
rem   run.bat             -> compile + preprocess + train/eval both models + predict + cluster + seqmine
rem   run.bat <cmd> ...   -> forward a custom DmClassifier subcommand
cd /d "%~dp0"
set "LOG=-Djava.util.logging.config.file=logging.properties"
set "CP=classes;lib/*"

if not "%~1"=="" (
  javac -encoding UTF-8 -cp "lib/*" -d classes java\DmClassifier.java || exit /b 1
  java %LOG% -cp "%CP%" DmClassifier %*
  exit /b %errorlevel%
)

echo === COMPILE DmClassifier.java ===
javac -encoding UTF-8 -cp "lib/*" -d classes java\DmClassifier.java || exit /b 1

echo === PREPROCESS (integrity audit + drop leaky stab) ===
java %LOG% -cp "%CP%" DmClassifier preprocess --input datasets\Data_for_UCI_named.csv --clean-arff datasets\grid_stability_clean.arff || exit /b 1

echo === TRAIN DECISIONTREE (J48 baseline) ===
java %LOG% -cp "%CP%" DmClassifier train --algo j48 --train datasets\grid_stability_train.arff --model models\DECISIONTREE || exit /b 1
echo === EVAL DECISIONTREE (10-fold CV seed 1) ===
java %LOG% -cp "%CP%" DmClassifier eval --algo j48 --train datasets\grid_stability_train.arff --folds 10 --seed 1 || exit /b 1

echo === TRAIN RANDOMFOREST (Remove p1..p4 + RF -I 100 -S 1) ===
java %LOG% -cp "%CP%" DmClassifier train --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets\grid_stability_train.arff --model models\RANDOMFOREST || exit /b 1
echo === EVAL RANDOMFOREST (10-fold CV seed 1) ===
java %LOG% -cp "%CP%" DmClassifier eval --algo rf --opts "-I 100 -S 1" --drop-cols p1,p2,p3,p4 --train datasets\grid_stability_train.arff --folds 10 --seed 1 || exit /b 1

echo === PREDICT DECISIONTREE on 12-feature holdout ===
java %LOG% -cp "%CP%" DmClassifier predict --model models\DECISIONTREE --test datasets\grid_stability_test.arff || exit /b 1
echo === PREDICT RANDOMFOREST on 12-feature holdout ===
java %LOG% -cp "%CP%" DmClassifier predict --model models\RANDOMFOREST --test datasets\grid_stability_test.arff || exit /b 1

echo === CLUSTER SimpleKMeans K=4 (no_p) ===
java %LOG% -cp "%CP%" DmClassifier cluster --data datasets\grid_stability_train.arff --k 4 --seed 42 --drop-cols p1,p2,p3,p4 || exit /b 1
echo === SEQMINE intra-episode reaction cascade ===
java %LOG% -cp "%CP%" DmClassifier seqmine --train datasets\grid_stability_train.arff --test datasets\grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3 || exit /b 1

echo DONE
endlocal