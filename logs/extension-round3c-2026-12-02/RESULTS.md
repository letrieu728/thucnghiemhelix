# HELIX mở rộng — Vòng FIX (round-3c): Kết quả

Ngày chạy: 02/12/2026 (UTC 12:51–20:30). Kế hoạch đăng ký trước: `ADDENDUM.md` (viết trước mọi lượt chạy GPU của vòng này). Mọi con số dưới đây tính lại độc lập từ output thô (`verify_scoring_r3c.py`: 740 ô, 0 sai lệch; `analyze_round3c.py` → `summary.json`, `charts_data/*.csv`).

## 1. Thu trace vòng 3 (chỉ 20 bài train lcb × opencode + hermes-agent, 200 ô)

| Nguồn trace | opencode PASS+dùng tool | hermes-agent PASS+dùng tool |
|---|---|---|
| xfer @ temp 0.0 (giai đoạn 3a) | 5/20 | 11/20 |
| xfer @ temp 0.7 mẫu 1 (3b-s1) | 3/20 | 8/20 |
| xfer @ temp 0.7 mẫu 2 (3b-s2) | 8/20 | 9/20 |
| clean @ temp 0.7 mẫu 1 (3c-s1) | 1/20 | 3/20 |
| clean @ temp 0.7 mẫu 2 (3c-s2) | 0/20 | 2/20 |
| **Tổng ứng viên SFT** | **17** | **33** |

- Sau khử trùng lặp (trong vòng 3 và so với `data-xfer` của round-3b): **50 SFT MỚI** (0 bản trùng bị loại — cả 50 trace PASS+dùng tool đều khác nhau về nội dung), **25 cặp DPO mới** (cùng bài: chosen = PASS có dùng tool, rejected = FAIL không dùng tool).
- 1 trace bị loại khỏi DPO vì không kiểm chứng được qua shim (dùng tool `echo` của hermes-agent mà shim sản xuất không nhận diện; ghi trong `data-xfer-new3/manifest_new3.json`, mục `unverifiable_excluded`).
- **Cổng (gate) ĐẠT:** 50 SFT mới ≥ 10 yêu cầu; lũy kế SFT đa-harness = 13 (round-3b) + 50 = **63** (mốc ≥ 23). → Được phép train.

## 2. Huấn luyện `helix-lora-xfer2` (1 lần duy nhất)

- Công thức y hệt clean/xfer (Unsloth QLoRA r=16, alpha=32, seed 42, 3 epoch, tuần tự hóa Hermes `<tool_call>`). Dữ liệu `data-xfer2/` = data-xfer của round-3b (37 SFT + 7 DPO) + vòng 3 mới (50 + 25) = **87 SFT + 32 DPO**, chỉ bài train (đã assert 0 task_id ngoài `lcb_*`).
- Run id `20261202T143026-f5dc791a`: SFT 33 bước, loss 1.2831 → 0.2637; DPO 12 bước, loss 0.6931 → 0.4335. Log từng bước lưu tại `training_runs/20261202T143026-f5dc791a/loss_history.json`.
- Adapter lưu trên volume `helix-adapters` tại `/vol/checkpoints/helix-lora-xfer2`. `helix-lora-xfer`, `helix-lora-clean` và adapter round-2 không bị đụng tới.

## 3. Đánh giá: 30 bài held3+held4 × 3 harness × {base, xfer, xfer2} × 2 lần lặp = 540 ô

Pass@1 (số bài đạt / 30 mỗi lần lặp; text-only = số ô không gọi tool nào):

| Harness | Arm | Lặp 1 | Lặp 2 | Gộp 2 lần | Text-only gộp |
|---|---|---|---|---|---|
| pi-mono | base | 24 | 21 | 45/60 | 3 |
| pi-mono | xfer | 27 | 24 | 51/60 | 0 |
| pi-mono | **xfer2** | 27 | 24 | **51/60** | 1 |
| opencode | base | 0 | 0 | 0/60 | 60 |
| opencode | xfer | 7 | 9 | 16/60 | 32 |
| opencode | **xfer2** | 12 | 19 | **31/60** | 14 |
| hermes-agent | base | 2 | 5 | 7/60 | 39 |
| hermes-agent | xfer | 13 | 14 | 27/60 | 25 |
| hermes-agent | **xfer2** | 15 | 20 | **35/60** | 16 |

Kiểm định McNemar exact (ghép cặp theo bài; gộp dùng đơn vị bài×lần lặp = 60 cặp — hai lần lặp dùng chung 30 bài nên có tương quan, đọc kèm lưu ý này):

| So sánh | Lặp 1 | Lặp 2 | Gộp |
|---|---|---|---|
| opencode: xfer2 vs xfer | p = 0.2668 | p = 0.0129 | **p = 0.0059** |
| opencode: xfer2 vs base | p = 0.0005 | p < 0.0001 | p < 0.0001 |
| hermes: xfer2 vs xfer | p = 0.8036 | p = 0.2101 | p = 0.2153 |
| hermes: xfer2 vs base | p = 0.0010 | p = 0.0015 | p < 0.0001 |
| pi-mono: xfer2 vs xfer | p = 1.0000 | p = 1.0000 | p = 1.0000 |
| pi-mono: xfer2 vs base | p = 0.3750 | p = 0.5488 | p = 0.2101 |

**Phán quyết theo tiêu chí đăng ký trước (ADDENDUM §4): ĐẠT cả 3.**
1. hermes + opencode (gộp): xfer2 ≥ xfer về Pass@1 (35 ≥ 27; 31 ≥ 16) và text-only không tệ hơn (16 ≤ 25; 14 ≤ 32). ✔
2. pi-mono không thoái lui so với xfer: 51 = 51 (hòa đúng cả hai lần lặp: 27/27 và 24/24). ✔

## 4. Chi phí (Modal, workspace letrieu728, credit tháng 12)

| Mốc | Metered tháng 12 | Delta vòng 3c |
|---|---|---|
| Trước vòng 3c | $8.1095 | — |
| Sau thu trace 3a | $8.5295 | +$0.42 |
| Sau thu trace 3b+3c | $9.9895 | thu trace tổng +$1.88 |
| Sau train xfer2 | $10.2052 | +$0.22 |
| Sau eval lặp 1 (+ rerun) | $13.6852 | +$3.48 |
| Cuối vòng (đọc trễ) | $17.0752 | **tổng vòng +$8.97** |

- **Billed = $0.00 ở mọi mốc kiểm tra** (file `billing_*.json`). Tổng vòng +$8.97 < trần cứng $10. Credit tháng 12 còn ≈ $12.9.
- App đã dừng; kiểm tra cuối: 0 task / 0 container.

## 5. Hình (mọi hình vẽ từ CSV đã lưu trong `charts_data/`, PNG 300 dpi + PDF)

- `fig1_training_loss_xfer2`: Đường loss SFT của xfer2 chồng lên clean + xfer, và loss DPO, kèm learning rate (trục phụ).
- `fig2_pass1_repeats`: Pass@1 qua 2 lần lặp theo harness/arm (độ ổn định giữa các lần chạy lặp).
- `fig3_heatmap_eval_per_task`: Bản đồ nhiệt kết quả từng bài (30 bài × harness × arm, gộp 2 lần lặp).
- `fig4_heatmap_collect3_per_task`: Bản đồ nhiệt thu trace vòng 3 theo từng bài × harness/nguồn.
- `fig5_eval_pass1_by_harness`: Pass@1 gộp theo harness × arm, khoảng tin cậy Wilson 95%, điểm từng lần lặp chồng lên.
- `fig6_eval_textonly_by_harness`: Tỷ lệ text-only gộp theo harness × arm, khoảng tin cậy Wilson 95%.
- `fig7_paired_xfer2_vs_xfer`: So sánh ghép cặp xfer2 vs xfer (thắng/thua/hòa theo bài).
- `fig8_paired_xfer2_vs_base`: So sánh ghép cặp xfer2 vs base.
- `fig9_yield`: Sản lượng SFT/DPO mới vòng 3 theo harness × nguồn, và lũy kế so với 13 của round-3b + mốc cổng 23.

## 6. Điểm đạt được và điểm còn yếu (nói thẳng)

**Đạt được:**
- Cổng dữ liệu vượt xa yêu cầu: 50 SFT mới (cổng 10), lũy kế đa-harness 63 so với 13 của round-3b — điểm yếu "dữ liệu đa-harness mỏng" đã được vá thật.
- xfer2 thắng xfer trên opencode một cách có ý nghĩa thống kê (gộp p = 0.0059; lặp 2 riêng p = 0.0129) và thắng base trên cả opencode lẫn hermes ở cả hai lần lặp (p ≤ 0.0015).
- Tồn dư text-only trên opencode giảm hơn một nửa (32 → 14 trên 60 ô gộp); trên hermes giảm 25 → 16.
- pi-mono giữ nguyên đúng mức của xfer (hòa 51/51) — thêm dữ liệu đa-harness không làm thoái lui harness gốc.
- Có dữ liệu độ ổn định giữa các lần lặp (2 lần × 270 ô) — điều round-3b chưa có.

**Còn yếu / cần lưu ý:**
- Trên hermes, xfer2 hơn xfer về số nhưng chưa có ý nghĩa thống kê (gộp p = 0.2153); hướng thì nhất quán cả hai lần lặp (15 > 13; 20 > 14) nhưng chưa đủ mạnh để khẳng định.
- pi-mono chỉ là "không thoái lui", không có cải thiện (hòa đúng từng lần lặp; so với base cũng chưa có ý nghĩa, p = 0.21 gộp).
- Độ dao động giữa các lần lặp là thật và đáng kể: xfer trên hermes được 19/30 ở round-3b (1 lần chạy) nhưng 13 và 14 ở vòng này; base hermes 2 và 5. Các con số 1-lần-chạy (kể cả của round-3b) cần đọc kèm độ dao động này.
- Trace vòng 3 do chính xfer/clean sinh ra (tự chưng cất trên bài train, đã khai báo) — không phải dữ liệu người viết; DPO vòng 3 có 25 cặp mới nhưng vẫn chỉ từ tương phản dùng-tool/không-dùng-tool trên cùng bài.
- Tỷ lệ INFRA lần chạy đầu cao hơn round-3b (19/740 ô: 1 thu trace + 9 lặp 1 + 9 lặp 2; nguyên nhân: sinh văn bản rất dài / vòng lặp tool chạy quá đà, có ô tới 204 lần gọi tool). Tất cả đã chạy lại đúng 1 lần và đều có điểm; 0 INFRA còn sót.
- Text-only trên opencode của xfer2 vẫn còn 14/60 — giảm mạnh nhưng chưa hết.

## 7. Ghi chú vận hành

- Runtime khởi động lại 5 lần trong lúc chạy (chuỗi thu 3b/3c, chuỗi eval lặp 1, chuỗi eval lặp 2 ×2, chuỗi resume) — mọi lần đều tiếp tục an toàn nhờ driver bỏ qua ô đã có điểm; không ô nào bị chạy trùng thành 2 bản ghi (bản lần đầu của ô rerun được lưu `.attempt1`).
- Không sửa deck/báo cáo/script/Canva, không push GitHub trong vòng này. Số headline trên deck chỉ đổi khi Triệu duyệt sau.
- Adapter round-2 vẫn là bản chính thức cho tới khi Triệu quyết khác.
