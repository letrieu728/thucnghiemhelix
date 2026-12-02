# DESIGN — Hoàn thiện bằng chứng mở rộng HELIX: clean adapter trên opencode/hermes + tập bài mới (v6) (trần $8)

Ngày viết: 2026-12-02. Thiết kế đăng ký trước (pre-registered) TRƯỚC khi chạy bất kỳ lệnh GPU nào.
Người duyệt chủ trương: Triệu — duyệt ngày 2026-12-02 ("ok chạy thử đi, lập 1 kế hoạch sao cho hoàn thiện phần mở rộng này hoàn hảo nhất").
Trần: **$8 metered** cho toàn bộ việc này, chỉ dùng credit tháng 12 (mới $30), billed phải giữ **$0,00**.
Phạm vi: CHỈ đánh giá/kiểm chứng. KHÔNG train mới, KHÔNG train lại `helix-lora-clean`
(quyết định 2026-11-12 của Triệu: không vòng 3 — vẫn hiệu lực).

## 0. Baseline billing (kiểm tra 2026-12-02, trước GPU)

`modal billing summary --for 2026-12 --json`: metered **$0,0514** (volumes),
credits **$0**, billed **$0,00**. Credit tháng 12 mới nguyên $30 (credit reset
hàng tháng, không cộng dồn — tháng 11 đã dùng $29,14, phần dư hết hạn).
`modal app list` + `modal container list`: 0 app/task đang chạy (xác minh 2026-12-02).

## 1. Vấn đề — hai lỗ hổng bằng chứng của adapter sạch (đã xác minh)

Adapter `helix-lora-clean` (O2, train 20/11/2026 chỉ từ trace của 15 bài `lcb_*`:
24 SFT + 5 DPO) hiện có bằng chứng duy nhất trên **pi-mono**:
- 30 bài chưa thấy (held3+held4), 3 lượt: clean 24/30, 26/30, 27/29 chấm được
  (R3, 1 INFRA loại); gộp 77/89 vs base 65/90; McNemar từng lượt
  p = 0,4531 / 0,0625 / 0,0625 (chưa lượt nào < 0,05); text-only clean 0/30 cả 3 lượt.
- Held2 (15 bài): clean đã chạy 1 lượt ở O2 (so sánh phụ).

Hai lỗ hổng:
1. **Chưa từng đo trên opencode/hermes-agent.** Mọi số clean đều là pi-mono.
   Realtool (adapter ô nhiễm) có số 3 harness (pi-mono 28/35, opencode 7/35,
   hermes 13/35 trên 35 bài), nhưng clean thì không → chưa biết hành vi
   dùng tool của clean có chuyển qua harness khác không.
2. **Chưa từng đo ngoài held2/held3/held4.** Held3+held4 đã dùng 3 lượt;
   held2 đã dùng 1 lượt và là tập đã định hình thiết kế fix (adaptation).

Việc này lấp đúng hai lỗ hổng đó bằng đánh giá thuần, không tạo adapter mới,
không tạo khẳng định train mới.

## 2. Kiểm kê tập bài (xác minh 2026-12-02 từ manifest/log gốc)

| Tập | n | Quan hệ với clean | Đã chạy clean? |
|---|---|---|---|
| `lcb_*` (train pool) | 20 | Clean train trên trace của 15 bài (SFT) + 5 bài (DPO, tập con của 15) | Không (là tập train) |
| `held2_*` | 15 | Không train; nhưng nằm trong 35 bài đã định hình thiết kế fix (adaptation) | Có — 1 lượt ở O2 (phụ) |
| `held3_*` | 15 | Không train | Có — 3 lượt (O2/O1/R3) |
| `held4_*` | 15 | Không train | Có — 3 lượt (O2/O1/R3) |
| v6 fixtures (LiveCodeBench-style) | 16 | Không train; nội dung nhóm tái tạo, chấm public test only | **Chưa bao giờ** |
| held5 | — | Không tồn tại (chỉ là mục hướng phát triển trên slide) | — |

Lưu ý kiểm kê: "held-out v2 60" trong các log vòng 2 là **60 lượt chạy**
(held2 15 bài × 4 harness), không phải 60 bài. Không có tập bài hàm nào
ngoài held2/3/4 mà clean chưa từng chạm. Tập duy nhất thỏa cả hai điều kiện
"ngoài 20 bài train" + "chưa từng dùng trong đánh giá clean" là **16 fixture v6**
— nhưng thuộc kiểu bài khác (sửa lỗi có file seed, chấm public test), với
baseline đã biết ở sàn (bước 5: base 0/16, realtool 1/16; thất bại chủ yếu là
"không tham gia"). Phase 2 dùng tập này với caveat ghi rõ (§4).

## 3. Phase 1 — Kiểm chứng chéo harness: clean vs base trên opencode + hermes-agent

- Nhánh (2): base (`Qwen/Qwen2.5-Coder-7B-Instruct`) vs `helix-lora-clean`.
  Không chạy realtool (số của nó trên 2 harness này đã có từ REBUILD-fix).
- Bài (30): held3 (15) + held4 (15) — đúng tập đã dùng cho pi-mono, để so
  sánh được theo harness trên cùng bài. Thứ tự bài và giao thức giữ như các
  lượt pi-mono trước (paired theo bài).
- Harness (2): opencode, hermes-agent. Tổng: **2 nhánh × 2 harness × 30 bài
  = 120 lượt**.
- Giao thức: deployment variant C (proxy+shim, app `helix-vllm-engine`,
  script `01_modal_vllm_rebuild_C_clean.py` của R3 — serve base +
  `helix-lora-clean` từ volume `helix-adapters`), driver `run_driver.py`
  họ REBUILD-fix (bản đã chạy opencode/hermes ở REBUILD-fix),
  `prompt_template.txt` byte-identical, max-steps 12, timeout 600 s,
  temperature 0,0, chấm ngoài bằng test suite, 1 lượt/ô.
- Giả thuyết đăng ký trước:
  - **H1a (hành vi):** text-only của clean ≤ base trên từng harness
    (hành vi dùng tool chuyển được qua harness).
  - **H1b (kết quả):** Pass@1 của clean ≥ base trên từng harness
    (không thua). McNemar exact 2-phía theo từng harness báo cáo dạng
    KHÁM PHÁ (n = 30, không yêu cầu p < 0,05 để kết luận "không thua",
    cùng chuẩn với O2 §5.1).
- Phán quyết Phase 1:
  - H1a đạt cả 2 harness + H1b không thua cả 2 → "hành vi + kết quả của
    clean chuyển được qua opencode/hermes trên 30 bài này".
  - H1a đạt nhưng clean thua base ≥ 2 bài ở ≥ 1 harness → "hành vi chuyển
    được, kết quả không — HỖN HỢP, báo cáo như vậy".
  - Text-only clean > base ở ≥ 1 harness → "hành vi không chuyển sạch
    sang harness đó" — kết quả âm tính theo harness, báo cáo nguyên trạng.

## 4. Phase 2 — Mở rộng held-out: clean vs base trên 16 fixture v6 (pi-mono)

- Nhánh (2): base vs `helix-lora-clean`, chạy MỚI cả hai trong cùng đợt
  (không tái dùng số base của bước 5 làm đối chứng chính; số bước 5/O5 chỉ
  là tham chiếu mô tả).
- Fixture (16): đúng 16 fixture của bước 5 (`fixtures.json` byte-identical,
  stride 6, abc387–400 + arc191/193). Prompt gốc của fixture (KHÔNG dùng
  biến thể V1/V2 của O5 — đó là câu hỏi riêng của O5; ở đây giữ giao thức
  bước 5 để so được với baseline bước 5).
- Harness: pi-mono duy nhất (giao thức bước 5). Tổng: **2 × 16 = 32 lượt**.
  Thứ tự fixture-major (mỗi fixture: base rồi clean) như O5.
- Số liệu: **CHÍNH = tỉ lệ tham gia** (≥ 1 tool call đọc/sửa `solution.py`
  hoặc chạy test) + tỉ lệ text-only; Pass@1 là PHỤ, mô tả thuần (n = 16,
  baseline ở sàn: base 0/16 ở bước 5). McNemar clean-vs-base trong Phase 2
  báo cáo mô tả.
- **Caveat bắt buộc (ghi trên mọi bảng Phase 2):** fixture v6 là NỘI DUNG
  NHÓM TÁI TẠO, chấm trên PUBLIC TEST CASE ONLY; KHÔNG gọi là benchmark của
  tác giả hay đánh giá LiveCodeBench; kiểu bài khác bài hàm → chỉ mô tả
  cạnh nhau, KHÔNG test thống kê qua các tập bài, KHÔNG gộp số với held3/4.
- Phán quyết Phase 2:
  - Tham gia của clean > base (chênh ≥ 4/16) → "clean tham gia sửa lỗi
    tốt hơn base trên fixture v6 (mô tả, n = 16)".
  - Chênh < 4/16 hoặc clean ≤ base → "không thấy khác biệt tham gia rõ
    trên v6 — thất bại không-tham-gia vẫn còn ở clean trên kiểu bài này".

## 5. Phase 2b (TÙY CHỌN — chỉ chạy nếu sau Phase 2 delta metered < $3,00)

- Held2 (15 bài) clean vs base, pi-mono, 30 lượt: lượt lặp thứ 2 của clean
  trên held2 (lượt 1 ở O2). Chỉ mô tả + caveat adaptation (held2 đã định
  hình thiết kế fix). Không dùng để kết luận khái quát hóa.
- Nếu điều kiện ngân sách không thỏa → bỏ qua, ghi rõ trong báo cáo là
  "không chạy theo quy tắc đã đăng ký", không phải thiếu sót.

## 6. Phân tích — đăng ký trước (không đổi sau khi thấy kết quả)

- Mọi số headline tính lại ĐỘC LẬP từ raw output từng ô (không tin file
  summary); `verify_scoring.py` phải cho 0 mismatch (không thì báo cáo mismatch).
- Theo từng (harness × tập bài): Pass@1 + text-only (+ tham gia cho v6)
  từng nhánh, Wilson 95% CI, McNemar exact 2-phía clean-vs-base dạng khám phá.
- Gộp (mô tả): pi-mono held3+held4 qua 3 lượt cũ (O2/O1/R3) giữ nguyên cách
  báo cáo cũ (k/89, k/90 + Wilson CI); số mới của Phase 1/2 KHÔNG gộp p-value
  với các lượt cũ. **Caveat bắt buộc:** các lượt lặp dùng chung bài — không
  phải mẫu độc lập; không dùng số gộp để tuyên bố p < 0,05.
- INFRA: tối đa 1 rerun/ô, ghi REPLACEMENTS.log; ô INFRA sau rerun ghi INFRA,
  loại khỏi mẫu số và ghi rõ (như R3).
- Kết quả âm tính / không ý nghĩa: báo cáo nguyên trạng, không chọn ô đẹp.

## 7. Biểu đồ (kiểu bài báo — sinh từ file dữ liệu đã lưu, không gõ số tay)

matplotlib, style khoa học sạch (serif, palette muted, trục có nhãn, CI 95%):
- (a) Pass@1 clean vs base theo harness (pi-mono gộp 3 lượt cũ + opencode +
  hermes mới) kèm Wilson CI.
- (b) Phase 2: thắng/thua theo từng fixture (paired) cho tham gia + Pass@1.
- (c) Tỉ lệ text-only clean vs base theo harness/tập bài.
Mỗi biểu đồ: PNG 300 dpi + PDF, kèm CSV/JSON dữ liệu gốc cùng thư mục.

## 8. Chi phí ước tính (tỉ lệ đã đo, không phải cam kết)

- Deploy + warmup: ~$0,15–0,45.
- Phase 1: 120 lượt × ~$0,011 = ~$1,32 (tỉ lệ xấu $0,0176 → ~$2,11).
- Phase 2: 32 lượt × ~$0,007 = ~$0,22.
- Phase 2b (nếu chạy): 30 lượt × ~$0,012 = ~$0,36.
- **Tổng dự toán ~$2,0–2,8**, dưới trần $8 với đệm lớn.

## 9. Quy tắc cắt giảm + dừng — đăng ký trước (chỉ theo billing, không theo kết quả)

- Thứ tự: Phase 1 (opencode → checkpoint billing → hermes → checkpoint) →
  Phase 2 → checkpoint → (Phase 2b nếu đủ điều kiện §5) → dừng app.
- Nếu billed_cost > $0,00 ở BẤT KỲ lần kiểm tra nào → DỪNG toàn bộ GPU ngay,
  dừng app, xác minh 0 task, báo cáo.
- Nếu delta metered từ baseline (§0) vượt $8,00 → dừng ngay, báo cáo phần đã xong.
- Tối đa 1 rerun INFRA/ô (ghi REPLACEMENTS.log).
- Nếu auth Modal lỗi → DỪNG GPU, báo cáo, không tự retry vòng lặp auth
  (token renewal cần PTY + Triệu duyệt trong trình duyệt — xem TOOLS.md).

## 10. Quy tắc sàn + an toàn (tuyệt đối, không ngoại lệ)

- Snapshot `modal billing summary --json` TRƯỚC mọi GPU, sau mỗi phase,
  sau khi dừng app, và 1 lần delayed (billing có lag).
- Trước khi deploy: `modal app list`; chỉ deploy khi 0 task đang chạy;
  KHÔNG BAO GIỜ dừng app của người khác. Sau GPU cuối: dừng app + tự kiểm
  tra `modal app list` = 0 task.
- KHÔNG train, KHÔNG tune, KHÔNG thêm nhánh/bài/harness ngoài thiết kế này.
- KHÔNG commit/push ở đâu. KHÔNG sửa slide / báo cáo DOCX / Drive / GitHub /
  Canva. Adapter vòng 2 vẫn chính thức; việc này chỉ tạo bằng chứng + báo cáo
  độc lập trong thư mục này.
- Mọi lượt chạy ghi vào run registry (config, harness, adapter, tập bài,
  seed/thứ tự, chi phí); raw output lưu đầy đủ.

## 11. Deliverables (dưới thư mục này)

DESIGN.md (file này), RUN_REGISTRY.md, RUN_LOG.md, RESULTS.md (báo cáo cuối),
summary.json, summary.md, billing JSONs (before / sau từng phase / after-stop /
delayed), app-list logs, `runs/<phase>/<harness>/<model>/<task>/` (raw từng ô),
`charts/` (PNG + PDF + CSV/JSON dữ liệu gốc), script phân tích + vẽ biểu đồ
(sinh biểu đồ từ file dữ liệu đã lưu).

## 12. Trạng thái phê duyệt

Triệu duyệt chủ trương + trần $8 ngày 2026-12-02. DESIGN.md viết xong trước
mọi lệnh GPU. Chạy GPU bắt đầu khi có xác nhận cuối của Triệu cho đợt chạy này.
