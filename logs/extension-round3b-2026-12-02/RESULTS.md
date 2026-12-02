# HELIX — Mở rộng vòng 3b: Đường B tiếp tục tới huấn luyện (2026-12-02)

Báo cáo này thực thi đúng `ADDENDUM.md` (thư mục này, viết trước khi
chạy GPU; chỉ đạo của Triệu 02/12/2026 16:42 +07: "làm đủ để train" —
tiếp tục Đường B tới huấn luyện, thay thế quyết định dừng ở cổng sản
lượng của vòng 3). Kế hoạch gốc: `DESIGN.md` trong
`../extension-round3-prep-2026-12-02/`. Mọi con số dưới đây được tính
lại độc lập từ output thô (`result.json` của từng lượt chạy) bằng
`analyze_round3b.py`, không lấy từ file tóm tắt có sẵn. Đường A của
vòng 3 **không** làm lại; adapter `helix-lora-clean` **không** được
huấn luyện lại; adapter vòng 2 vẫn là bản chính thức.

## 1. Kế hoạch vs đã thực thi

| Hạng mục | Kế hoạch (ADDENDUM.md) | Đã thực thi |
|---|---|---|
| Thu trace vòng 2 — stage 2a | `helix-lora-realtool` temp 0.0, 20 bài lcb × opencode+hermes-agent (40 ô) | Đủ 40 ô, 0 ô INFRA còn lại (1 ô chạy lại 1 lần, có điểm) |
| Thu trace vòng 2 — stage 2b/2c | clean temp 0.7 mẫu 1/2, chỉ khi tích lũy < 6 | **Không cần chạy** — cổng đạt ngay sau 2a |
| Cổng sản lượng | Tích lũy SFT đa harness mới (vòng 1: 4 + vòng 2) ≥ 6 thì train | **13 (4 + 9) → ĐẠT → huấn luyện** |
| Huấn luyện | Một adapter `helix-lora-xfer`, công thức y hệt clean, dữ liệu chỉ từ bài train lcb | Train 1 lần, thành công (SFT loss 1,141 → 0,376; DPO 0,693 → 0,615) |
| Đánh giá | 270 ô chạy mới: 30 bài held3+held4 × 3 harness × base/clean/xfer | Đủ 270 ô, 0 ô INFRA còn lại (5 ô chạy lại 1 lần, đều có điểm) |
| Ngân sách | Trần cứng $8 metered gộp vòng 3 + 3b; billed = $0,00 | **Vòng 3b +$3,34; gộp +$6,17 < $8; billed $0,00 ở mọi điểm kiểm tra** |
| Kiểm chứng | `verify_scoring` 0 mismatch | 310 ô kiểm tra, **0 mismatch** |
| Biểu đồ | matplotlib PNG 300 dpi + PDF từ CSV đã lưu; đường cong loss từng step (chỉ đạo 14:11) | 8 hình trong `charts/`, dữ liệu trong `charts_data/` (xem §3–§4) |

Tổng cộng vòng 3b: **310 ô có điểm + 6 lượt INFRA đã lưu trữ** (316
`result.json`), app Modal đã dừng và xác minh 0 task/0 container.

## 2. Thu trace vòng 2 và cổng sản lượng

Chạy lại nguyên trạng temp 0.0 không sinh thêm trace (greedy tất
định), nên vòng 2 dùng arm `helix-lora-realtool` — adapter đã chứng
minh dùng tool trên chính hai harness này (opencode 7/35,
hermes-agent 13/35 trên bài đánh giá ở REBUILD-fix). Trace chỉ sinh
trên **bài train lcb** nên không có ô nhiễm bài đánh giá nào vào dữ
liệu của adapter mới.

| Harness | Arm | Pass@1 | Text-only | PASS có dùng tool (nguồn SFT) |
|---|---|---|---|---|
| opencode | realtool | 3/20 (15,0%; CI 5,2–36,0) | 16/20 | **3** |
| hermes-agent | realtool | 6/20 (30,0%; CI 14,5–51,9) | 11/20 | **6** |

Trích xuất bằng `extract_data_xfer_r2.py` (quy tắc y hệt vòng 1: SFT =
PASS + ≥1 tool call; định dạng Hermes `<tool_call>`, bỏ tool_result,
chuẩn hóa đường dẫn, shim-parse verify từng mẫu; dedupe theo sha256
của task_id + nội dung): thu được **9 SFT mới** (6 hermes-agent + 3
opencode, toàn bộ từ realtool), **0 DPO mới** (vòng 2 chỉ có một arm
mỗi harness nên không tạo được cặp chosen/rejected), 0 mẫu trùng bị
loại.

**Phán quyết cổng (ADDENDUM §2): tích lũy 4 + 9 = 13 ≥ 6 → ĐẠT.**
Stage 2b/2c (clean lấy mẫu temperature 0.7) không cần chạy theo đúng
thiết kế tuần tự đã đăng ký; kiểm tra đa dạng mẫu (sanity check
temperature) vì thế không áp dụng — nói thẳng là không có số liệu đó,
không phải thiếu sót quy trình.

Dữ liệu huấn luyện (`data-xfer/`, assert 0 task_id ngoài `lcb_*`):
**37 SFT** (24 pi-mono + 10 hermes-agent + 3 opencode) + **7 DPO**
(5 pi-mono + 2 hermes-agent), phủ 16 bài train duy nhất.

![Hình 3 — Thu trace vòng 1 + vòng 2 theo harness](charts/fig3_collect_by_harness.png)
*Hình 3: Pass@1 và tỉ lệ text-only khi thu trace trên 20 bài train (lcb) ở vòng 1 và vòng 2 — đây là thu dữ liệu train, không phải đánh giá.*

![Hình 5 — Heatmap thu trace vòng 2 từng bài](charts/fig5_heatmap_collect2_per_task.png)
*Hình 5: Heatmap kết quả thu trace vòng 2 (realtool) từng bài lcb theo harness — 9 ô PASS+tools là nguồn SFT mới của vòng 2.*

## 3. Huấn luyện `helix-lora-xfer`

Một lần train duy nhất (run `20261202T100346-49f4f2a6`, A100, ~186
giây), công thức y hệt clean: Unsloth 4-bit QLoRA r=16/alpha=32,
seed 42, epochs 3, SFT lr 2,0e-4 (batch 2×4), DPO lr 5,0e-6 (batch
1×8), max_seq 4096, `logging_steps=1`. Adapter lưu ở
`/vol/checkpoints/helix-lora-xfer` trên volume `helix-adapters`;
loss/LR/grad_norm từng step lưu ở
`training_runs/20261202T100346-49f4f2a6/loss_history.json` và xuất ra
`charts_data/training_loss_xfer.csv`.

- **SFT: 15 step, loss 1,141 → 0,376.**
- **DPO: 3 step, loss 0,6931 → 0,6148.**

![Hình 6 — Đường cong loss của xfer (chồng clean)](charts/fig6_training_loss_xfer.png)
*Hình 6: Đường cong loss huấn luyện của `helix-lora-xfer` (SFT 15 step: 1,141 → 0,376; DPO 3 step) với lịch learning rate ở trục phụ, chồng đường cong SFT của clean (9 step: 1,25 → 0,63) từ số liệu đã lưu vòng 3 — cùng định dạng step/stage nên so sánh được.*

## 4. Đánh giá 270 ô (30 bài held3+held4 × 3 harness × 3 arm)

Cả ba arm chạy mới trong cùng đợt (serve xfer variant, giao thức
chuẩn temp 0.0) để so sánh cặp hợp lệ. CI 95% Wilson; McNemar exact
2-phía là kiểm định khám phá.

| Harness | Arm | Pass@1 | Text-only |
|---|---|---|---|
| pi-mono | base | 24/30 (80,0%; CI 62,7–90,5) | 3/30 |
| pi-mono | clean | 24/30 (80,0%; CI 62,7–90,5) | 0/30 |
| pi-mono | **xfer** | **26/30 (86,7%; CI 70,3–94,7)** | **0/30** |
| opencode | base | 0/30 (0,0%; CI 0,0–11,4) | 30/30 |
| opencode | clean | 3/30 (10,0%; CI 3,5–25,6) | 25/30 |
| opencode | **xfer** | **10/30 (33,3%; CI 19,2–51,2)** | **16/30** |
| hermes-agent | base | 5/30 (16,7%; CI 7,3–33,6) | 16/30 |
| hermes-agent | clean | 6/30 (20,0%; CI 9,5–37,3) | 18/30 |
| hermes-agent | **xfer** | **19/30 (63,3%; CI 45,5–78,1)** | **7/30** |

McNemar exact theo từng harness (số bài chỉ một arm PASS):

| Harness | xfer vs base | xfer vs clean | clean vs base |
|---|---|---|---|
| pi-mono | p = 0,6875 (4–2) | p = 0,5000 (2–0) | p = 1,0000 (4–4) |
| opencode | **p = 0,0020 (10–0)** | p = 0,0923 (10–3) | p = 0,2500 (3–0) |
| hermes-agent | **p = 0,0005 (15–1)** | **p = 0,0023 (15–2)** | p = 1,0000 (5–4) |

Kiểm định theo tiêu chí H-xfer đã đăng ký (DESIGN B6, giữ nguyên):

- **hermes-agent — ĐẠT:** text-only của xfer 7/30 ≤ base 16/30 **và**
  Pass@1 19/30 ≥ base 5/30. Đây là harness mà clean từng không
  chuyển giao được (đợt hoàn thiện 02/12: clean 7/30 < base 10/30).
- **opencode — ĐẠT:** text-only 16/30 < 30/30 **và** Pass@1 10/30 ≥
  2/30 (kèm ghi chú sàn: base ở sàn 0/30 với text-only 30/30 nên
  chênh lệch Pass@1 bị giới hạn bởi sàn này).
- **pi-mono không hồi quy — ĐẠT:** text-only 0/30 ≤ 1/30 **và** Pass@1
  26/30 ≥ base 24/30.

**Phán quyết: cả ba tiêu chí H-xfer đều ĐẠT.** Trên hai harness ngoài
pi-mono, xfer vượt base có ý nghĩa thống kê ở kiểm định khám phá
(opencode p = 0,0020; hermes-agent p = 0,0005) và vượt clean trên
hermes-agent (p = 0,0023); trên pi-mono xfer cao hơn base 2 bài
nhưng không có ý nghĩa thống kê (p = 0,6875) — đúng kỳ vọng "không
hồi quy", không phải cải thiện. Trên opencode, xfer vs clean chưa
đạt p < 0,05 (p = 0,0923).

![Hình 1 — Pass@1 theo harness × arm](charts/fig1_eval_pass1_by_harness.png)
*Hình 1: Pass@1 của base, clean và xfer trên 30 bài held3+held4 theo từng harness (CI 95% Wilson).*

![Hình 2 — Tỉ lệ text-only theo harness × arm](charts/fig2_eval_textonly_by_harness.png)
*Hình 2: Tỉ lệ text-only (0 tool call) theo harness × arm (CI 95% Wilson) — xfer thấp nhất ở cả ba harness.*

![Hình 4 — Heatmap đánh giá từng bài](charts/fig4_heatmap_eval_per_task.png)
*Hình 4: Heatmap kết quả đánh giá từng bài (30 bài × 3 harness × 3 arm).*

![Hình 7 — Thắng/thua từng bài xfer vs base](charts/fig7_paired_xfer_vs_base.png)
*Hình 7: Kết quả cặp từng bài xfer vs base kèm số tool call của từng arm.*

![Hình 8 — Thắng/thua từng bài xfer vs clean](charts/fig8_paired_xfer_vs_clean.png)
*Hình 8: Kết quả cặp từng bài xfer vs clean kèm số tool call của từng arm.*

## 5. Chi phí

| Điểm kiểm tra | Metered (tháng 12) | Billed | Chênh lệch |
|---|---|---|---|
| Mở đầu vòng 3b (sau vòng 3) | $4,7628 | $0,00 | — |
| Sau thu trace stage 2a | $5,0628 | $0,00 | +$0,30 |
| Sau huấn luyện xfer | $5,2527 | $0,00 | +$0,19 |
| Sau đánh giá pi-mono | $6,4595 | $0,00 | +$1,21 |
| Sau đánh giá opencode | $7,1895 | $0,00 | +$0,73 |
| Sau đánh giá hermes-agent | $8,0995 | $0,00 | +$0,91 |
| Sau dừng app + đọc trễ | $8,1395 | $0,00 | +$0,04 |

Vòng 3b: **+$3,34 metered** (tính từ số chốt vòng 3 $4,8028). Gộp
vòng 3 (+$2,83) + vòng 3b: **+$6,17 so với baseline $1,9714 — dưới
trần cứng $8** (December metered $8,1395 ≤ $9,9714). **Billed $0,00 ở
mọi điểm kiểm tra** — toàn bộ được bù bằng credit tháng 12, không trừ
tiền thẻ.

## 6. Điểm đạt được

- **Cổng sản lượng đạt và Đường B đi tới huấn luyện:** vòng 2 với arm
  realtool thu thêm 9 SFT đa harness (3 opencode + 6 hermes-agent),
  tích lũy 13 ≥ 6 — vượt nút thắt phía harness mà vòng 1 đã chỉ ra
  (opencode 0/40, hermes/base 0/20), mà không hạ ngưỡng, không dùng
  bài đánh giá, không cần tới lấy mẫu temperature.
- **Adapter `helix-lora-xfer` được huấn luyện đúng một lần** với công
  thức y hệt clean trên dữ liệu chỉ từ bài train (37 SFT + 7 DPO);
  loss giảm đều (SFT 1,141 → 0,376; DPO 0,693 → 0,615) và số liệu
  từng step được lưu đầy đủ (Hình 6, chồng được với clean).
- **Cả ba tiêu chí H-xfer đã đăng ký đều đạt** trên 270 ô chạy mới:
  hermes-agent — harness mà clean từng thua base — nay xfer đạt
  19/30 vs base 5/30 (p = 0,0005) và vs clean 6/30 (p = 0,0023),
  text-only giảm từ 18/30 (clean) xuống 7/30; opencode xfer 10/30 vs
  base 0/30 (p = 0,0020); pi-mono không hồi quy (26/30, text-only
  0/30). Đây là bằng chứng đầu tiên trong chuỗi HELIX cho thấy việc
  bổ sung trace harness thật đa harness vào dữ liệu train cải thiện
  được chuyển giao sang harness ngoài pi-mono mà không làm mất hành
  vi trên pi-mono.
- Kiểm chứng độc lập: chấm lại 310 ô cho **0 mismatch**; mọi số trong
  báo cáo tính lại từ output thô.
- Chi phí gộp vòng 3 + 3b +$6,17 < trần $8, billed $0,00; không train
  lại clean, không đụng adapter vòng 2, không sửa
  slide/báo cáo/GitHub.

## 7. Điểm chưa đạt / giới hạn (nói thẳng)

- **Dữ liệu đa harness vẫn mỏng:** 13 SFT mới phủ 16 bài train duy
  nhất (trong tổng 37 SFT); vòng 2 không tạo được DPO mới nào (chỉ
  một arm mỗi harness) nên phần DPO đa harness vẫn chỉ là 2 cặp của
  vòng 1. Kết quả dương tính ở quy mô này cần được đọc là bằng chứng
  quy mô nhỏ, chưa phải khẳng định tổng quát.
- **Chưa có ý nghĩa thống kê ở mọi so sánh:** pi-mono xfer vs base
  p = 0,6875 (chỉ "không hồi quy" như tiêu chí yêu cầu, không phải
  cải thiện); opencode xfer vs clean p = 0,0923 chưa đạt 0,05. Ba
  harness × nhiều cặp so sánh là kiểm định khám phá (multiplicity),
  n = 30 bài/harness.
- **opencode vẫn ở vùng sàn thấp:** xfer 10/30 (33,3%) là cải thiện
  lớn so với 0/30 của base nhưng vẫn xa mức pi-mono; text-only của
  xfer trên opencode còn 16/30 — hành vi dùng tool trên harness này
  mới được một phần.
- **realtool đóng vai trò "giáo viên" trace:** dữ liệu vòng 2 do
  `helix-lora-realtool` sinh (adapter từng train trên trace của chính
  35 bài đánh giá cũ ở REBUILD-fix), nhưng mọi trace vòng 2 chỉ sinh
  trên bài train lcb và đánh giá dùng bài held3+held4 chưa từng chạm
  — không có ô nhiễm bài đánh giá vào xfer; tuy vậy chất lượng trace
  phụ thuộc vào realtool, và xfer không phải một vòng lặp tự tiến hóa
  khép kín.
- Stage 2b/2c (lấy mẫu temperature 0.7) không chạy nên không có số
  liệu kiểm tra đa dạng mẫu; variant sampling đã chuẩn bị
  (`01_modal_vllm_rebuild_C_sample.py`) nhưng chưa deploy lần nào.
- Số headline trên slide không đổi trong đợt này (chỉ đổi khi Triệu
  duyệt riêng); adapter vòng 2 vẫn là bản chính thức.

## 8. File bằng chứng

- `ADDENDUM.md` (đăng ký trước), `DESIGN.md` (copy từ prep),
  `RUN_REGISTRY.md`, `RUN_LOG.md`
- `runs/collect2a/` (40 ô thu trace vòng 2), `runs/eval/` (270 ô đánh
  giá) — output thô từng lượt (+ 6 thư mục `.attempt1` của các lượt
  INFRA), `REPLACEMENTS.log`
- `data-xfer-new2/` (9 SFT + 0 DPO vòng 2, `manifest_new.json`),
  `data-xfer/` (37 SFT + 7 DPO, `manifest.json`, `provenance.json`)
- `training_runs/20261202T100346-49f4f2a6/` (`loss_history.json`,
  `metadata.json`, `versions.json`), `train_xfer.log`
- `summary.json`, `summary.md`, `charts_data/*.csv` (gồm
  `training_loss_xfer.csv`), `analyze_round3b.py`
- `charts/fig1–fig8` (PNG 300 dpi + PDF), `make_charts_round3b.py`
- `billing_*.json` (mở đầu/sau 2a/sau train/sau từng khối đánh giá/sau
  dừng/đọc trễ), `verify_scoring.log` (310 ô, 0 mismatch)
- Script đã vá (diff kèm theo, bản gốc không đụng):
  `extract_data_xfer_r2.py`, `build_data_xfer.py`,
  `train_lora_xfer.py` (chỉ đổi `LOCAL_DATA_DIR`),
  `verify_scoring_r3b.py` (glob 4 tầng); script đã chuẩn bị nhưng
  không deploy: `01_modal_vllm_rebuild_C_sample.py` (stage 2b/2c)
- Log từng sweep: `collect2a_*.log`, `eval_<harness>_<arm>.log`,
  `rerun_*.log`, `warmup_*.log`, `modal_deploy*.log`,
  `app_stop_*.log`
