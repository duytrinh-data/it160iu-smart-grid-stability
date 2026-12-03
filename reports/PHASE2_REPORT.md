# REPORT PHASE 2 — Classifier thứ nhất bằng Weka trong Java (Step 2, 20 điểm)

> Project cuối kỳ IT160IU Data Mining, Fall 2026 · Ngày thực hiện: 13/11/2026
> **Phân công (Duy chốt 13/11/2026):** AI làm toàn bộ tech/code; Duy verify đầu ra và nắm ruột qua report + Q&A.
> **Trạng thái packet:** `Draft` — chờ Duy verify đầu ra và giải thích lại checkpoint; reviewer cổng lớn của môn là GV thực hành. Không tự đánh dấu Approved.
> **Kỷ luật:** hợp đồng công thức × thế số × đáp án + đối soát mọi view (chuẩn `01_Meta Agentic BA`, mục 7 report Phase 1). Mọi con số truy được về `reports/phase2_runs/*.json` và `*.stdout.log`.
> Tiền đề: report Phase 1 (data sạch 10.000 dòng, bỏ cột stab vì leakage, nhãn lệch 63,8/36,2).

---

## 1. Câu hỏi thực tế cần trả lời

Step 2 của đề hỏi: viết chương trình Java dùng thư viện Weka huấn luyện một thuật toán phân loại trên data ARFF, lưu được model ra file binary đặt tên theo method, và chạy được với cả đường dẫn tuyệt đối lẫn tương đối. Report này trả lời thêm ba câu để Duy verify:

1. Mô hình baseline học được gì thật, hay chỉ đoán bừa theo lớp đông? (so với mốc 63,8%)
2. Con số nào là ước lượng trung thực của chất lượng mô hình, con số nào là ảo giác? (training vs cross-validation vs holdout)
3. Chương trình có đúng ràng buộc đề không: model binary tên `DECISIONTREE`, path tuyệt đối + tương đối, chạy lại ra cùng kết quả?

## 2. Các chỉ số đã nhìn và cột dữ liệu dùng để tính

- **Accuracy**: đếm dòng đoán đúng chia tổng dòng. Tính riêng trên ba population khác nhau: training (resubstitution), 10-fold CV trên train, holdout test. Không trộn ba con số này vào nhau.
- **Kappa**: accuracy đã trừ đi phần đúng do may mắn theo phân phối lớp; trả lời "hơn đoán bừa bao nhiêu".
- **Recall từng lớp**: trong các dòng thật sự thuộc lớp đó, bao nhiêu phần trăm bị đoán đúng lớp đó (mẫu số là tổng dòng thật của lớp, không phải tổng data).
- **Precision từng lớp**: trong các dòng bị đoán là lớp đó, bao nhiêu phần trăm thật sự thuộc lớp đó.
- **Confusion matrix**: bảng đếm thật × đoán; tổng mỗi hàng phải bằng tổng dòng thật của lớp đó (đối soát mục 5).
- **Run-time**: đo bằng đồng hồ nano giây quanh đúng đoạn build / quanh đúng đoạn predict; CV đo cả 10 lần build cộng chấm điểm.

## 3. Bức tranh thực tế từ dữ liệu và kết quả

**3.1. Mô hình học thật, không phải đoán bừa.** 10-fold CV trên 8.000 dòng train cho accuracy **86,1125%** (6.889 đúng / 8.000), kappa **0,6986**; holdout 2.000 dòng cho **86,5%** (1.730/2.000), kappa **0,7063**. Mốc đoán bừa lớp đông trên cả hai population là 63,8%. Hơn baseline ~22 điểm phần trăm và kappa ~0,70 nghĩa là phần đúng vượt xa may mắn.

**3.2. Con số 97,625% trên training là ảo giác, không được báo cáo làm chất lượng mô hình.** Resubstitution đúng 7.810/8.000 = 97,625%, nhưng CV chỉ 86,1125% — lệch **11,51 điểm phần trăm**. Cây J48 mặc định mọc tới **367 lá / 733 nút** trên 8.000 dòng: nó nhớ cả nhiễu của train. Đây chính là bài học overfitting fen đã gặp ở Lab 5 (LibSVM 100% train vs 65% CV), nay lặp lại ở cây quyết định. Hướng sửa nằm ở Phase 3 (kiểm soát độ phức tạp cây hoặc thuật toán khác).

**3.3. Lớp thiểu số stable khó hơn lớp unstable.** Recall CV: stable **0,8025** (2.324/2.896) so với unstable **0,8944** (4.565/5.104). Nghĩa là chừng 19,75% lần mô phỏng stable bị đoán nhầm thành unstable, và 10,56% lần unstable bị đoán nhầm thành stable. Trong thế giới mô phỏng lưới điện, đoán "stable" khi thật sự "unstable" là chiều nhầm nguy hiểm hơn nếu đem ra đời thật — ghi nhận làm limitation và là câu hỏi đáng hỏi ở Phase 3 (có nên ưu tiên recall lớp unstable không, và đánh đổi gì). Chưa kết luận nhân quả vì sao stable khó hơn.

**3.4. Run-time nhẹ, đủ chỗ cho thực nghiệm Phase 3.** Build một cây trên 8.000 dòng: **313 ms**; 10-fold CV (10 lần build + chấm): **1.306 ms**; predict 2.000 dòng bằng model nạp từ binary: **7 ms**. Máy: Java 24.0.1, Windows, Weka 3.8.6. Nghĩa là so sánh vài thuật toán ở Phase 3 không bị nghẽn ở thời gian chạy.

**3.5. Giới hạn phải nhớ.** J48 để tham số mặc định (pruned, confidence 0,25, minNumObj 2) — chưa tinh chỉnh; CV một seed (1), holdout một phép chia (seed 42) — chưa phải khoảng tin cậy; data mô phỏng phân phối đều nên kết luận không tự chuyển sang lưới điện thật; chưa feature engineering (p1 dư thừa vẫn nằm trong feature); sequence mining còn là unknown chờ GV.

## 4. Hợp đồng công thức → thế số thật → đáp án → trạng thái nguồn

| Chỉ số | Công thức bằng lời | Thế số thật | Đáp án | Trạng thái nguồn |
|---|---|---|---|---|
| Accuracy 10-fold CV (train) | Dòng đoán đúng ÷ tổng dòng train, gộp 10 fold | 6.889 ÷ 8.000 | 86,1125% | Khớp: tổng đúng từ confusion matrix (2.324+4.565) và từ stdout |
| Accuracy holdout | Dòng đoán đúng ÷ tổng dòng test | 1.730 ÷ 2.000 | 86,5% | Khớp: đếm lại từ `holdout_predictions.csv` (1.730 dòng correct=1) |
| Mốc đoán bừa | Lớp đông nhất ÷ tổng dòng | train 5.104÷8.000; test 1.276÷2.000 | 63,8% cả hai | Suy ra từ đếm lớp, tính lại khớp |
| Kappa CV | Accuracy trừ phần đúng do may mắn theo phân phối lớp | Weka tính trên 8.000 dòng | 0,698605 | Fact từ Evaluation; diễn giải "hơn may mắn" là suy luận có nêu căn cứ |
| Recall stable (CV) | Dòng stable đoán đúng ÷ tổng dòng stable thật | 2.324 ÷ 2.896 | 0,802486 | Khớp hàng confusion matrix |
| Recall unstable (CV) | Dòng unstable đoán đúng ÷ tổng dòng unstable thật | 4.565 ÷ 5.104 | 0,894397 | Khớp hàng confusion matrix |
| Precision stable (CV) | Dòng stable đoán đúng ÷ tổng dòng bị đoán stable | 2.324 ÷ 2.863 | 0,811736 | Khớp cột confusion matrix |
| Precision unstable (CV) | Dòng unstable đoán đúng ÷ tổng dòng bị đoán unstable | 4.565 ÷ 5.137 | 0,888651 | Khớp cột confusion matrix |
| Accuracy training (resubstitution) | Dòng đoán đúng ÷ tổng dòng train, chấm lại trên chính train | 7.810 ÷ 8.000 | 97,625% | **Không dùng làm ước lượng chất lượng**; chỉ để đo khoảng cách overfitting |
| Run-time build / CV / predict | Đồng hồ nano giây quanh đoạn build / quanh 10 fold / quanh đoạn predict | 8.000 dòng / 10 fold / 2.000 dòng | 313 ms / 1.306 ms / 7 ms | Đo trên máy nêu ở 3.4; máy khác sẽ khác |

## 5. Đối soát mọi view — tổng phải bằng nhau

| View | Số dòng | stable | unstable |
|---|---:|---:|---:|
| Clean CSV (Phase 1) | 10.000 | 3.620 | 6.380 |
| Train ARFF (80%) | 8.000 | 2.896 | 5.104 |
| Test ARFF (20%) | 2.000 | 724 | 1.276 |
| Train + Test | 10.000 | 3.620 | 6.380 |
| Confusion matrix CV, tổng hàng | 8.000 | 2.896 | 5.104 |
| Confusion matrix holdout, tổng hàng | 2.000 | 724 | 1.276 |
| `holdout_predictions.csv` | 2.000 dòng, 1.730 correct | — | — |

Khớp tuyệt đối, lệch 0 dòng. Phép chia stratified giữ đúng tỷ lệ lớp ở cả hai phần (assert trong `split_train_test.py` chặn lệch trước khi ghi file).

## 6. Input · Logic · Output · Failure mode · Test

**Input.** `data/clean/grid_stability_train.arff` (8.000) và `grid_stability_test.arff` (2.000), sinh từ clean CSV bằng `code/split_train_test.py` (seed 42, frac 0,8, stratified theo `stabf`).

**Logic.** `code/java/DmClassifier.java`, ba mode: `train` (build J48 → serialize binary bằng `SerializationHelper.write` → in cây + resubstitution có gắn nhãn cảnh báo), `predict` (nạp model binary → chấm test → in summary/per-class/matrix + ghi csv dự đoán), `eval` (10-fold CV bằng `Evaluation.crossValidateModel`, seed cố định). Class index luôn là cột cuối (`stabf`). Tham số J48 để mặc định, ghi rõ trong report.

**Output.** `models/DECISIONTREE` (binary, 136.530 byte); `reports/phase2_runs/{train,predict,eval,eval_repeat}.json` + stdout/stderr logs; `holdout_predictions.csv`; `reports/split_stats.json`; report này.

**Failure mode đã chặn và đã test.**
- File không tồn tại → báo lỗi rõ, exit 2. **Đã test**: `--test data/clean/khong_ton_tai.arff` → exit 2, message đúng.
- Flag lạ → báo lỗi, exit 2. **Đã test**: `--sai-flag` → exit 2.
- Class numeric hoặc data rỗng → chặn trong `readLabeled` (guard có trong code; **chưa kích hoạt thử**, ghi trung thực).
- Test header không tương thích model → Weka ném lỗi, catch và exit 2 (chưa kích hoạt thử).
- Path tương đối từ folder khác → **đã test**: chạy `predict` từ `DM_Project_2026/` với `../DM_Project_Work/...` vẫn nạp model và chấm đúng.
- Path tuyệt đối → **đã test** ở mode `eval`.
- Model nạp lại từ binary → **đã test** qua mode `predict` (không train lại).
- Chạy lại cùng seed → **đã test**: `eval.json` và `eval_repeat.json` giống hệt accuracy + confusion matrix.
- Mất dòng / lệch lớp khi chia → assert chặn trước khi ghi; **đã test** qua đối soát mục 5.

**Chạy lại.** Từ `DM_Project_Work` (classpath trỏ tới `weka.jar` + `lib/*` của folder môn):
```
javac -encoding UTF-8 -cp "<mon>/weka.jar;<mon>/lib/*" -d code/classes code/java/DmClassifier.java
java -cp "code/classes;<mon>/weka.jar;<mon>/lib/*" DmClassifier train --train data/clean/grid_stability_train.arff --model models/DECISIONTREE
java -cp "code/classes;<mon>/weka.jar;<mon>/lib/*" DmClassifier eval --train data/clean/grid_stability_train.arff --folds 10 --seed 1
java -cp "code/classes;<mon>/weka.jar;<mon>/lib/*" DmClassifier predict --model models/DECISIONTREE --test data/clean/grid_stability_test.arff --pred-out preds.csv
```
(`<mon>` = `D:/Duy AI OS/02_HCMIU - Workspace/01_courses/08_Data_Mining`; thay bằng path tương đối cũng chạy.)

## 7. Việc tiếp theo (Phase 3) và câu hỏi checkpoint cho Duy

Hướng Phase 3 sẽ chọn dựa trên evidence ở đây, so sánh cùng protocol CV (10 fold, seed 1, cùng train ARFF): (a) kiểm soát độ phức tạp cây (tăng minNumObj / giảm confidence) để thu hẹp khoảng cách overfitting 11,51 điểm; (b) thuật toán thứ hai (RandomForest / SMO / IBk); (c) feature engineering (bỏ p1 dư thừa, thử tỷ số tau/g). Nếu GV xác nhận sequence mining bắt buộc thì mở nhánh riêng và xét lại dataset.

Checkpoint Phase 2 — Duy trả lời bằng lời mình trước khi sang Phase 3:
1. Vì sao không được báo cáo 97,625% làm chất lượng mô hình? Con số nào mới là ước lượng trung thực, và vì sao nó trung thực hơn?
2. Kappa 0,70 nói thêm điều gì mà accuracy 86% không nói? (Gợi ý hướng: so với mốc đoán bừa 63,8%.)
3. Recall lớp stable 0,80 nghĩa là gì ngoài đời trong thế giới mô phỏng lưới điện? Trước khi khen mô hình tốt, fen muốn kiểm thêm gì? (Gợi ý hướng: chiều nhầm nào nguy hiểm hơn, và đánh đổi precision/recall.)

Trả lời được ba câu này nghĩa là checkpoint Phase 2 đạt; chưa chắc chỗ nào thì hỏi tui trước khi đi tiếp.