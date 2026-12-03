# REPORT PHASE 1 — Tiền xử lý + phân tích dữ liệu (Step 1, 20 điểm)

> Project cuối kỳ IT160IU Data Mining, Fall 2026 · Ngày thực hiện: 13/11/2026
> Người thực thi: AI theo ủy quyền của Duy (Duy giữ vai trò hiểu lại + kiểm chứng + tự chạy lại được).
> **Trạng thái packet:** `Draft` — chờ Duy review và giải thích lại checkpoint Phase 1; reviewer cổng lớn của môn là GV thực hành. Chưa phải conclusion chính thức; không tự đánh dấu Approved.
> **Kỷ luật áp dụng:** chuẩn hợp đồng công thức × thế số × đáp án + đối soát mọi view của `01_Meta Agentic BA` (xem mục 7). Chỉ method được chuyển sang; fact và rule riêng của Joycat không mang sang case DM này.
> **Giả định mở:** dataset đang dùng là UCI Electrical Grid Stability Simulated Data theo gợi ý trong plan, **chưa phải chốt chính thức của nhóm**. Nếu nhóm chọn nguồn khác, khung pipeline giữ lại được nhưng các quyết định clean và toàn bộ số dưới đây phải làm lại trên nguồn mới.
> Nguồn data: https://archive.ics.uci.edu/dataset/471/electrical+grid+stability+simulated+data · file `Data_for_UCI_named.csv` · sha256 `7afc3154fed9cd65…a84a83` (đủ trong `reports/eda_stats.json`).
> Mọi con số trong report này truy được về `reports/eda_stats.json` do `code/phase1_preprocess.py` sinh ra, không phải số nhớ hay số ước lượng.

---

## 1. Câu hỏi thực tế cần trả lời

Step 1 của đề hỏi hai việc: biến dữ liệu thô thành dữ liệu sạch dùng được cho học máy (15 điểm), và phân tích dữ liệu để hiểu nó trước khi chọn mô hình (5 điểm). Report này trả lời bốn câu cụ thể:

1. Data có lỗi gì phải sửa không (thiếu, trùng, sai định dạng, giá trị bất thường)?
2. Cột nào là nhãn cần dự đoán, cột nào là đầu vào, cột nào bắt buộc phải bỏ?
3. Data kể gì về bài toán: nhãn có cân bằng không, cột nào mang tín hiệu, có ràng buộc vật lý nào giữa các cột?
4. Giới hạn nào phải nhớ để không kết luận quá đà ở Step 4?

Bối cảnh đời thực của bộ data: mỗi dòng là một lần mô phỏng lưới điện 4 nút (1 nút phát, 3 nút tiêu thụ). `tau1..tau4` là thời gian phản ứng của mỗi nút, `p1..p4` là công suất (p1 phát, p2..p4 tiêu thụ), `g1..g4` là hệ số giảm chấn của mỗi nút. Nhãn `stabf` cho biết lần mô phỏng đó lưới **stable** (ổn định) hay **unstable** (mất ổn định). Bài toán của nhóm: nhìn 12 con số vận hành, đoán lưới có mất ổn định không.

## 2. Các chỉ số đã nhìn và cột dữ liệu dùng để tính

Mỗi chỉ số dưới đây nói trước nó đếm hành động gì, rồi mới gọi tên thuật ngữ.

- **Đếm ô trống mỗi cột** (missing values): lấy từng cột trong 14 cột, đếm số dòng không có giá trị. Kết quả: 0 ở mọi cột, trên 10.000 dòng.
- **Đếm dòng giống hệt nhau** (duplicate rows): so sánh toàn bộ 14 cột giữa các dòng. Kết quả: 0.
- **Đếm dòng theo nhãn** (class balance): nhóm các dòng theo `stabf` rồi đếm. Kết quả: unstable 6.380 dòng, stable 3.620 dòng. Suy ra **mốc đoán bừa**: một mô hình không học gì, cứ đoán hết là unstable, sẽ đúng 6.380/10.000 = **63,8%** (majority-class baseline).
- **Đối chiếu cột số `stab` với nhãn** (leakage check): lập bảng chéo giữa điều kiện "stab > 0" và `stabf`. Kết quả: stab > 0 đúng bằng toàn bộ 6.380 dòng unstable, stab ≤ 0 đúng bằng toàn bộ 3.620 dòng stable, không lệch dòng nào. Nghĩa là `stabf` chính là dấu của `stab` — cột `stab` chứa sẵn đáp án.
- **Cộng công suất từng dòng** (power balance): lấy `p1 + p2 + p3 + p4` cho mỗi dòng, rồi lấy giá trị tuyệt đối lớn nhất trong 10.000 dòng. Kết quả: 5,77×10⁻¹⁵, tức bằng 0 ở sai số dấu phẩy động của máy tính. Đây là ràng buộc vật lý: công suất phát bằng tổng công suất tiêu thụ.
- **Tương quan mỗi cột với nhãn** (point-biserial correlation): mã hóa nhãn thành số (unstable = 1, stable = 0) rồi tính tương quan Pearson với từng cột đầu vào. Kết quả xếp hạng: tau2 0,246 · tau4 0,239 · tau3 0,238 · tau1 0,235 · g3 0,232 · g2 0,217 · g4 0,205 · g1 0,198 · p1 0,010 · p2 0,006 · p3 −0,001 · p4 −0,023.
- **Đếm giá trị ngoài khoảng IQR** (outlier scan): với mỗi cột, đếm dòng nằm ngoài [Q1 − 1,5×IQR, Q3 + 1,5×IQR]. Kết quả: chỉ `p1` có 1 dòng, 11 cột còn lại 0.
- **Trung bình theo lớp của 4 cột tín hiệu mạnh nhất**: nhóm theo `stabf` rồi lấy trung bình `tau1..tau4`. Kết quả: lớp stable trung bình tau khoảng 4,35–4,39; lớp unstable khoảng 5,74–5,76 — lệch nhau chừng 1,4 đơn vị trên thang 0,5–10.

## 3. Bức tranh thực tế từ dữ liệu

**3.1. Data sạch sẵn một cách bất thường, nên phần "cleaning" là quyết định có lý do chứ không phải sửa lỗi.** Không missing, không trùng, không cột hằng số. Các cột đầu vào phân phối đều theo thiết kế mô phỏng: `tau1..tau4` trải đều 0,5–10 (trung bình 5,25), `p2..p4` trải đều −2 đến −0,5 (trung bình −1,25), `g1..g4` trải đều 0,05–1 (trung bình 0,525). Không có lỗi đo đạc đời thực để vá. Vì vậy giá trị của Step 1 nằm ở chỗ phát hiện hai cái bẫy dưới đây và ở phần phân tích, không nằm ở số dòng bị xóa.

**3.2. Nhãn lệch 1,76 : 1, nên accuracy một mình sẽ đánh lừa.** Đoán bừa lớp đông đã được 63,8%. Một mô hình đạt 64–65% ở Step 4 chưa chắc học được gì hữu ích. Bắt buộc nhìn thêm precision/recall từng lớp, kappa và ROC area; đây là ghi chú để thẳng vào phần đánh giá của report cuối.

**3.3. Cột `stab` là đáp án lộ sẵn, bắt buộc bỏ.** Bằng chứng là bảng chéo ở mục 2: dấu của `stab` trùng khớp `stabf` 100%. Giữ `stab` làm đầu vào thì mô hình chỉ việc đọc đáp án, điểm cao giả tạo và ra đời thực thì vô dụng. Đây là quyết định clean quan trọng nhất của Phase 1.

**3.4. Cột `p1` dư thừa tuyến tính chính xác, nhưng không phải leakage.** Vì `p1 + p2 + p3 + p4 = 0` nên biết p2, p3, p4 là suy ra p1, không mất thông tin gì khi bỏ p1. Tương quan từng cặp p1 với p2/p3/p4 chỉ khoảng −0,57 đến −0,58, nên nhìn bảng tương quan cặp sẽ KHÔNG thấy ràng buộc này — phải cộng cả bốn cột mới thấy. Quyết định: vẫn giữ p1 trong bộ clean (cây quyết định và model phi tuyến không hại gì), nhưng ghi cảnh báo rằng model tuyến tính và NaiveBayes sẽ gặp đa cộng tuyến hoàn hảo nếu dùng cả bốn cột p; khi đó bỏ p1 là hợp lý. Đây là finding đáng đưa vào report cuối vì nó cho thấy nhóm hiểu cấu trúc vật lý của data.

**3.5. Tín hiệu nằm ở nhóm tau và nhóm g, nhóm p gần như không có tương quan biên với nhãn.** Bốn cột tau dẫn đầu (0,235–0,246), bốn cột g theo sau (0,198–0,232); bốn cột p quanh 0. Nhưng tương quan biên bằng 0 không có nghĩa là vô dụng: nó chỉ nói quan hệ tuyến tính từng cột với nhãn yếu, còn tương tác giữa các cột (ví dụ tổ hợp công suất) thì tương quan biên không bắt được — cây quyết định vẫn có thể khai thác. Vì vậy không vội bỏ nhóm p ở Phase 1; để Step 3 thử nghiệm feature selection trả lời bằng số.

**3.6. Một outlier ở p1 được giữ lại có chủ đích.** Khoảng IQR gắn cờ 1 dòng ở p1. Đó là điểm vận hành hợp lệ trong không gian mô phỏng (p1 là tổng của ba cột đều, nên đuôi phân phối của nó hẹp hơn và dễ bị IQR gắn cờ), không phải lỗi ghi chép. Xóa nó sẽ thu hẹp miền vận hành mà mô hình phải phủ. Quyết định: giữ nguyên 10.000 dòng.

**3.7. Giới hạn phải nhớ.** Data là mô phỏng, không phải đo đạc lưới điện thật; đầu vào phân phối đều nên không có đuôi dày hay nhiễu đo đời thực. Mọi kết luận về "lưới điện ổn định" chỉ đúng trong thế giới mô phỏng này. Ngoài ra bộ data không có chiều thời gian giữa các dòng, nên nếu GV xác nhận sequence mining là bắt buộc thì nguồn này không phù hợp và nhóm phải xét lại dataset (đã ghi trong plan và trang brief).

## 4. Bảng quyết định clean

| Quyết định | Lý do | Bằng chứng |
|---|---|---|
| Bỏ cột `stab` | Leakage: dấu của stab chính là nhãn stabf | Bảng chéo lệch 0 dòng (mục 2, 3.3) |
| Giữ nguyên 10.000 dòng | 0 missing, 0 trùng; outlier là điểm vận hành hợp lệ | Đếm missing/dup/IQR (mục 2, 3.6) |
| Giữ đủ 12 cột đầu vào, kể cả p1 | p1 dư thừa nhưng không lộ đáp án; giữ cho model phi tuyến, cảnh báo cho model tuyến tính | Ràng buộc tổng công suất = 0 (mục 3.4) |
| Nhãn giữ dạng nominal {stable, unstable} trong ARFF | Weka xử lý nominal trực tiếp, không cần encode số | Header ARFF mục 5 |
| Không chuẩn hóa ở Phase 1 | Cây không cần; nếu Step 2 dùng SMO/NB thì chuẩn hóa phải fit riêng trong từng fold train của CV, chuẩn hóa sẵn trên toàn bộ data sẽ leak thống kê test vào train | Ghi chú failure mode mục 5 |

## 5. Input · Logic · Output · Failure mode · Test

**Input.** `data/raw/Data_for_UCI_named.csv`, 10.000 dòng × 14 cột, sha256 ghi trong `eda_stats.json`.

**Logic.** `code/phase1_preprocess.py` chạy đúng một chuỗi: kiểm tra schema khớp 14 cột kỳ vọng → tính toàn bộ chỉ số EDA → clean (bỏ stab, giữ 12 feature + nhãn) → assert không còn missing/trùng/nhãn lạ → xuất CSV sạch và ARFF → vẽ 3 hình → ghi `eda_stats.json`. Không có bước ngẫu nhiên, không sampling, không điền giá trị thiếu tự động.

**Output.**
- `data/clean/grid_stability_clean.csv` — 10.000 × 13, sha256 `a6f5797e261bc5ab…f8da83c`.
- `data/clean/grid_stability_clean.arff` — 12 attribute numeric + `stabf {stable,unstable}` ở cuối (Weka mặc định cột cuối là class), sha256 `162bad1f9da71302…af089c2`.
- `reports/eda_stats.json` — mọi con số của report này.
- `reports/figs/class_balance.png`, `distributions_by_class.png`, `correlation_heatmap.png`.

**Failure mode đã chặn trong code.** Schema lệch cột kỳ vọng → dừng ngay, không chạy tiếp. Còn missing hoặc trùng hoặc nhãn lạ sau clean → dừng, không tự điền hay tự xóa im lặng. ARFF sai định dạng → Weka từ chối đọc (đã test, xem dưới). Số bị làm tròn mất chữ số → không, vì ghi bằng định dạng 10 chữ số có nghĩa. Chạy từ folder khác → không vỡ, vì mọi đường dẫn nhận qua tham số `--raw` và `--out`.

**Test đã chạy thật.**
1. Pipeline chạy với path tương đối (`--raw data/raw/... --out .`) và path tuyệt đối đều ra 10.000 dòng clean.
2. Chạy hai lần liên tiếp, sha256 của CSV và ARFF không đổi → pipeline idempotent, chạy lại không ra kết quả khác.
3. Weka 3.8.6 đọc ARFF thành công: `java -cp "weka.jar;lib/*" weka.filters.unsupervised.attribute.Remove -R 1 -i grid_stability_clean.arff -o ...` chạy thoát, chứng minh file đúng định dạng Weka (classpath phải kèm `lib/*` vì weka.jar thiếu bounce.jar; mấy WARNING ARPACK native là vô hại, Weka fallback Java thuần).
4. Assert tập nhãn đúng {stable, unstable}; đối chiếu class counts giữa raw và clean khớp 6.380/3.620.
5. Đối chiếu chéo ràng buộc vật lý và leakage bằng hai phép tính độc lập trong mục 2.

**Chạy lại.** Từ thư mục `DM_Project_Work`:
`python code/phase1_preprocess.py --raw data/raw/Data_for_UCI_named.csv --out .`
hoặc từ bất kỳ đâu với path tuyệt đối cho cả `--raw` và `--out`.

## 6. Bản đồ file và việc tiếp theo

```
DM_Project_Work/
├── data/raw/Data_for_UCI_named.csv + grid.zip   (data gốc, không sửa)
├── data/clean/grid_stability_clean.csv|.arff    (data sạch cho Step 2 trở đi)
├── code/phase1_preprocess.py                    (pipeline tái chạy được)
└── reports/PHASE1_REPORT.md + eda_stats.json + figs/ (3 hình)
```

Việc tiếp theo (Phase 2): chọn thuật toán classification thứ nhất dựa trên finding ở đây — nhãn lệch, tín hiệu tập trung ở tau/g, p dư thừa. Gợi ý mở đầu bằng J48 làm baseline rồi so sánh ở Step 3; quyết định cuối thuộc Duy sau khi giải thích lại được Phase 1. Folder nộp chính thức (`memberIDs_Names/`) sẽ dựng ở Phase 0/4 theo đề, hiện chưa dựng để tránh lẫn với thư mục làm việc.

## 7. Phụ lục — khóa biến, hợp đồng công thức và đối soát mọi view

> Áp dụng đúng kỷ luật Duy dùng ở Joycat: khóa danh mục biến trước khi phân tích; mỗi chỉ số đem dùng phải có công thức bằng lời, thế số thật và đáp án đã kiểm; tổng phải khớp qua mọi view; chỗ nào lệch hoặc không có trong data thì ghi thẳng trạng thái, không nói gộp "khớp 100%". Biến đã khóa không tự đổi khi chưa hỏi Duy.

### 7.1. Danh mục biến đã khóa (CAT × NUM)

Grain: **một dòng = một lần mô phỏng lưới điện 4 nút** (1 phát, 3 tiêu thụ).

| Biến | Loại | Cột thật | Giá trị thực tế trong data | Trạng thái |
|---|---|---|---|---|
| tau1..tau4 | NUM | `tau1`,`tau2`,`tau3`,`tau4` | trải đều 0,5–10, trung bình 5,25 | Giữ làm feature |
| p1 | NUM | `p1` | 1,5826–5,8644, trung bình 3,75 | Giữ, kèm cảnh báo: bị xác định bởi p2..p4 (tổng bốn cột = 0) |
| p2..p4 | NUM | `p2`,`p3`,`p4` | trải đều −2 đến −0,5, trung bình −1,25 | Giữ làm feature |
| g1..g4 | NUM | `g1`,`g2`,`g3`,`g4` | trải đều 0,05–1, trung bình 0,525 | Giữ làm feature |
| stabf | CAT | `stabf` | {stable, unstable} = 3.620 / 6.380 dòng | Nhãn mục tiêu (target label) |
| stab | NUM | `stab` | −0,0808 đến 0,1094 | **Bỏ**: leakage, dấu của stab chính là stabf |

### 7.2. Hợp đồng công thức → thế số thật → đáp án → trạng thái nguồn

| Chỉ số | Công thức bằng lời | Thế số thật | Đáp án | Trạng thái nguồn |
|---|---|---|---|---|
| Đếm dòng theo nhãn | Nhóm các dòng theo `stabf` rồi đếm | unstable 6.380; stable 3.620 | 6.380 + 3.620 = 10.000 | Khớp tuyệt đối qua 3 view (mục 7.3) |
| Mốc đoán bừa (majority baseline) | Lấy lớp đông nhất chia tổng số dòng | 6.380 ÷ 10.000 | 0,638 | Suy ra từ dòng trên, tính lại khớp |
| Kiểm leakage | Đếm dòng lệch giữa điều kiện "stab > 0" và nhãn `stabf` | 0 dòng lệch chiều này + 0 dòng lệch chiều kia | 0 | Khớp tuyệt đối; là căn cứ bỏ cột stab |
| Ràng buộc cân bằng công suất | Lấy trị tuyệt đối lớn nhất của `p1+p2+p3+p4` trên từng dòng | 5,773159728050814×10⁻¹⁵ | ≈ 0 | Khớp ở sai số dấu phẩy động của máy, không phải lệch thật; ghi thẳng con số |
| Tương quan điểm-nhi của tau2 | Tương quan Pearson giữa `tau2` và nhãn nhị phân (unstable=1, stable=0) trên 10.000 cặp | tính từ CSV gốc | 0,2463 | Fact mô tả; "tau2 mang tín hiệu" là hypothesis chờ Step 3 kiểm, không phải nhân quả |
| Outlier IQR của p1 | Đếm dòng ngoài khoảng [Q1 − 1,5×IQR, Q3 + 1,5×IQR] của `p1` | Q1/Q3 tính từ CSV gốc | 1 dòng | Giữ có lý do: điểm vận hành hợp lệ của mô phỏng, không phải lỗi ghi chép |
| Trung bình tau2 theo lớp | Lấy trung bình `tau2` riêng từng lớp nhãn | stable 4,353362; unstable 5,758752 | lệch ≈ 1,405 | Fact mô tả, chưa giải thích nguyên nhân |

### 7.3. Đối soát mọi view — tổng phải bằng nhau

| View | Số dòng | stable | unstable |
|---|---:|---:|---:|
| CSV gốc (`Data_for_UCI_named.csv`) | 10.000 | 3.620 | 6.380 |
| CSV sạch (`grid_stability_clean.csv`) | 10.000 | 3.620 | 6.380 |
| ARFF nạp lại (`grid_stability_clean.arff`, đếm sau `@data`) | 10.000 | 3.620 | 6.380 |

Khớp tuyệt đối, lệch 0 dòng. Từ Step 4 trở đi bổ sung các view: từng fold của 10-fold CV và confusion matrix gộp — tổng dòng các fold phải bằng 10.000, tổng từng lớp phải khớp bảng này. View nào lệch thì dừng tìm nguyên nhân trước khi kết luận, không vẽ tiếp.

### 7.4. Quy tắc tổng hợp cho Step 4 (chống cộng và trung bình máy móc)

- Metric theo fold (accuracy, precision, recall) tổng hợp bằng cách gộp confusion matrix rồi tính, hoặc trung bình có trọng số theo số dòng từng fold; không trung bình cộng đơn giản các rate khi mẫu lệch nhau.
- Metric từng lớp tính từ confusion matrix gộp, không lấy trung bình các rate theo fold.
- Run-time báo cáo trung bình kèm max theo fold và ghi cấu hình máy chạy.
- Tương quan (Pearson / Spearman / point-biserial) chỉ là association. Đầu vào ở đây phân phối đều theo thiết kế mô phỏng nên Pearson dùng được cho mô tả; nếu Step 3 dùng tương quan để chọn feature thì kiểm chéo thêm Spearman.
- Giữ nguyên tắc "không cộng đại lượng không cộng được" của Joycat (bài học Reach): metric dạng đếm duy nhất nếu xuất hiện ở Step 3/4 phải khóa điều kiện hiển thị, không cộng ngang qua fold hay qua lớp.

## 8. Câu hỏi tình huống để Duy chắc bài (học ngược)

1. Nếu cô hỏi "vì sao bỏ cột stab mà không bỏ p1, dù cả hai đều là cột 'dư'?", fen trả lời thế nào? (Gợi ý hướng: stab lộ đáp án nên giữ là gian lận; p1 dư thông tin nhưng không lộ đáp án, bỏ hay giữ là đánh đổi theo loại mô hình.)
2. Nếu Step 4 ra accuracy 64%, fen kết luận gì trước khi ăn mừng? (Gợi ý hướng: so với mốc đoán bừa 63,8% và nhìn per-class recall của lớp stable.)
3. Vì sao không chuẩn hóa dữ liệu ngay ở Phase 1 cho tiện? (Gợi ý hướng: cây không cần; và chuẩn hóa phải fit trong từng fold train, không fit trên cả bộ data.)

Trả lời được ba câu này bằng lời của mình nghĩa là checkpoint Phase 1 đạt; chưa chắc chỗ nào thì hỏi tui hoặc hỏi nhóm trước khi sang Phase 2.