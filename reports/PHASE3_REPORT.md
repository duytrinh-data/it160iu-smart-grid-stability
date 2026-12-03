# REPORT PHASE 3 — Thuật toán thứ hai / hướng cải tiến (Step 3, 20 điểm)

> Project cuối kỳ IT160IU Data Mining, Fall 2026 · Ngày thực hiện: 13/11/2026
> **Phân công:** AI làm tech/code; Duy verify đầu ra. **Trạng thái:** `Draft` — chờ Duy verify; reviewer cổng lớn là GV thực hành.
> **Protocol cố định cho mọi run:** 10-fold CV, seed 1, trên train ARFF 8.000 dòng của từng biến thể feature. Rule chọn model đăng ký TRƯỚC khi xem kết quả: accuracy CV cao nhất → hòa thì kappa cao hơn → hòa thì cvMs thấp hơn → hòa thì ít feature hơn rồi classifier đơn giản hơn.
> Mọi con số truy được về `reports/phase3_runs/*.json` và `matrix.json`.

---

## 1. Câu hỏi thực tế cần trả lời

Step 3 của đề hỏi: cài thêm một thuật toán khác hoặc một giải pháp cải tiến kết quả Step 2. Report này trả lời: hướng cải tiến nào thật sự giúp (kiểm soát độ phức tạp cây, thuật toán khác, hay bỏ feature dư/nhiễu), giúp bao nhiêu, và chọn mô hình cuối bằng căn cứ nào chứ không bằng cảm giác.

## 2. Ma trận so sánh (5 classifier × 3 biến thể feature, cùng protocol)

| Biến thể feature | Classifier | Accuracy CV | Kappa | Recall stable | Recall unstable | CV ms |
|---|---|---:|---:|---:|---:|---:|
| full (12) | J48 mặc định (baseline Phase 2) | 86,1125 | 0,6986 | 0,8025 | 0,8944 | 1.292 |
| full (12) | J48 -M 10 | 86,1875 | 0,7008 | 0,8080 | 0,8924 | 1.162 |
| full (12) | RandomForest | 91,5125 | 0,8141 | 0,8557 | 0,9489 | 15.942 |
| full (12) | SMO (kernel tuyến tính) | 81,3000 | 0,5871 | 0,6968 | 0,8789 | 13.106 |
| full (12) | IBk -K 5 | 84,3875 | 0,6479 | 0,6920 | 0,9301 | 3.230 |
| no_p1 (11) | J48 mặc định | 86,4000 | 0,7050 | 0,8080 | 0,8958 | 1.235 |
| no_p1 (11) | J48 -M 10 | 86,1875 | 0,7007 | 0,8070 | 0,8930 | 1.102 |
| no_p1 (11) | RandomForest | 91,6375 | 0,8171 | 0,8615 | 0,9475 | 15.749 |
| no_p1 (11) | SMO | 81,2875 | 0,5869 | 0,6968 | 0,8787 | 11.286 |
| no_p1 (11) | IBk -K 5 | 84,9875 | 0,6623 | 0,7055 | 0,9318 | 2.958 |
| no_p (8) | J48 mặc định | 87,0250 | 0,7185 | 0,8160 | 0,9011 | 1.034 |
| no_p (8) | J48 -M 10 | 86,2625 | 0,7023 | 0,8080 | 0,8936 | 936 |
| **no_p (8)** | **RandomForest (CHỌN)** | **92,1375** | **0,8282** | **0,8695** | **0,9508** | 14.666 |
| no_p (8) | SMO | 81,2625 | 0,5865 | 0,6975 | 0,8779 | 6.746 |
| no_p (8) | IBk -K 5 | 89,2250 | 0,7612 | 0,7973 | 0,9461 | 2.532 |

## 3. Bức tranh thực tế — hướng nào giúp và vì sao (ở mức evidence, chưa kết luận nhân quả)

**3.1. Bỏ cả nhóm p giúp mọi classifier; bỏ riêng p1 chỉ giúp nhẹ.** J48: 86,11 → 86,40 (bỏ p1) → 87,03 (bỏ nhóm p). RandomForest: 91,51 → 91,64 → 92,14. IBk nhảy mạnh nhất: 84,39 → 84,99 → 89,23 (+4,84 điểm khi bỏ nhóm p). Diễn giải ở mức hypothesis: nhóm p mang ít tín hiệu biên với nhãn (report Phase 1: tương quan điểm-nhi quanh 0), nên với IBk nó pha loãng khoảng cách giữa các điểm gần nhau; với cây nó thêm nhánh nhiễu. Phần dư thừa tuyến tính của p1 (tổng p1..p4 = 0) không phải vấn đề chính — bỏ riêng p1 chỉ nhích nhẹ — vấn đề chính là mức liên quan tới nhãn.

**3.2. RandomForest thắng cây đơn ở mọi biến thể.** Chênh +5,4 đến +5,1 điểm accuracy so với J48 cùng biến thể. Diễn giải hypothesis: bagging nhiều cây giảm phương sai của một cây mọc sâu (367 lá ở Phase 2). Đổi lại run-time CV gấp ~11–14 lần J48 (14,7s so 1,0s) — vẫn chấp nhận được cho project này.

**3.3. Kiểm soát độ phức tạp cây (-M 10) gần như không giúp.** J48 full 86,11 → 86,19; no_p 87,03 → 86,26 (còn giảm). Nghĩa là đòn bẩy thật ở case này là feature relevance, không phải độ mạnh pruning. Ghi nhận để không lặp lại hướng sai ở Phase 4.

**3.4. SMO kernel tuyến tính tệ nhất (~81,3).** Diễn giải hypothesis: biên phân lớp không tuyến tính trong không gian feature hiện tại; kernel tuyến tính không bắt được. Chưa thử RBF/chuẩn hóa trong ma trận này — ghi là hướng chưa kiểm, không kết luận SMO nói chung tệ.

**3.5. Khoảng cách overfitting thu hẹp nhưng không mất.** Resubstitution: J48 full 97,625 (gap CV 11,51 điểm); J48 no_p 96,9625 (gap 9,94); RandomForest no_p 100,0 (gap 7,86). RF nhớ trọn train là chuyện thường của bagged trees; chất lượng thật vẫn phải đọc ở CV/holdout, không đọc ở resubstitution.

## 4. Model chọn và xác nhận holdout (chỉ dùng MỘT lần, không dùng để chọn)

Chọn theo rule đã đăng ký: **RandomForest, biến thể no_p (8 feature: tau1–4, g1–4)**.
- CV: 92,1375% = 7.371/8.000; kappa 0,8282.
- Holdout 2.000 dòng (model train lại trên train no_p, nạp từ binary `models/RANDOMFOREST`): **92,75% = 1.855/2.000**, kappa 0,8420; recall stable 0,8840, unstable 0,9522.
- So baseline Phase 2 (J48 full): CV 86,1125 → 92,1375 (+6,025 điểm); holdout 86,5 → 92,75 (+6,25 điểm).
- Cây cải tiến trung gian J48 no_p: CV 87,025 (6.962/8.000), holdout 86,9 (1.738/2.000) — giữ làm mốc so sánh "cải tiến bằng feature alone".

## 5. Hợp đồng công thức → thế số → đáp án → trạng thái nguồn (model chọn)

| Chỉ số | Công thức bằng lời | Thế số thật | Đáp án | Trạng thái |
|---|---|---|---|---|
| Accuracy CV | Đúng ÷ tổng train, gộp 10 fold | 7.371 ÷ 8.000 | 92,1375% | Khớp tổng chéo matrix (2.518+4.853) |
| Accuracy holdout | Đúng ÷ tổng test | 1.855 ÷ 2.000 | 92,75% | Khớp đếm lại csv dự đoán (1.855 correct) |
| Recall stable CV | Stable đoán đúng ÷ stable thật | 2.518 ÷ 2.896 | 0,869475 | Khớp hàng matrix |
| Recall unstable CV | Unstable đoán đúng ÷ unstable thật | 4.853 ÷ 5.104 | 0,950823 | Khớp hàng matrix |
| Precision stable CV | Stable đoán đúng ÷ bị đoán stable | 2.518 ÷ 2.769 | 0,909354 | Khớp cột matrix |
| Precision unstable CV | Unstable đoán đúng ÷ bị đoán unstable | 4.853 ÷ 5.231 | 0,927738 | Khớp cột matrix |
| Kappa CV / holdout | Accuracy trừ phần đúng do may mắn | Weka Evaluation | 0,828154 / 0,842000 | Fact từ Evaluation |
| Run-time | Đồng hồ quanh build / CV / predict | 8.000 / 10 fold / 2.000 dòng | build 1.742 ms; CV 14.666 ms; predict 69 ms | Máy Java 24 / Weka 3.8.6 |

## 6. Đối soát mọi view

Mọi biến thể feature cùng số dòng và đếm lớp: train 8.000 (2.896/5.104), test 2.000 (724/1.276) — assert trong `make_feature_variants.py`. Matrix CV model chọn: hàng [2.518+378=2.896], [251+4.853=5.104]. Matrix holdout: [640+84=724], [61+1.215=1.276]. Csv dự đoán holdout: 2.000 dòng, 1.855 correct, khớp accuracy. Lệch 0 dòng ở mọi view.

## 7. Failure mode · Test · Giới hạn

- Runner dừng ngay (exit 1) nếu bất kỳ run nào lỗi; cả 15 run thoát sạch. Chọn model tất định theo rule đăng ký, không chọn tay.
- Cùng seed chạy lại ra cùng kết quả (đã kiểm ở Phase 2 với eval; protocol giữ nguyên).
- Guard file thiếu / class numeric / header lệch giữ nguyên từ Phase 2.
- Giới hạn: CV một seed; RF để mặc định (100 cây, bagging); SMO chỉ thử kernel tuyến tính; chưa hiệu chỉnh xác suất; data mô phỏng; sequence mining vẫn unknown chờ GV; holdout chỉ xác nhận cuối, không tham gia chọn.

## 8. Câu hỏi checkpoint cho Duy

1. Vì sao bỏ nhóm p giúp IBk nhiều nhất (+4,84 điểm) trong khi giúp J48 ít hơn? (Gợi ý hướng: khoảng cách bị pha loãng bởi chiều nhiễu.)
2. RandomForest đúng 100% trên train có nghĩa mô hình hoàn hảo không? Vì sao chất lượng thật vẫn phải đọc ở CV/holdout?
3. Vì sao chọn model bằng CV chứ không bằng holdout? Nếu chọn bằng holdout thì rủi ro gì? (Gợi ý hướng: holdout thành một phần của quá trình chọn, mất vai trò xác nhận độc lập.)

Trả lời được ba câu này nghĩa là checkpoint Phase 3 đạt. Phase 4 sẽ dùng model chọn + baseline để đánh giá cuối, viết report tổng hợp và đóng gói nộp.