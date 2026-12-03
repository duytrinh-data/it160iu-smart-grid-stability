import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.logging.Level;
import java.util.logging.Logger;

import weka.classifiers.Classifier;
import weka.classifiers.evaluation.Evaluation;
import weka.classifiers.evaluation.NominalPrediction;
import weka.classifiers.evaluation.Prediction;
import weka.classifiers.bayes.NaiveBayes;
import weka.classifiers.functions.SMO;
import weka.classifiers.lazy.IBk;
import weka.classifiers.meta.FilteredClassifier;
import weka.classifiers.rules.ZeroR;
import weka.classifiers.trees.J48;
import weka.classifiers.trees.RandomForest;
import weka.clusterers.SimpleKMeans;
import weka.core.Attribute;
import weka.core.Capabilities;
import weka.core.DenseInstance;
import weka.core.Instance;
import weka.core.Instances;
import weka.core.OptionHandler;
import weka.core.SerializationHelper;
import weka.core.Utils;
import weka.core.converters.ArffSaver;
import weka.core.converters.CSVLoader;
import weka.core.converters.ConverterUtils.DataSource;
import weka.filters.Filter;
import weka.filters.MultiFilter;
import weka.filters.unsupervised.attribute.AddCluster;
import weka.filters.unsupervised.attribute.Remove;

/**
 * IT160IU Data Mining project (Fall 2026) - Weka-backed framework for UCI Dataset 471
 * (Decentralized Smart Grid Control, Arzamasov et al. 2018).
 *
 * Subcommands: preprocess | train | eval | predict | cluster | seqmine.
 * Every file argument accepts absolute OR relative paths. Errors exit with code 2 and a
 * clear "ERROR:" / "SCHEMA_MISMATCH:" message on stderr. Models are serialized together
 * with their training header so predict can reject misaligned test schemas.
 */
public class DmClassifier {

    private static final String[] FEATURES = {
        "tau1", "tau2", "tau3", "tau4", "p1", "p2", "p3", "p4", "g1", "g2", "g3", "g4"
    };
    private static final String TARGET = "stabf";
    private static final String LEAK_COL = "stab";
    private static final List<String> CLASS_ORDER = Arrays.asList("stable", "unstable");

    public static void main(String[] args) {
        Logger.getLogger("com.github.fommil.netlib").setLevel(Level.OFF);
        Logger.getLogger("org.netlib").setLevel(Level.OFF);
        Logger.getLogger("weka").setLevel(Level.SEVERE);
        try {
            run(args);
        } catch (Exception e) {
            System.err.println("ERROR: " + e.getMessage());
            System.exit(2);
        }
    }

    private static void run(String[] args) throws Exception {
        if (args.length == 0) {
            throw new IllegalArgumentException(
                "usage: DmClassifier <preprocess|train|eval|predict|cluster|seqmine> [flags]");
        }
        String mode = args[0].toLowerCase(Locale.US);
        Map<String, String> a = parseArgs(args);
        switch (mode) {
            case "preprocess": preprocess(a); break;
            case "train":      train(a);      break;
            case "eval":       eval(a);       break;
            case "predict":    predict(a);    break;
            case "cluster":    cluster(a);    break;
            case "seqmine":    seqmine(a);    break;
            default: throw new IllegalArgumentException("unknown mode: " + mode);
        }
    }

    // ------------------------------------------------------------------
    // Argument parsing (canonical flags + intuitive aliases)
    // ------------------------------------------------------------------
    private static Map<String, String> parseArgs(String[] args) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 1; i < args.length; i++) {
            String key = args[i];
            if (!key.startsWith("--")) throw new IllegalArgumentException("expected --flag, got: " + key);
            if (i + 1 >= args.length) throw new IllegalArgumentException("missing value for " + key);
            m.put(key, args[++i]);
        }
        return m;
    }

    private static String first(Map<String, String> a, String... keys) {
        for (String k : keys) if (a.containsKey(k)) return a.get(k);
        return null;
    }

    private static int intArg(Map<String, String> a, int def, String... keys) {
        String v = first(a, keys);
        return v == null ? def : Integer.parseInt(v.trim());
    }

    private static double dblArg(Map<String, String> a, double def, String... keys) {
        String v = first(a, keys);
        return v == null ? def : Double.parseDouble(v.trim());
    }

    /** Input data path: --train / --data / --input / --clean-arff / --train-arff all accepted. */
    private static String trainPath(Map<String, String> a) {
        return first(a, "--train", "--data", "--input", "--clean-arff", "--train-arff");
    }

    private static String testPath(Map<String, String> a) {
        return first(a, "--test", "--test-arff");
    }

    // ------------------------------------------------------------------
    // preprocess
    // ------------------------------------------------------------------
    private static void preprocess(Map<String, String> a) throws Exception {
        String input = first(a, "--input", "--raw");
        String cleanOut = first(a, "--clean-arff", "--clean-out");
        if (input == null) throw new IllegalArgumentException("preprocess requires --input <raw_csv>");
        if (cleanOut == null) throw new IllegalArgumentException("preprocess requires --clean-arff <out.arff>");
        String trainOut = first(a, "--train-arff");
        String testOut = first(a, "--test-arff");
        double testRatio = dblArg(a, 0.2, "--test-ratio");
        int seed = intArg(a, 42, "--seed");
        String jsonOut = first(a, "--json-out");

        CSVLoader loader = new CSVLoader();
        loader.setFile(Paths.get(requireFile(input)).toFile());
        Instances raw = loader.getDataSet();
        if (raw.numInstances() == 0) throw new IllegalArgumentException("empty dataset: " + input);

        int stabIdx = raw.attribute(LEAK_COL) == null ? -1 : raw.attribute(LEAK_COL).index();
        int stabfIdx = raw.attribute(TARGET) == null ? -1 : raw.attribute(TARGET).index();
        if (stabfIdx < 0) throw new IllegalArgumentException("missing target column '" + TARGET + "' in " + input);
        raw.setClassIndex(stabfIdx);
        if (!raw.classAttribute().isNominal())
            throw new IllegalArgumentException("class attribute must be nominal in " + input);

        Map<String, Object> missing = new LinkedHashMap<>();
        int missingTotal = 0;
        for (int c = 0; c < raw.numAttributes(); c++) {
            int cnt = 0;
            for (int i = 0; i < raw.numInstances(); i++) if (raw.instance(i).isMissing(c)) cnt++;
            missing.put(raw.attribute(c).name(), cnt);
            missingTotal += cnt;
        }

        // Leakage check: sign of stab must exactly determine stabf.
        int leakAgree = 0;
        if (stabIdx >= 0) {
            for (int i = 0; i < raw.numInstances(); i++) {
                Instance inst = raw.instance(i);
                boolean unstable = inst.value(stabIdx) > 0;
                boolean labelUnstable = inst.stringValue(stabfIdx).equals("unstable");
                if (unstable == labelUnstable) leakAgree++;
            }
        }

        // Power conservation |p1+p2+p3+p4|.
        double maxPowerResidual = 0;
        int[] pIdx = new int[4];
        boolean haveP = true;
        for (int j = 0; j < 4; j++) {
            Attribute at = raw.attribute("p" + (j + 1));
            if (at == null) { haveP = false; break; }
            pIdx[j] = at.index();
        }
        if (haveP) {
            for (int i = 0; i < raw.numInstances(); i++) {
                Instance inst = raw.instance(i);
                double s = inst.value(pIdx[0]) + inst.value(pIdx[1]) + inst.value(pIdx[2]) + inst.value(pIdx[3]);
                maxPowerResidual = Math.max(maxPowerResidual, Math.abs(s));
            }
        }

        // Drop stab by name.
        Instances clean = raw;
        List<String> dropped = new ArrayList<>();
        if (stabIdx >= 0) {
            Remove rm = new Remove();
            rm.setAttributeIndices(String.valueOf(stabIdx + 1));
            rm.setInputFormat(raw);
            clean = Filter.useFilter(raw, rm);
            dropped.add(LEAK_COL);
        }
        clean.setClassIndex(clean.attribute(TARGET).index());
        clean = reorderClassValues(clean, CLASS_ORDER);

        saveArff(clean, cleanOut);

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "preprocess");
        json.put("input", input);
        json.put("rawRows", raw.numInstances());
        json.put("rawCols", attrNames(raw));
        json.put("missingPerCol", missing);
        json.put("missingTotal", missingTotal);
        json.put("leakageAgreement", stabIdx >= 0 ? leakAgree : null);
        json.put("leakageRows", stabIdx >= 0 ? raw.numInstances() : null);
        json.put("powerBalanceMaxAbs", haveP ? maxPowerResidual : null);
        json.put("droppedCols", dropped);
        json.put("cleanRows", clean.numInstances());
        json.put("cleanCols", attrNames(clean));
        json.put("classCounts", classCounts(clean));
        json.put("cleanArff", cleanOut);

        if (trainOut != null && testOut != null) {
            Instances[] split = stratifiedSplit(clean, testRatio, seed);
            saveArff(split[0], trainOut);
            saveArff(split[1], testOut);
            Map<String, Object> sp = new LinkedHashMap<>();
            sp.put("seed", seed);
            sp.put("testRatio", testRatio);
            sp.put("method", "deterministic per-class stratified shuffle");
            sp.put("trainRows", split[0].numInstances());
            sp.put("testRows", split[1].numInstances());
            sp.put("trainClassCounts", classCounts(split[0]));
            sp.put("testClassCounts", classCounts(split[1]));
            sp.put("trainArff", trainOut);
            sp.put("testArff", testOut);
            json.put("split", sp);
        }

        writeJson(jsonOut, json);
        System.out.println("=== PREPROCESS ===");
        System.out.println("raw rows: " + raw.numInstances() + "  clean rows: " + clean.numInstances());
        System.out.println("dropped (leakage): " + dropped);
        System.out.println("class counts: " + classCounts(clean));
        if (stabIdx >= 0) System.out.println("leakage agreement: " + leakAgree + "/" + raw.numInstances());
        if (haveP) System.out.println("max |p1+p2+p3+p4|: " + maxPowerResidual);
        System.out.println("clean ARFF: " + Paths.get(cleanOut).toAbsolutePath());
        if (trainOut != null && testOut != null)
            System.out.println("split written: " + trainOut + " , " + testOut);
    }

    /** Rebuild the class attribute so its nominal values follow the requested order. */
    private static Instances reorderClassValues(Instances data, List<String> order) {
        Attribute cls = data.classAttribute();
        List<String> current = new ArrayList<>();
        for (int i = 0; i < cls.numValues(); i++) current.add(cls.value(i));
        if (current.equals(order)) return data;
        if (!current.containsAll(order) || current.size() != order.size())
            throw new IllegalArgumentException("class values " + current + " cannot be reordered to " + order);
        ArrayList<Attribute> atts = new ArrayList<>();
        for (int i = 0; i < data.numAttributes(); i++) {
            if (i == data.classIndex()) atts.add(new Attribute(cls.name(), order));
            else atts.add((Attribute) data.attribute(i).copy());
        }
        Instances out = new Instances(data.relationName(), atts, data.numInstances());
        for (int i = 0; i < data.numInstances(); i++) {
            double[] vals = data.instance(i).toDoubleArray();
            vals[data.classIndex()] = order.indexOf(cls.value((int) vals[data.classIndex()]));
            out.add(new DenseInstance(1.0, vals));
        }
        out.setClassIndex(data.classIndex());
        return out;
    }

    /** Deterministic per-class stratified shuffle; returns {train, test}. */
    private static Instances[] stratifiedSplit(Instances data, double testRatio, int seed) {
        int n = data.numInstances();
        List<Integer> trainIdx = new ArrayList<>();
        List<Integer> testIdx = new ArrayList<>();
        for (int c = 0; c < data.numClasses(); c++) {
            List<Integer> idx = new ArrayList<>();
            for (int i = 0; i < n; i++) if ((int) data.instance(i).classValue() == c) idx.add(i);
            Collections.shuffle(idx, new Random(seed));
            int nTest = (int) Math.round(idx.size() * testRatio);
            testIdx.addAll(idx.subList(0, nTest));
            trainIdx.addAll(idx.subList(nTest, idx.size()));
        }
        Collections.sort(trainIdx);
        Collections.sort(testIdx);
        return new Instances[]{subset(data, trainIdx), subset(data, testIdx)};
    }

    private static Instances subset(Instances data, List<Integer> idx) {
        Instances out = new Instances(data, 0);
        for (int i : idx) out.add(data.instance(i));
        return out;
    }

    // ------------------------------------------------------------------
    // train
    // ------------------------------------------------------------------
    private static void train(Map<String, String> a) throws Exception {
        String clf = first(a, "--clf", "--algo");
        if (clf == null) clf = "j48";
        String opts = first(a, "--clf-options", "--opts");
        String trainPath = trainPath(a);
        String modelPath = first(a, "--model");
        if (modelPath == null) modelPath = defaultModelName(clf);
        String dropCols = first(a, "--drop-cols");
        int addClusters = intArg(a, 0, "--add-clusters");
        String jsonOut = first(a, "--json-out");

        Instances train = readLabeled(trainPath);
        Classifier base = baseClassifier(clf, opts);
        Classifier model = wrapClassifier(base, train, dropCols, addClusters);

        long t0 = System.nanoTime();
        model.buildClassifier(train);
        long fitNanos = System.nanoTime() - t0;
        long buildMs = fitNanos / 1_000_000;

        ensureParent(modelPath);
        SerializationHelper.writeAll(modelPath, new Object[]{model, new Instances(train, 0)});

        Evaluation resub = new Evaluation(train);
        resub.evaluateModel(model, train);

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "train");
        json.put("clf", clf);
        json.put("clfOptions", effectiveOptions(clf, opts));
        json.put("trainPath", trainPath);
        json.put("modelPath", modelPath);
        json.put("rows", train.numInstances());
        json.put("numFeatures", train.numAttributes() - 1);
        json.put("dropCols", dropCols);
        json.put("addClusters", addClusters);
        json.put("classCounts", classCounts(train));
        json.put("buildMs", buildMs);
        json.put("fitNanos", fitNanos);
        json.put("resubstitution", true);
        json.putAll(metrics(resub, train));
        writeJson(jsonOut, json);

        System.out.println("=== TRAIN (" + clf + " " + effectiveOptions(clf, opts) + ") ===");
        if (clf.equals("j48") || clf.equals("zeror")) System.out.println(model.toString());
        System.out.println("=== RESUBSTITUTION (not a generalization estimate) ===");
        System.out.println(resub.toSummaryString());
        System.out.println("model written: " + Paths.get(modelPath).toAbsolutePath());
        System.out.println("build time ms: " + buildMs);
    }

    // ------------------------------------------------------------------
    // eval (cross-validation + single-fit timing)
    // ------------------------------------------------------------------
    private static void eval(Map<String, String> a) throws Exception {
        String clf = first(a, "--clf", "--algo");
        if (clf == null) clf = "j48";
        String opts = first(a, "--clf-options", "--opts");
        String trainPath = trainPath(a);
        int folds = intArg(a, 10, "--folds");
        int seed = intArg(a, 1, "--seed");
        String dropCols = first(a, "--drop-cols");
        int addClusters = intArg(a, 0, "--add-clusters");
        String jsonOut = first(a, "--json-out");

        Instances data = readLabeled(trainPath);
        Classifier template = wrapClassifier(baseClassifier(clf, opts), data, dropCols, addClusters);

        Evaluation ev = new Evaluation(data);
        long t0 = System.nanoTime();
        ev.crossValidateModel(template, data, folds, new Random(seed));
        long cvMs = (System.nanoTime() - t0) / 1_000_000;

        Classifier single = wrapClassifier(baseClassifier(clf, opts), data, dropCols, addClusters);
        long f0 = System.nanoTime();
        single.buildClassifier(data);
        long singleFitMs = (System.nanoTime() - f0) / 1_000_000;
        Evaluation resub = new Evaluation(data);
        long s0 = System.nanoTime();
        resub.evaluateModel(single, data);
        long singleScoreMs = (System.nanoTime() - s0) / 1_000_000;

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "eval");
        json.put("clf", clf);
        json.put("clfOptions", effectiveOptions(clf, opts));
        json.put("trainPath", trainPath);
        json.put("folds", folds);
        json.put("seed", seed);
        json.put("rows", data.numInstances());
        json.put("numFeatures", data.numAttributes() - 1);
        json.put("dropCols", dropCols);
        json.put("addClusters", addClusters);
        json.put("classCounts", classCounts(data));
        json.put("cvMs", cvMs);
        json.put("cvWallMs", cvMs);
        json.put("singleFitMs", singleFitMs);
        json.put("singleScoreMs", singleScoreMs);
        json.putAll(metrics(ev, data));
        writeJson(jsonOut, json);

        System.out.println("=== " + folds + "-FOLD CROSS-VALIDATION (seed " + seed + ") ===");
        System.out.println(ev.toSummaryString());
        System.out.println(ev.toClassDetailsString());
        System.out.println(ev.toMatrixString());
        System.out.println("cv total ms: " + cvMs + "  singleFitMs: " + singleFitMs + "  singleScoreMs: " + singleScoreMs);
    }

    // ------------------------------------------------------------------
    // predict
    // ------------------------------------------------------------------
    private static void predict(Map<String, String> a) throws Exception {
        String modelPath = first(a, "--model");
        String testPath = testPath(a);
        String predOut = first(a, "--pred-out", "--predictions-out");
        String jsonOut = first(a, "--json-out");
        if (modelPath == null) throw new IllegalArgumentException("predict requires --model <file>");
        if (testPath == null) throw new IllegalArgumentException("predict requires --test <arff>");

        long l0 = System.nanoTime();
        Object[] bundle = SerializationHelper.readAll(requireFile(modelPath));
        Classifier model;
        Instances modelHeader = null;
        if (bundle.length >= 2 && bundle[1] instanceof Instances) {
            model = (Classifier) bundle[0];
            modelHeader = (Instances) bundle[1];
        } else if (bundle.length >= 1 && bundle[0] instanceof Classifier) {
            model = (Classifier) bundle[0];
        } else {
            throw new IllegalArgumentException("model file does not contain a Classifier: " + modelPath);
        }
        long loadMs = (System.nanoTime() - l0) / 1_000_000;

        Instances test = readLabeled(testPath);
        boolean schemaChecked = false;
        if (modelHeader != null) {
            String mismatch = modelHeader.equalHeadersMsg(test);
            if (mismatch != null) {
                System.err.println("SCHEMA_MISMATCH: " + mismatch);
                System.exit(2);
            }
            schemaChecked = true;
        }

        Evaluation ev = new Evaluation(test);
        long t0 = System.nanoTime();
        ev.evaluateModel(model, test);
        long predictMs = (System.nanoTime() - t0) / 1_000_000;
        double msPer1k = test.numInstances() == 0 ? 0 : predictMs * 1000.0 / test.numInstances();

        System.out.println("=== HOLDOUT TEST (model loaded from binary) ===");
        System.out.println(ev.toSummaryString());
        System.out.println(ev.toClassDetailsString());
        System.out.println(ev.toMatrixString());
        System.out.println("load ms: " + loadMs + "  predict ms: " + predictMs + "  ms/1k: " + String.format(Locale.US, "%.3f", msPer1k));

        if (predOut != null) {
            int stableIdx = test.classAttribute().indexOfValue("stable");
            int unstableIdx = test.classAttribute().indexOfValue("unstable");
            if (stableIdx < 0) stableIdx = 0;
            if (unstableIdx < 0) unstableIdx = Math.min(1, test.numClasses() - 1);
            StringBuilder csv = new StringBuilder("index,actual,predicted,p_stable,p_unstable,correct\n");
            ArrayList<Prediction> preds = ev.predictions();
            for (int i = 0; i < preds.size(); i++) {
                NominalPrediction p = (NominalPrediction) preds.get(i);
                double[] dist = p.distribution();
                csv.append(i).append(',')
                   .append(test.classAttribute().value((int) p.actual())).append(',')
                   .append(test.classAttribute().value((int) p.predicted())).append(',')
                   .append(fmt(dist[stableIdx])).append(',')
                   .append(fmt(dist[unstableIdx])).append(',')
                   .append(p.actual() == p.predicted() ? 1 : 0).append('\n');
            }
            ensureParent(predOut);
            Files.write(Paths.get(predOut), csv.toString().getBytes(StandardCharsets.UTF_8));
            System.out.println("predictions written: " + Paths.get(predOut).toAbsolutePath());
        }

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "predict");
        json.put("modelPath", modelPath);
        json.put("testPath", testPath);
        json.put("rows", test.numInstances());
        json.put("classCounts", classCounts(test));
        json.put("schemaChecked", schemaChecked);
        json.put("loadMs", loadMs);
        json.put("predictMs", predictMs);
        json.put("msPer1k", round6(msPer1k));
        json.putAll(metrics(ev, test));
        writeJson(jsonOut, json);
    }

    // ------------------------------------------------------------------
    // cluster
    // ------------------------------------------------------------------
    private static void cluster(Map<String, String> a) throws Exception {
        String dataPath = trainPath(a);
        int k = intArg(a, 2, "--k");
        int seed = intArg(a, 42, "--seed");
        String dropCols = first(a, "--drop-cols");
        String jsonOut = first(a, "--json-out");

        Instances data = readLabeled(dataPath);
        List<String> removeNames = new ArrayList<>();
        removeNames.add(TARGET);
        if (dropCols != null && !dropCols.trim().isEmpty())
            for (String c : dropCols.split(",")) if (!c.trim().isEmpty()) removeNames.add(c.trim());
        int[] rmIdx = resolveIndices(data, removeNames);
        Remove rm = new Remove();
        rm.setAttributeIndices(join1based(rmIdx));
        rm.setInputFormat(data);
        Instances feats = Filter.useFilter(data, rm);

        SimpleKMeans km = new SimpleKMeans();
        km.setOptions(new String[]{"-N", String.valueOf(k), "-S", String.valueOf(seed), "-init", "1"});
        long t0 = System.nanoTime();
        km.buildClusterer(feats);
        long clusterMs = (System.nanoTime() - t0) / 1_000_000;

        int n = feats.numInstances();
        int[] assign = new int[n];
        int[][] contingency = new int[k][data.numClasses()];
        for (int i = 0; i < n; i++) {
            int c = km.clusterInstance(feats.instance(i));
            assign[i] = c;
            contingency[c][(int) data.instance(i).classValue()]++;
        }
        double[] sizes = km.getClusterSizes();
        Instances centroids = km.getClusterCentroids();
        int correct = 0;
        for (int c = 0; c < k; c++) {
            int maj = 0;
            for (int j = 1; j < data.numClasses(); j++) if (contingency[c][j] > contingency[c][maj]) maj = j;
            correct += contingency[c][maj];
        }
        double purity = n == 0 ? 0 : (double) correct / n;

        List<Object> centroidList = new ArrayList<>();
        for (int c = 0; c < centroids.numInstances(); c++) {
            Map<String, Object> row = new LinkedHashMap<>();
            for (int j = 0; j < centroids.numAttributes(); j++)
                row.put(centroids.attribute(j).name(), round6(centroids.instance(c).value(j)));
            centroidList.add(row);
        }
        List<Object> contList = new ArrayList<>();
        for (int c = 0; c < k; c++) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("cluster", c);
            for (int j = 0; j < data.numClasses(); j++) row.put(data.classAttribute().value(j), contingency[c][j]);
            contList.add(row);
        }

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "cluster");
        json.put("dataPath", dataPath);
        json.put("k", k);
        json.put("seed", seed);
        json.put("rows", n);
        json.put("droppedCols", removeNames);
        json.put("featureNames", attrNames(feats));
        json.put("clusterMs", clusterMs);
        json.put("sse", round6(km.getSquaredError()));
        json.put("clusterSizes", sizes);
        json.put("centroids", centroidList);
        json.put("contingency", contList);
        json.put("purity", round6(purity));
        json.put("majorityVoteAccuracyPct", round6(purity * 100));
        writeJson(jsonOut, json);

        System.out.println("=== SIMPLEKMEANS (k=" + k + ", seed=" + seed + ") ===");
        System.out.println("rows: " + n + "  features: " + feats.numAttributes());
        System.out.println("SSE: " + km.getSquaredError());
        System.out.println("cluster sizes: " + Arrays.toString(sizes));
        System.out.println("purity / majority-vote accuracy: " + String.format(Locale.US, "%.4f", purity));
        System.out.println("cluster ms: " + clusterMs);
    }

    // ------------------------------------------------------------------
    // seqmine (pure-Java PrefixSpan-style sequential pattern miner)
    // ------------------------------------------------------------------
    private static final String[] BIN_LABELS3 = {"Low", "Med", "High"};

    private static void seqmine(Map<String, String> a) throws Exception {
        String trainPath = first(a, "--train", "--data", "--train-arff");
        String testPath = testPath(a);
        int bins = intArg(a, 3, "--bins");
        double minSupport = dblArg(a, 0.06, "--min-support");
        double minConf = dblArg(a, 0.72, "--min-conf");
        int maxLen = intArg(a, 3, "--max-len");
        String jsonOut = first(a, "--json-out");
        if (trainPath == null) throw new IllegalArgumentException("seqmine requires --train <arff>");
        if (bins < 2) throw new IllegalArgumentException("--bins must be >= 2");

        long t0 = System.nanoTime();
        Instances train = readLabeled(trainPath);
        Instances test = testPath == null ? null : readLabeled(testPath);

        String[] seqFeatures = {"tau1", "tau2", "tau3", "tau4", "g1", "g2", "g3", "g4"};
        Map<String, double[]> edges = new LinkedHashMap<>();
        for (String f : seqFeatures) {
            Attribute at = train.attribute(f);
            if (at == null) throw new IllegalArgumentException("seqmine missing feature: " + f);
            edges.put(f, quantileEdges(train, at.index(), bins));
        }
        String[] labels = binLabels(bins);
        String[] itemNames = buildItemNames(labels);
        int numItems = itemNames.length;

        int[][][] trainSeqs = buildSequences(train, edges, bins);
        int[] trainClass = classArray(train);
        int nTrain = trainSeqs.length;
        int numClasses = train.numClasses();
        int[] classTotals = new int[numClasses];
        for (int c : trainClass) classTotals[c]++;
        double[] priors = new double[numClasses];
        for (int c = 0; c < numClasses; c++) priors[c] = (double) classTotals[c] / nTrain;

        int minSupCount = (int) Math.ceil(minSupport * nTrain);
        SeqMiner miner = new SeqMiner(trainSeqs, trainClass, numItems, numClasses, minSupCount, maxLen);
        int[] all = new int[nTrain];
        for (int i = 0; i < nTrain; i++) all[i] = i;
        miner.extend(new ArrayList<int[]>(), all);

        List<Rule> rules = new ArrayList<>();
        for (Map.Entry<String, PatInfo> e : miner.patterns.entrySet()) {
            PatInfo pi = e.getValue();
            for (int c = 0; c < numClasses; c++) {
                if (pi.support == 0) continue;
                double conf = (double) pi.classCount[c] / pi.support;
                if (conf >= minConf) {
                    Rule r = new Rule();
                    r.key = e.getKey();
                    r.pattern = miner.decode(e.getKey(), itemNames);
                    r.classLabel = train.classAttribute().value(c);
                    r.classIndex = c;
                    r.support = pi.support;
                    r.supportPct = 100.0 * pi.support / nTrain;
                    r.confidence = conf;
                    r.lift = priors[c] == 0 ? 0 : conf / priors[c];
                    r.closed = pi.closed;
                    rules.add(r);
                }
            }
        }
        rules.sort((x, y) -> {
            int cmp = Double.compare(y.lift, x.lift);
            if (cmp != 0) return cmp;
            cmp = Double.compare(y.confidence, x.confidence);
            if (cmp != 0) return cmp;
            return Integer.compare(y.support, x.support);
        });
        int topN = Math.min(30, rules.size());
        List<Rule> top = rules.subList(0, topN);

        int[][][] testSeqs = null;
        int[] testClass = null;
        double[] testPriors = null;
        if (test != null) {
            testSeqs = buildSequences(test, edges, bins);
            testClass = classArray(test);
            int[] tc = new int[numClasses];
            for (int c : testClass) tc[c]++;
            testPriors = new double[numClasses];
            for (int c = 0; c < numClasses; c++) testPriors[c] = test.numInstances() == 0 ? 0 : (double) tc[c] / test.numInstances();
            for (Rule r : top) {
                int[][] pat = miner.encode(r.key);
                int hit = 0, hitClass = 0;
                for (int i = 0; i < testSeqs.length; i++) {
                    if (contains(testSeqs[i], pat)) {
                        hit++;
                        if (testClass[i] == r.classIndex) hitClass++;
                    }
                }
                r.holdoutSupport = testSeqs.length == 0 ? 0 : (double) hit / testSeqs.length;
                r.holdoutConfidence = hit == 0 ? 0 : (double) hitClass / hit;
                r.holdoutLift = testPriors[r.classIndex] == 0 ? 0 : r.holdoutConfidence / testPriors[r.classIndex];
                r.holdoutHits = hit;
            }
        }
        long seqmineMs = (System.nanoTime() - t0) / 1_000_000;

        int closedCount = 0;
        for (PatInfo pi : miner.patterns.values()) if (pi.closed) closedCount++;

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("mode", "seqmine");
        json.put("sequenceDefinition",
            "Intra-Episode Reaction-Delay Sequence: UCI 471 has no wall-clock timestamp column, so each row is "
            + "turned into a 4-step physical reaction cascade ordered by participant response lag. Step 0 is the "
            + "producer (tau1, g1); steps 1-3 are consumers 2..4 sorted by ascending tau_j. No fake row timestamps "
            + "are fabricated. Items encode quantile bins (Low/Med/High) of tau and price-elasticity g.");
        json.put("trainPath", trainPath);
        json.put("testPath", testPath);
        json.put("bins", bins);
        json.put("binLabels", labels);
        json.put("binEdges", edges);
        json.put("minSupport", minSupport);
        json.put("minConf", minConf);
        json.put("maxLen", maxLen);
        json.put("trainRows", nTrain);
        json.put("testRows", test == null ? null : test.numInstances());
        Map<String, Object> priorMap = new LinkedHashMap<>();
        for (int c = 0; c < numClasses; c++) priorMap.put(train.classAttribute().value(c), round6(priors[c]));
        json.put("classPriors", priorMap);
        json.put("numFrequentPatterns", miner.patterns.size());
        json.put("numClosedPatterns", closedCount);
        json.put("numRules", rules.size());
        List<Object> ruleList = new ArrayList<>();
        for (Rule r : top) {
            Map<String, Object> rm = new LinkedHashMap<>();
            rm.put("pattern", r.pattern);
            rm.put("class", r.classLabel);
            rm.put("support", r.support);
            rm.put("supportPct", round6(r.supportPct));
            rm.put("confidence", round6(r.confidence));
            rm.put("lift", round6(r.lift));
            rm.put("closed", r.closed);
            if (test != null) {
                Map<String, Object> h = new LinkedHashMap<>();
                h.put("hits", r.holdoutHits);
                h.put("support", round6(r.holdoutSupport));
                h.put("confidence", round6(r.holdoutConfidence));
                h.put("lift", round6(r.holdoutLift));
                rm.put("holdout", h);
            }
            ruleList.add(rm);
        }
        json.put("topRules", ruleList);
        json.put("seqmineMs", seqmineMs);
        writeJson(jsonOut, json);

        System.out.println("=== SEQMINE (Intra-Episode Reaction-Delay Sequence) ===");
        System.out.println("NOTE: UCI 471 has no wall-clock timestamp; sequences are ordered by participant");
        System.out.println("      reaction lag tau1, tau_(2), tau_(3), tau_(4) (no fabricated timestamps).");
        System.out.println("train rows: " + nTrain + "  bins: " + bins + "  minSupport: " + minSupport + "  minConf: " + minConf + "  maxLen: " + maxLen);
        System.out.println("frequent patterns: " + miner.patterns.size() + "  closed: " + closedCount + "  rules: " + rules.size());
        System.out.println("top rules (ranked by lift, confidence):");
        for (int i = 0; i < Math.min(10, top.size()); i++) {
            Rule r = top.get(i);
            System.out.println(String.format(Locale.US, "  [%d] %s => %s  sup=%.4f conf=%.4f lift=%.4f",
                i + 1, r.pattern, r.classLabel, r.supportPct / 100, r.confidence, r.lift));
        }
        System.out.println("seqmine ms: " + seqmineMs);
    }

    /** Quantile bin edges computed strictly from the given (training) data. */
    private static double[] quantileEdges(Instances data, int attrIdx, int bins) {
        double[] vals = new double[data.numInstances()];
        for (int i = 0; i < data.numInstances(); i++) vals[i] = data.instance(i).value(attrIdx);
        Arrays.sort(vals);
        double[] edges = new double[bins - 1];
        for (int b = 1; b < bins; b++) {
            double q = (double) b / bins;
            int idx = (int) Math.floor(q * (vals.length - 1));
            edges[b - 1] = vals[Math.max(0, Math.min(idx, vals.length - 1))];
        }
        return edges;
    }

    private static String[] binLabels(int bins) {
        if (bins == 3) return BIN_LABELS3;
        String[] l = new String[bins];
        for (int i = 0; i < bins; i++) l[i] = "Q" + (i + 1);
        return l;
    }

    private static String[] buildItemNames(String[] labels) {
        int b = labels.length;
        String[] names = new String[4 * b];
        String[] groups = {"P_tau", "P_g", "C_tau", "C_g"};
        for (int g = 0; g < 4; g++)
            for (int i = 0; i < b; i++)
                names[g * b + i] = groups[g] + "=" + labels[i];
        return names;
    }

    private static int binOf(double v, double[] edges) {
        int b = 0;
        for (double e : edges) if (v > e) b++;
        return b;
    }

    /** Build the 4-step reaction cascade for every instance. */
    private static int[][][] buildSequences(Instances data, Map<String, double[]> edges, int bins) {
        int n = data.numInstances();
        int[][][] seqs = new int[n][4][2];
        int tau1 = data.attribute("tau1").index(), g1 = data.attribute("g1").index();
        int[] tauC = {data.attribute("tau2").index(), data.attribute("tau3").index(), data.attribute("tau4").index()};
        int[] gC = {data.attribute("g2").index(), data.attribute("g3").index(), data.attribute("g4").index()};
        for (int i = 0; i < n; i++) {
            Instance inst = data.instance(i);
            seqs[i][0][0] = binOf(inst.value(tau1), edges.get("tau1"));
            seqs[i][0][1] = bins + binOf(inst.value(g1), edges.get("g1"));
            Integer[] order = {0, 1, 2};
            final Instance fi = inst;
            final int[] ft = tauC;
            Arrays.sort(order, (x, y) -> {
                int cmp = Double.compare(fi.value(ft[x]), fi.value(ft[y]));
                return cmp != 0 ? cmp : Integer.compare(x, y);
            });
            for (int step = 0; step < 3; step++) {
                int j = order[step];
                seqs[i][step + 1][0] = 2 * bins + binOf(inst.value(tauC[j]), edges.get("tau" + (j + 2)));
                seqs[i][step + 1][1] = 3 * bins + binOf(inst.value(gC[j]), edges.get("g" + (j + 2)));
            }
        }
        return seqs;
    }

    private static int[] classArray(Instances data) {
        int[] c = new int[data.numInstances()];
        for (int i = 0; i < c.length; i++) c[i] = (int) data.instance(i).classValue();
        return c;
    }

    private static boolean stepContains(int[] step, int[] itemset) {
        for (int item : itemset) {
            boolean ok = false;
            for (int s : step) if (s == item) { ok = true; break; }
            if (!ok) return false;
        }
        return true;
    }

    /** Greedy earliest-match subsequence containment. */
    private static boolean contains(int[][] seq, int[][] pattern) {
        int pos = 0;
        for (int[] itemset : pattern) {
            int found = -1;
            for (int t = pos; t < seq.length; t++) {
                if (stepContains(seq[t], itemset)) { found = t; break; }
            }
            if (found < 0) return false;
            pos = found + 1;
        }
        return true;
    }

    private static final class PatInfo {
        int support;
        int[] classCount;
        boolean closed = true;
        PatInfo(int support, int[] classCount) { this.support = support; this.classCount = classCount; }
    }

    private static final class Rule {
        String key, pattern, classLabel;
        int classIndex, support, holdoutHits;
        double supportPct, confidence, lift;
        double holdoutSupport, holdoutConfidence, holdoutLift;
        boolean closed;
    }

    /** PrefixSpan-style pattern growth with parent-matched pruning (correct greedy containment). */
    private static final class SeqMiner {
        final int[][][] seqs;
        final int[] seqClass;
        final int numItems, numClasses, minSupCount, maxLen;
        final LinkedHashMap<String, PatInfo> patterns = new LinkedHashMap<>();

        SeqMiner(int[][][] seqs, int[] seqClass, int numItems, int numClasses, int minSupCount, int maxLen) {
            this.seqs = seqs; this.seqClass = seqClass; this.numItems = numItems;
            this.numClasses = numClasses; this.minSupCount = minSupCount; this.maxLen = maxLen;
        }

        void extend(List<int[]> prefix, int[] matched) {
            if (!prefix.isEmpty()) {
                int[] cc = new int[numClasses];
                for (int si : matched) cc[seqClass[si]]++;
                patterns.put(key(prefix), new PatInfo(matched.length, cc));
            }
            if (prefix.size() < maxLen) {
                for (int item = 0; item < numItems; item++) {
                    List<int[]> cand = new ArrayList<>(prefix);
                    cand.add(new int[]{item});
                    int[] m = filterMatched(cand, matched);
                    if (m.length >= minSupCount) {
                        if (!prefix.isEmpty() && m.length == matched.length) markOpen(prefix);
                        extend(cand, m);
                    }
                }
            }
            if (!prefix.isEmpty()) {
                int[] last = prefix.get(prefix.size() - 1);
                int maxItem = last[last.length - 1];
                for (int item = maxItem + 1; item < numItems; item++) {
                    int[] newLast = Arrays.copyOf(last, last.length + 1);
                    newLast[last.length] = item;
                    List<int[]> cand = new ArrayList<>(prefix.subList(0, prefix.size() - 1));
                    cand.add(newLast);
                    int[] m = filterMatched(cand, matched);
                    if (m.length >= minSupCount) {
                        if (m.length == matched.length) markOpen(prefix);
                        extend(cand, m);
                    }
                }
            }
        }

        private void markOpen(List<int[]> prefix) {
            PatInfo pi = patterns.get(key(prefix));
            if (pi != null) pi.closed = false;
        }

        int[] filterMatched(List<int[]> pattern, int[] candidates) {
            int[][] pat = pattern.toArray(new int[0][]);
            int[] buf = new int[candidates.length];
            int n = 0;
            for (int si : candidates) if (contains(seqs[si], pat)) buf[n++] = si;
            return Arrays.copyOf(buf, n);
        }

        String key(List<int[]> pattern) {
            StringBuilder sb = new StringBuilder();
            for (int s = 0; s < pattern.size(); s++) {
                if (s > 0) sb.append('>');
                int[] is = pattern.get(s);
                for (int i = 0; i < is.length; i++) {
                    if (i > 0) sb.append('+');
                    sb.append(is[i]);
                }
            }
            return sb.toString();
        }

        int[][] encode(String key) {
            String[] steps = key.split(">");
            int[][] pat = new int[steps.length][];
            for (int s = 0; s < steps.length; s++) {
                String[] items = steps[s].split("\\+");
                pat[s] = new int[items.length];
                for (int i = 0; i < items.length; i++) pat[s][i] = Integer.parseInt(items[i]);
            }
            return pat;
        }

        String decode(String key, String[] itemNames) {
            int[][] pat = encode(key);
            StringBuilder sb = new StringBuilder();
            for (int s = 0; s < pat.length; s++) {
                if (s > 0) sb.append(" -> ");
                for (int i = 0; i < pat[s].length; i++) {
                    if (i > 0) sb.append(" & ");
                    sb.append(itemNames[pat[s][i]]);
                }
            }
            return sb.toString();
        }
    }

    // ------------------------------------------------------------------
    // Classifier factory + filter wrapping
    // ------------------------------------------------------------------
    private static Classifier baseClassifier(String clf, String options) throws Exception {
        Classifier c;
        String opts = options;
        switch (clf.toLowerCase(Locale.US)) {
            case "j48": c = new J48(); break;
            case "rf":
                c = new RandomForest();
                if (opts == null || opts.trim().isEmpty()) opts = "-I 100 -S 1";
                break;
            case "smo": c = new SMO(); break;
            case "ibk":
                c = new IBk();
                if (opts == null || opts.trim().isEmpty()) opts = "-K 5";
                break;
            case "nb": c = new NaiveBayes(); break;
            case "zeror": c = new ZeroR(); break;
            default: throw new IllegalArgumentException("unknown classifier: " + clf + " (j48|rf|smo|ibk|nb|zeror)");
        }
        if (opts != null && !opts.trim().isEmpty()) ((OptionHandler) c).setOptions(Utils.splitOptions(opts));
        return c;
    }

    private static String effectiveOptions(String clf, String options) {
        if (options != null && !options.trim().isEmpty()) return options;
        switch (clf.toLowerCase(Locale.US)) {
            case "rf": return "-I 100 -S 1";
            case "ibk": return "-K 5";
            default: return "";
        }
    }

    /** Wrap base classifier in FilteredClassifier when --drop-cols / --add-clusters are used. */
    private static Classifier wrapClassifier(Classifier base, Instances train, String dropCols, int addClusters) throws Exception {
        boolean doRemove = dropCols != null && !dropCols.trim().isEmpty();
        boolean doCluster = addClusters > 0;
        if (!doRemove && !doCluster) return base;

        List<Filter> filters = new ArrayList<>();
        int classIdx1 = train.classIndex() + 1;
        int[] rmIdx = null;
        if (doRemove) {
            List<String> names = new ArrayList<>();
            for (String c : dropCols.split(",")) if (!c.trim().isEmpty()) names.add(c.trim());
            rmIdx = resolveIndices(train, names);
            Remove rm = new Remove();
            rm.setAttributeIndices(join1based(rmIdx));
            filters.add(rm);
        }
        if (doCluster) {
            int ignoreIdx1 = classIdx1;
            if (rmIdx != null) {
                int removedBefore = 0;
                for (int idx : rmIdx) if (idx < classIdx1) removedBefore++;
                ignoreIdx1 = classIdx1 - removedBefore;
            }
            SimpleKMeans km = new SimpleKMeans();
            km.setOptions(new String[]{"-N", String.valueOf(addClusters), "-S", "42"});
            AddCluster ac = new AddCluster();
            ac.setClusterer(km);
            ac.setIgnoredAttributeIndices(String.valueOf(ignoreIdx1));
            filters.add(ac);
        }
        Filter filter;
        if (filters.size() == 1) {
            filter = filters.get(0);
        } else {
            MultiFilter mf = new MultiFilter();
            mf.setFilters(filters.toArray(new Filter[0]));
            filter = mf;
        }
        FilteredClassifier fc = new FilteredClassifier();
        fc.setFilter(filter);
        fc.setClassifier(new FixedSeedClassifier(base));
        return fc;
    }

    /**
     * Weka's FilteredClassifier re-seeds any Randomizable base classifier (e.g. RandomForest)
     * with a data-dependent value, which breaks reproducibility against direct training. This
     * delegate hides Randomizable so the wrapped classifier keeps its own configured seed while
     * the filter still provides schema-safe column removal at predict time.
     */
    @SuppressWarnings("serial") // base is always a Serializable Weka classifier at runtime
    private static final class FixedSeedClassifier implements Classifier, OptionHandler, java.io.Serializable {
        private static final long serialVersionUID = 1L;
        private final Classifier base;

        FixedSeedClassifier(Classifier base) { this.base = base; }

        @Override public void buildClassifier(Instances data) throws Exception { base.buildClassifier(data); }
        @Override public double classifyInstance(Instance inst) throws Exception { return base.classifyInstance(inst); }
        @Override public double[] distributionForInstance(Instance inst) throws Exception { return base.distributionForInstance(inst); }
        @Override public Capabilities getCapabilities() { return base.getCapabilities(); }
        @Override public void setOptions(String[] options) throws Exception { ((OptionHandler) base).setOptions(options); }
        @Override public String[] getOptions() { return ((OptionHandler) base).getOptions(); }
        @Override public java.util.Enumeration<weka.core.Option> listOptions() { return ((OptionHandler) base).listOptions(); }
        @Override public String toString() { return base.toString(); }
    }

    private static String defaultModelName(String clf) {
        switch (clf.toLowerCase(Locale.US)) {
            case "j48": return "DECISIONTREE";
            case "rf": return "RANDOMFOREST";
            case "smo": return "SMO";
            case "ibk": return "IBK";
            case "nb": return "NAIVEBAYES";
            case "zeror": return "ZEROR";
            default: return clf.toUpperCase(Locale.US);
        }
    }

    // ------------------------------------------------------------------
    // IO + schema helpers
    // ------------------------------------------------------------------
    private static Instances readLabeled(String path) throws Exception {
        String p = requireFile(path);
        Instances data = DataSource.read(p);
        if (data.numInstances() == 0) throw new IllegalArgumentException("empty dataset: " + p);
        data.setClassIndex(data.numAttributes() - 1);
        if (!data.classAttribute().isNominal())
            throw new IllegalArgumentException("class attribute must be nominal (got numeric) in " + p);
        return data;
    }

    private static String requireFile(String path) {
        if (path == null) throw new IllegalArgumentException("missing required file argument");
        if (!Files.exists(Paths.get(path)))
            throw new IllegalArgumentException("file not found: " + path + " (absolute or relative paths both accepted)");
        return path;
    }

    private static Path ensureParent(String path) throws IOException {
        Path p = Paths.get(path);
        Path parent = p.toAbsolutePath().getParent();
        if (parent != null) Files.createDirectories(parent);
        return p;
    }

    private static void saveArff(Instances data, String path) throws Exception {
        ensureParent(path);
        ArffSaver saver = new ArffSaver();
        saver.setInstances(data);
        saver.setFile(Paths.get(path).toFile());
        saver.writeBatch();
    }

    /** Resolve 1-based attribute indices by exact column name. */
    private static int[] resolveIndices(Instances data, List<String> names) {
        int[] idx = new int[names.size()];
        for (int i = 0; i < names.size(); i++) {
            Attribute at = data.attribute(names.get(i));
            if (at == null) throw new IllegalArgumentException("column not found: " + names.get(i));
            idx[i] = at.index() + 1;
        }
        return idx;
    }

    private static String join1based(int[] idx) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < idx.length; i++) {
            if (i > 0) sb.append(',');
            sb.append(idx[i]);
        }
        return sb.toString();
    }

    private static List<String> attrNames(Instances data) {
        List<String> names = new ArrayList<>();
        for (int i = 0; i < data.numAttributes(); i++) names.add(data.attribute(i).name());
        return names;
    }

    private static Map<String, Object> classCounts(Instances data) {
        Map<String, Object> m = new LinkedHashMap<>();
        int[] counts = data.attributeStats(data.classIndex()).nominalCounts;
        for (int c = 0; c < data.numClasses(); c++) m.put(data.classAttribute().value(c), counts[c]);
        return m;
    }

    // ------------------------------------------------------------------
    // Metrics
    // ------------------------------------------------------------------
    private static Map<String, Object> metrics(Evaluation ev, Instances data) throws Exception {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("accuracyPct", round6(ev.pctCorrect()));
        m.put("kappa", round6(ev.kappa()));
        m.put("mae", round6(ev.meanAbsoluteError()));
        m.put("rmse", round6(ev.rootMeanSquaredError()));
        m.put("weightedPrecision", round6(ev.weightedPrecision()));
        m.put("weightedRecall", round6(ev.weightedRecall()));
        m.put("weightedF1", round6(ev.weightedFMeasure()));
        m.put("weightedRocAuc", round6(ev.weightedAreaUnderROC()));
        Map<String, Object> perClass = new LinkedHashMap<>();
        for (int c = 0; c < data.numClasses(); c++) {
            Map<String, Object> pc = new LinkedHashMap<>();
            pc.put("precision", round6(ev.precision(c)));
            pc.put("recall", round6(ev.recall(c)));
            pc.put("f1", round6(ev.fMeasure(c)));
            pc.put("rocAuc", round6(ev.areaUnderROC(c)));
            perClass.put(data.classAttribute().value(c), pc);
        }
        m.put("perClass", perClass);
        double[][] cm = ev.confusionMatrix();
        List<Object> matrix = new ArrayList<>();
        for (double[] row : cm) {
            List<Long> r = new ArrayList<>();
            for (double v : row) r.add(Math.round(v));
            matrix.add(r);
        }
        m.put("confusionMatrix", matrix);
        return m;
    }

    private static double round6(double v) {
        if (Double.isNaN(v) || Double.isInfinite(v)) return v;
        return Math.round(v * 1e6) / 1e6;
    }

    private static String fmt(double v) {
        return String.format(Locale.US, "%.6f", v);
    }

    // ------------------------------------------------------------------
    // Minimal JSON writer (LinkedHashMap / List / arrays / numbers / strings)
    // ------------------------------------------------------------------
    private static void writeJson(String path, Object obj) throws IOException {
        if (path == null) return;
        ensureParent(path);
        StringBuilder sb = new StringBuilder();
        appendJson(obj, sb, 0);
        sb.append('\n');
        Files.write(Paths.get(path), sb.toString().getBytes(StandardCharsets.UTF_8));
    }

    private static void appendJson(Object o, StringBuilder sb, int indent) {
        if (o == null) { sb.append("null"); return; }
        if (o instanceof String) { sb.append('"').append(esc((String) o)).append('"'); return; }
        if (o instanceof Boolean) { sb.append(o.toString()); return; }
        if (o instanceof Double || o instanceof Float) {
            double d = ((Number) o).doubleValue();
            if (Double.isNaN(d) || Double.isInfinite(d)) sb.append("null");
            else sb.append(num(d));
            return;
        }
        if (o instanceof Number) { sb.append(o.toString()); return; }
        String pad = repeat(indent);
        String padIn = repeat(indent + 1);
        if (o instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) o;
            if (map.isEmpty()) { sb.append("{}"); return; }
            sb.append("{\n");
            int i = 0;
            for (Map.Entry<?, ?> e : map.entrySet()) {
                sb.append(padIn).append('"').append(esc(String.valueOf(e.getKey()))).append("\": ");
                appendJson(e.getValue(), sb, indent + 1);
                if (++i < map.size()) sb.append(',');
                sb.append('\n');
            }
            sb.append(pad).append('}');
            return;
        }
        if (o instanceof Iterable) {
            List<Object> list = new ArrayList<>();
            for (Object x : (Iterable<?>) o) list.add(x);
            appendList(list, sb, indent);
            return;
        }
        if (o instanceof int[]) {
            List<Object> list = new ArrayList<>();
            for (int x : (int[]) o) list.add(x);
            appendList(list, sb, indent);
            return;
        }
        if (o instanceof long[]) {
            List<Object> list = new ArrayList<>();
            for (long x : (long[]) o) list.add(x);
            appendList(list, sb, indent);
            return;
        }
        if (o instanceof double[]) {
            List<Object> list = new ArrayList<>();
            for (double x : (double[]) o) list.add(x);
            appendList(list, sb, indent);
            return;
        }
        if (o instanceof Object[]) {
            appendList(Arrays.asList((Object[]) o), sb, indent);
            return;
        }
        sb.append('"').append(esc(o.toString())).append('"');
    }

    private static void appendList(List<Object> list, StringBuilder sb, int indent) {
        if (list.isEmpty()) { sb.append("[]"); return; }
        boolean scalar = true;
        for (Object x : list) if (x instanceof Map || x instanceof Iterable || x instanceof Object[]) { scalar = false; break; }
        String pad = repeat(indent);
        String padIn = repeat(indent + 1);
        if (scalar) {
            sb.append('[');
            for (int i = 0; i < list.size(); i++) {
                if (i > 0) sb.append(", ");
                appendJson(list.get(i), sb, indent);
            }
            sb.append(']');
        } else {
            sb.append("[\n");
            for (int i = 0; i < list.size(); i++) {
                sb.append(padIn);
                appendJson(list.get(i), sb, indent + 1);
                if (i + 1 < list.size()) sb.append(',');
                sb.append('\n');
            }
            sb.append(pad).append(']');
        }
    }

    private static String num(double d) {
        if (d == Math.rint(d) && Math.abs(d) < 1e15) return String.valueOf((long) d);
        return Double.toString(d);
    }

    private static String repeat(int n) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) sb.append("  ");
        return sb.toString();
    }

    private static String esc(String s) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default:
                    if (c < 0x20) sb.append(String.format("\\u%04x", (int) c));
                    else sb.append(c);
            }
        }
        return sb.toString();
    }
}
