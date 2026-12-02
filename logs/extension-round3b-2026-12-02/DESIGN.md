# DESIGN — Hai đường hoàn thiện phần mở rộng HELIX (đăng ký trước, 2026-12-02)

Ngày viết: 2026-12-02. Kế hoạch đăng ký trước (pre-registered) TRƯỚC khi chạy
bất kỳ lệnh GPU nào. Người duyệt hướng đi: Triệu (02/12/2026: "thử 2 đường
này") — quyết định này thay thế quyết định 12/11/2026 "không vòng 3" **chỉ
trong phạm vi kế hoạch này**. Việc thực thi vẫn cần Triệu duyệt riêng sau khi
đọc bản kế hoạch này.

Bối cảnh: đợt hoàn thiện 02/12/2026 (bằng chứng:
`../extension-complete-2026-12-02/RESULTS.md`) không cho điểm mới có ý nghĩa
thống kê: opencode base 0/30 vs clean 2/30 (p=0,5000); hermes-agent base 10/30
vs clean 7/30 (p=0,5488 — clean không chuyển sạch sang hermes); v6 cả hai
0/16; bằng chứng mạnh nhất vẫn là pi-mono gộp 3 lần: base 65/90, clean 77/89,
text-only của clean 0/89 (McNemar từng lần: 0,4531 / 0,0625 / 0,0625).

Hai đường:

- **Đường A — Lặp lại pi-mono:** chạy thêm đúng **2 lần lặp** clean vs base
  trên 30 bài held3+held4 (pi-mono), báo cáo đủ cả 5 lần, không chọn lọc.
- **Đường B — Adapter mới nhắm chuyển giao đa harness:** thu trace harness
  thật trên **20 bài train (lcb) mà thôi** ở opencode + hermes-agent, train
  **một** adapter mới (`helix-lora-xfer`) từ dữ liệu lcb đa harness, đánh giá
  trên held3+held4 ở cả 3 harness.

Thứ tự thực thi: **A trước** (rẻ, độc lập), **B sau** (có cổng sản lượng dữ
liệu trước khi train). Adapter vòng 2 vẫn là bản chính thức; adapter mới chỉ
được báo cáo như bằng chứng bổ sung, số headline trên slide chỉ đổi khi Triệu
duyệt riêng.

## 0. Cấu hình dùng chung (giống hệt đợt 02/12/2026)

| Hạng mục | Giá trị |
|---|---|
| Modal workspace | letrieu728 |
| Modal app | `helix-vllm-engine`, variant C (proxy + shim) |
| Serve script | `logs/r3-repeat-2026-11-25/01_modal_vllm_rebuild_C_clean.py` (không sửa; chỉ thêm adapter mới vào danh sách ở Đường B nếu script cần — diff ghi lại) |
| GPU | A10G, scaledown_window 180 s |
| Base model | Qwen/Qwen2.5-Coder-7B-Instruct |
| Temperature | 0.0 |
| Driver đánh giá | `logs/r3-repeat-2026-11-25/run_driver.py` (chạy tại chỗ, không sửa) |
| Max steps / timeout | 12 / 600 s |
| Chấm điểm | test suite ngoài (`run_test_cases`, sandbox 5 s) từ `tasks.json`; `verify_scoring.py` phải cho 0 mismatch |
| Quy tắc INFRA | tối đa 1 lần chạy lại/ô INFRA, ghi `REPLACEMENTS.log` |

## Đường A — 2 lần lặp pi-mono (clean vs base, 30 bài held3+held4)

### A1. Giao thức

- Đúng **2 lần lặp mới** (gọi là R4, R5), mỗi lần: 30 bài held3+held4 ×
  2 arm (base, `helix-lora-clean`) × pi-mono = 60 ô/lần, tổng **120 ô**.
- `helix-lora-clean` **không** train lại. Task set byte-identical với các
  lần O2/O1/R3 (sha256 ghi lại trước khi chạy).
- Không chạy thêm lần lặp thứ 3 dù kết quả thế nào (số lần lặp cố định tại
  đây, trước khi thấy kết quả).

### A2. Quy tắc chống chọn lọc (no-cherry-picking)

- Báo cáo **cả 5 lần** (O2, O1, R3, R4, R5) trong mọi bảng/biểu đồ; không
  bỏ lần nào, không thay lần nào.
- McNemar exact từng lần báo cáo đủ 5 giá trị, dạng khám phá.
- Số gộp 5 lần (base x/150, clean x/149±) chỉ báo cáo **mô tả** kèm caveat
  tương quan lặp (cùng 30 bài dùng lại) — không khẳng định p < 0,05 từ số gộp.
- Nếu một lần lặp cho p < 0,05: ghi rõ đây là 1 trong 5 lần kiểm định
  (multiplicity), không nâng ngôn từ phán quyết quá "một lần lặp đạt ý nghĩa
  thống kê ở mức khám phá".

### A3. Tiêu chí thành công (viết trước)

- **Chính (mô tả):** hướng chênh lệch Pass@1 (clean − base) trên pi-mono
  nhất quán qua các lần lặp (clean ≥ base ở ≥ 4/5 lần) và text-only của
  clean vẫn ≤ 1/30 ở cả R4 lẫn R5 → "hành vi dùng tool của clean trên
  pi-mono lặp lại được".
- **Phụ:** nếu ≥ 1 trong R4/R5 có McNemar p < 0,05 → báo cáo kèm caveat
  multiplicity ở A2; nếu không lần nào đạt → kết luận "chưa có lần lặp đơn
  lẻ nào đạt ý nghĩa thống kê", báo cáo nguyên trạng.

## Đường B — Adapter mới `helix-lora-xfer` (chuyển giao đa harness)

### B1. Ranh giới ô nhiễm (tuyệt đối)

- Dữ liệu train chỉ từ **20 bài `lcb_*`**. Không trace nào của held2, held3,
  held4, v6 được dùng — kể cả trace Phase 1 ngày 02/12/2026 (held3+held4).
- Script lọc ghi `data-xfer/manifest.json` xác nhận: 0 task_id ngoài lcb,
  danh sách task_id giữ/loại, shim-parse được mọi mẫu giữ lại.
- Tập đánh giá held3+held4 giữ nguyên vai trò held-out: adapter mới chưa
  từng thấy trace của chúng dưới bất kỳ dạng nào.

### B2. Thu trace mới (bắt buộc — dữ liệu hiện có không đủ)

Kiểm kê (`DATA_INVENTORY.md`): trace lcb dùng được hiện có chỉ ở pi-mono
(24 SFT + 5 DPO); opencode 0, hermes-agent 1. Do đó thu mới:

- **20 bài lcb × 2 harness (opencode, hermes-agent) × 2 arm (base,
  `helix-lora-clean`) = 80 ô**, cùng giao thức §0 (max-steps 12, chấm ngoài).
- Lý do 2 arm: base là arm có PASS trên hermes (10/30 ở Phase 1); clean là
  arm duy nhất từng PASS trên opencode (2/30 ở Phase 1). Cả hai đều hợp lệ
  làm nguồn SFT (giống fix: SFT gồm trace PASS của cả base lẫn LoRA cũ).
- Trích xuất bằng `extract_data.py` của fix (copy, diff-verified): SFT =
  trace PASS có ≥1 tool call; DPO = cặp cùng bài + cùng harness, chosen =
  PASS có tool, rejected = FAIL 0 tool call, cùng prompt (kiểm tra
  prompt_sha256). Định dạng: Hermes `<tool_call>`, bỏ tool_result, chuẩn
  hóa đường dẫn tuyệt đối → tên file tương đối (đúng định dạng bản sửa
  realtool).
- Dữ liệu train cuối = (24 SFT + 5 DPO pi-mono từ `data-clean/`) + (SFT/DPO
  mới từ opencode + hermes-agent). Số lượng thực tế ghi vào manifest, không
  ép đạt con số nào.

### B3. Cổng sản lượng (stop rule trước train)

- Nếu tổng SFT mới từ opencode + hermes-agent **< 6 mẫu**: **DỪNG Đường B
  trước train**, báo cáo "không thu đủ trace PASS đa harness trên bài train"
  như một kết quả (đây là phát hiện về nút thắt phía harness, không phải lỗi
  quy trình). Không hạ ngưỡng, không bổ sung dữ liệu từ bài đánh giá.
- Nếu ≥ 6 mẫu: tiếp tục B4. Sản lượng kỳ vọng (ước lượng, không phải tiêu
  chí): hermes-agent ~8–16 SFT; opencode 0–4 SFT.

### B4. Huấn luyện — một lần duy nhất, công thức giống hệt clean/realtool

- Script: copy `train_lora_clean.py` (O2), diff-verified, chỉ thay đường
  dẫn dữ liệu → `data-xfer/`. Base Qwen2.5-Coder-7B-Instruct, Unsloth 4-bit
  QLoRA + TRL SFT→DPO, r=16, alpha=32, max_seq 4096, seed 42, epochs 3,
  lr SFT 2.0e-4, lr DPO 5.0e-6, batch SFT 2×grad-accum 4, DPO 1×8.
- Adapter mới tên **`helix-lora-xfer`** trên volume `helix-adapters`.
  Không đụng vào `helix-lora`, `helix-lora-realtool`, `helix-lora-clean`.
- Chỉ ghi log loss/steps; không tune siêu tham số, không train lại với epoch
  khác. Train lỗi hoặc loss không giảm → báo cáo nguyên trạng, dừng Đường B.

### B5. Đánh giá

- **30 bài held3+held4 × 3 harness (pi-mono, opencode, hermes-agent) ×
  3 arm (base, `helix-lora-clean`, `helix-lora-xfer`) = 270 ô**, 1 lượt/ô,
  cùng deployment, cùng giao thức §0. Chạy mới cả 3 arm để so sánh cặp
  trong cùng đợt hợp lệ (số 02/12/2026 chỉ dùng làm tham chiếu mô tả).
- Chỉ số: Pass@1, tỉ lệ text-only, McNemar exact 2-phía (khám phá) cho
  xfer-vs-base và xfer-vs-clean theo từng harness. Wilson 95% CI cho mọi tỉ lệ.
- `verify_scoring.py` phải cho 0 mismatch.

### B6. Tiêu chí thành công (viết trước)

- **H-xfer (chính, theo từng harness ngoài pi-mono):** text-only của xfer ≤
  base **và** Pass@1 của xfer ≥ base (cùng dạng H1a/H1b của đợt 02/12).
  - hermes-agent đạt cả hai → "adapter đa harness sửa được điểm yếu chuyển
    giao mà clean để lại".
  - opencode: base ở sàn (text-only 30/30) nên tiêu chí đọc là text-only
    của xfer < 30/30 và Pass@1 ≥ 2/30 (mức clean đã đạt) — báo cáo kèm ghi
    chú sàn.
- **Không hồi quy pi-mono:** text-only của xfer ≤ 1/30 và Pass@1 ≥ base trên
  pi-mono. Nếu hồi quy → kết quả HỖN HỢP, báo cáo như vậy.
- Không đạt H-xfer ở hermes → kết quả âm tính, báo cáo nguyên trạng; không
  đổi tiêu chí sau khi thấy kết quả. p < 0,05 không phải điều kiện để nêu
  "không thua" (n=30, như tiền lệ O2 §5.1) nhưng mọi p đều báo cáo.

## 1. Chi phí ước tính (căn cứ: chi phí thật đợt 02/12/2026)

Đơn giá quan sát đợt 02/12: 187 ô ≈ +$1,98 → **≈ $0,0106/ô** (gồm idle/cold
start). Theo phase: opencode 60 ô +$0,33; hermes 60 ô +$0,78; v6 32 ô +$0,20;
held2 30 ô +$0,59. Train clean (20/11): ~+$0,08–0,21.

| Hạng mục | Số ô | Ước tính |
|---|---|---|
| Đường A: R4 + R5 pi-mono | 120 | ~$1,3 (khoảng $1,3–2,2 theo đơn giá held2) |
| Đường B: thu trace lcb (opencode+hermes) | 80 | ~$0,9 |
| Đường B: train `helix-lora-xfer` | — | ~$0,2 |
| Đường B: đánh giá 3 harness × 3 arm | 270 | ~$2,9 |
| **Tổng** | **470** | **~$5,3 (khoảng $5,2–6,4)** |

- **Trần cứng: $8,00 metered cộng dồn cho cả hai đường** (tính từ baseline
  `billing_before.json` trong thư mục này: December metered $1,9714).
- **Billed phải = $0,00 ở mọi điểm kiểm tra** (credit tháng 12 còn ~$28).
  Nếu billed > $0,00 ở bất kỳ snapshot nào → DỪNG toàn bộ GPU ngay.
- Snapshot billing: trước mọi GPU, sau Đường A, sau thu trace, sau train,
  sau đánh giá, sau dừng app + 1 lần đọc trễ (~60 s). Quy tắc dừng theo chi
  phí: sau mỗi sweep, nếu $/ô quan sát × số ô còn lại dự báo vượt trần $8
  → dừng sau ô hiện tại, dừng app, báo cáo phần đã xong.

## 2. Quy tắc sàn + an toàn (giống các đợt trước)

- Trước deploy: `modal app list` = 0 task; không bao giờ dừng app của người
  khác. Sau mỗi đợt: dừng app + xác minh 0 task/0 container.
- Upstream git status ghi trước/sau mỗi sweep; không commit/push ở đâu.
- Không sửa slide/báo cáo/script/Canva/Drive/GitHub trong đợt này. Không
  train lại `helix-lora-clean`. Không đụng adapter vòng 2 (chính thức).
- Token Modal: nếu auth lỗi → dừng GPU, báo cáo (Triệu cấp lại trong trình
  duyệt của mình).

## 3. Deliverables (dưới thư mục này, chuẩn như đợt 02/12/2026)

- `DESIGN.md` (file này), `DATA_INVENTORY.md`, `billing_before.json` (đã có).
- Khi thực thi: `RUN_LOG.md`, `RUN_REGISTRY.md`, `RESULTS.md` (tiếng Việt,
  nêu cả điểm đạt được lẫn điểm chưa đạt), `summary.json`, `summary.md`,
  `data-xfer/` (+ manifest), `runs/pathA|pathB/...` (output thô từng ô),
  `billing_*.json`, log từng sweep, `REPLACEMENTS.log`.
- Biểu đồ: matplotlib phong cách bài báo (serif, palette muted, CI 95%),
  PNG 300 dpi + PDF, sinh chỉ từ CSV đã lưu trong `charts_data/`; tối thiểu:
  (1) Pass@1 theo harness × arm, (2) text-only theo harness × arm,
  (3) Pass@1 pi-mono qua 5 lần lặp (Đường A), (4) win/loss từng bài Đường B.

## 4. Quyết định cần Triệu duyệt trước khi thực thi

1. Duyệt chạy Đường A (2 lần lặp, ~$1,3–2,2) — hay bỏ A, chỉ làm B?
2. Duyệt thu trace lcb đa harness (80 ô, ~$0,9) + cổng sản lượng ≥ 6 SFT
   mới (B3) — chấp nhận khả năng Đường B dừng trước train nếu opencode cho
   sản lượng 0?
3. Duyệt train `helix-lora-xfer` một lần duy nhất theo công thức B4 (~$0,2)
   và đánh giá 270 ô (~$2,9)?
4. Trần cứng $8 cho cả hai đường, billed $0,00 — xác nhận.
