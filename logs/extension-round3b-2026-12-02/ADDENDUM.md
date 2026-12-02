# ADDENDUM — Đường B vòng 3b: thu đủ dữ liệu để train (đăng ký trước, 2026-12-02)

Ngày viết: 2026-12-02, TRƯỚC khi chạy bất kỳ lệnh GPU nào của vòng 3b.
Chỉ đạo của Triệu (02/12/2026 16:42 +07): "làm đủ để train" — tiếp tục
Đường B tới huấn luyện, thay thế quyết định dừng ở cổng sản lượng của
vòng 3 (`../extension-round3-2026-12-02/RESULTS.md` §3). Mọi ràng buộc
khác của `DESIGN.md` (thư mục `../extension-round3-prep-2026-12-02/`)
giữ nguyên: chỉ bài train `lcb_*`, cổng ≥ 6 SFT đa harness mới, trần
cứng $8 gộp vòng 3 + 3b, billed phải = $0,00, không train lại clean,
không đụng adapter vòng 2.

Bối cảnh vòng 3 (đã xong, không làm lại): Đường A đạt tiêu chí A3
(clean ≥ base 5/5 lần lặp pi-mono). Thu trace vòng 1 (80 ô lcb ×
opencode+hermes-agent × base+clean, giao thức temp 0.0) cho **4 SFT +
2 DPO** (toàn bộ hermes-agent/clean); opencode 0/20 PASS cả hai arm,
hermes-agent/base 0/20. Cổng ≥ 6 không đạt → vòng 3 dừng trước train.
Chi phí vòng 3: +$2,83 metered (December metered $4,8028 ở lần đọc
trễ), billed $0,00.

## 1. Thu trace vòng 2 (tuần tự, dừng sớm khi đủ)

Chạy lại nguyên trạng temp 0.0 không sinh thêm trace (greedy tất định),
nên vòng 2 dùng hai phương pháp có thể tăng sản lượng PASS thật. Thứ
tự tuần tự; trích xuất và kiểm tra cổng sau **mỗi** stage; stage sau
chỉ chạy khi tích lũy SFT đa harness mới (vòng 1: 4 + vòng 2) vẫn < 6.

| Stage | Arm / phương pháp | Serve | Ô |
|---|---|---|---|
| 2a | `helix-lora-realtool`, giao thức chuẩn (temp 0.0 như vòng 1) | script chuẩn r3-repeat (không sửa) | 20 lcb × opencode+hermes-agent = 40 |
| 2b (chỉ khi < 6) | `helix-lora-clean`, lấy mẫu temperature 0.7, mẫu 1 | variant sampling (xem dưới) | 40 |
| 2c (chỉ khi < 6) | `helix-lora-clean`, temperature 0.7, mẫu 2 | variant sampling | 40 |

- Lý do chọn realtool: adapter này đã chứng minh dùng tool trên chính
  hai harness này (opencode 7/35, hermes-agent 13/35 trên bài đánh giá
  ở REBUILD-fix). Trace vòng 2 chỉ sinh trên **bài train lcb** nên
  không có ô nhiễm bài đánh giá nào vào dữ liệu của adapter mới.
- Cơ chế temperature 0.7 (CLI harness không có cờ temperature): bản vá
  `01_modal_vllm_rebuild_C_sample.py` trong thư mục này = script chuẩn
  variant C + đúng một thay đổi trong proxy `_chat_completions`: nếu
  `model == "helix-lora-clean"` thì đặt `payload["temperature"] = 0.7`
  trước khi chuyển cho vLLM (diff: `serve_sample.diff`; dòng log proxy
  ghi temperature hiệu lực). Variant này **chỉ** deploy trong stage
  2b/2c; đánh giá dùng lại script chuẩn/xfer. Kiểm tra tính đa dạng:
  báo cáo số cặp (mẫu 1, mẫu 2) cùng bài cho `solution_final.py` khác
  nhau (sanity check temperature có hiệu lực).
- Trần vòng 2: **≤ 120 ô** và **metered vòng 2 ≤ $1,60** (dừng stage
  hiện tại nếu snapshot cho thấy sẽ vượt).
- Giao thức mỗi ô giống hệt vòng 1: driver `run_driver.py` (copy vòng
  3), max-steps 12, timeout 600 s, chấm ngoài, 1 lượt/ô; INFRA tối đa
  1 lần chạy lại/ô, ghi `REPLACEMENTS.log`.
- Trích xuất sau mỗi stage bằng bản vá `extract_data_xfer_r2.py` (từ
  `extract_data_xfer.py` vòng 3, diff lưu kèm): quy tắc y hệt vòng 1
  (SFT = PASS + ≥ 1 tool call; Hermes `<tool_call>`, bỏ tool_result,
  chuẩn hóa đường dẫn, shim-parse verify từng mẫu), với hai điểm mở
  rộng ghi trước tại đây:
  - SFT gồm mọi trace PASS+tool của các arm vòng 2 (realtool, clean
    mẫu 1/2), **dedupe** theo sha256 của (task_id, nội dung assistant
    đã tái cấu trúc) để loại trùng hệt do lấy mẫu.
  - DPO: tối đa **1 cặp/(harness, task)** trong vòng 2; chosen = trace
    PASS+tool đầu tiên theo thứ tự ưu tiên [realtool, clean-s1,
    clean-s2], rejected = trace FAIL + 0 tool đầu tiên cùng thứ tự,
    cùng prompt sha256. Không tạo cặp DPO xuyên vòng 1↔2 (cặp vòng 1
    giữ nguyên).
- Dữ liệu vòng 1 (`../extension-round3-2026-12-02/data-xfer-new/`:
  4 SFT + 2 DPO) được đọc và gộp nguyên trạng khi build; thư mục vòng
  3 không bị sửa.

## 2. Cổng sản lượng (giữ nguyên ngưỡng, tính tích lũy)

- Tích lũy SFT đa harness mới = 4 (vòng 1) + SFT mới vòng 2 (sau
  dedupe). **≥ 6 → tiếp tục huấn luyện** (§3). **< 6 sau stage 2c →
  DỪNG**, báo cáo nguyên trạng. Không hạ ngưỡng, không thêm vòng thu
  thứ 3, không bổ sung dữ liệu từ bài đánh giá (held2/3/4, v6) dưới
  bất kỳ dạng nào.

## 3. Huấn luyện (chỉ khi cổng đạt) — một lần duy nhất

- Một adapter **`helix-lora-xfer`** trên volume `helix-adapters`, công
  thức giống hệt clean (DESIGN B4): base Qwen2.5-Coder-7B-Instruct,
  Unsloth 4-bit QLoRA + TRL SFT→DPO, r=16, alpha=32, max_seq 4096,
  seed 42, epochs 3, lr SFT 2.0e-4, lr DPO 5.0e-6, batch SFT 2×4, DPO
  1×8. Script: bản vá `train_lora_xfer.py` (chỉ đổi `LOCAL_DATA_DIR`
  → `data-xfer/` của vòng 3b; diff lưu kèm). Không tune siêu tham số.
  Train lỗi kỹ thuật → tối đa 1 lần retry cùng config, ghi log; lỗi
  nữa hoặc loss không giảm → dừng, báo cáo nguyên trạng.
- Dữ liệu = `data-clean` (24 SFT + 5 DPO pi-mono lcb, verbatim) +
  vòng 1 (4 SFT + 2 DPO) + vòng 2 (toàn bộ SFT/DPO mới). Build bằng
  bản vá `build_data_xfer.py`: assert 0 task_id ngoài `lcb_*`, ghi
  `manifest.json` + `provenance.json` (counts + sha256) như vòng 3.
- Theo chỉ đạo 14:11 của Triệu: script train ghi loss/LR/grad_norm
  từng step (`logging_steps=1`) vào `loss_history.json`; xuất
  `charts_data/training_loss_xfer.csv` và vẽ biểu đồ đường cong loss
  kiểu bài báo, chồng đường cong clean
  (`../extension-round3-2026-12-02/charts_data/training_loss_clean.csv`)
  nếu so sánh được (cùng định dạng step/stage).

## 4. Đánh giá (chỉ khi train xong)

- **270 ô chạy mới**: 30 bài held3+held4 × 3 harness (pi-mono,
  opencode, hermes-agent) × 3 arm (base, `helix-lora-clean`,
  `helix-lora-xfer`), 1 lượt/ô, serve xfer variant
  (`01_modal_vllm_rebuild_C_xfer.py`, copy vòng 3), giao thức chuẩn
  temp 0.0. Chạy mới cả 3 arm trong cùng đợt để so sánh cặp hợp lệ.
- Chỉ số: Pass@1, tỉ lệ text-only, McNemar exact 2-phía (khám phá)
  xfer-vs-base và xfer-vs-clean theo từng harness, Wilson 95% CI.
  `verify_scoring.py` phải cho 0 mismatch; mọi số tính lại độc lập từ
  output thô.
- Tiêu chí H-xfer (DESIGN B6, giữ nguyên): hermes-agent — text-only
  của xfer ≤ base **và** Pass@1 ≥ base; opencode — text-only < 30/30
  và Pass@1 ≥ 2/30 (kèm ghi chú sàn); pi-mono không hồi quy
  (text-only ≤ 1/30 và Pass@1 ≥ base). Không đạt → báo cáo nguyên
  trạng, không đổi tiêu chí sau khi thấy kết quả.
- Hình (matplotlib, serif, palette muted, PNG 300 dpi + PDF, chỉ từ
  CSV đã lưu trong `charts_data/`): Pass@1/text-only theo harness ×
  arm kèm CI; heatmap từng bài (harness × arm); win/loss từng bài;
  đường cong loss (§3).

## 5. Tiền

- Trần cứng **$8,00 metered cộng dồn vòng 3 + 3b**, tính từ baseline
  December metered $1,9714 (`billing_before.json` của prep) → December
  metered **≤ $9,9714**. Vòng 3 đã dùng +$2,83; snapshot mở đầu vòng
  3b ghi ở `billing_before_round3b.json` (kỳ vọng ~$4,76–4,80, còn
  ~$5,2).
- **Billed phải = $0,00 ở mọi snapshot** (credit tháng 12). Billed >
  $0,00 ở bất kỳ snapshot nào → DỪNG toàn bộ GPU ngay.
- Snapshot: trước mọi GPU, sau 2a, sau 2b, sau 2c, sau train, sau
  eval, sau dừng app + 1 lần đọc trễ (~60 s). Quy tắc dừng chi phí:
  sau mỗi sweep, nếu $/ô quan sát × số ô còn lại dự báo vượt trần →
  dừng sau sweep hiện tại, dừng app, báo cáo phần đã xong.
- Trước deploy: `modal app list` = 0 task; cuối đợt dừng app + xác
  minh 0 task/0 container. Không dừng app của người khác.

## 6. Ràng buộc cứng

- Không làm lại Đường A. Không train lại `helix-lora-clean`. Không
  đụng adapter vòng 2 (`helix-lora`), `helix-lora-realtool` (chỉ dùng
  làm arm sinh trace), hay thư mục bằng chứng vòng 3/prep (chỉ đọc).
- Train `helix-lora-xfer` tối đa 1 lần (+1 retry kỹ thuật cùng config
  nếu lỗi, ghi log).
- Không sửa slide/báo cáo/script/Canva/Drive/GitHub; không commit/push
  ở đâu. Số headline trên slide chỉ đổi khi Triệu duyệt riêng.
- Token Modal lỗi auth → dừng GPU, báo cáo.

## 7. Deliverables (thư mục này)

`ADDENDUM.md` (file này), `RUN_LOG.md`, `RUN_REGISTRY.md`, `RESULTS.md`
(tiếng Việt; phán quyết theo cổng/H-xfer; chi phí + billed $0,00; cả
điểm đạt được lẫn điểm chưa đạt; nói thẳng nếu cổng vẫn không đạt hoặc
tiêu chí fail), `summary.json`, `summary.md`, `runs/collect2*/` +
`runs/eval/` (output thô từng ô), `data-xfer-new2/` (trích xuất vòng
2), `data-xfer/` (+ manifest/provenance, chỉ khi cổng đạt),
`training_runs/<run_id>/loss_history.json` (chỉ khi train),
`charts/` + `charts_data/*.csv`, `billing_*.json`, log từng sweep,
`REPLACEMENTS.log`, các script đã vá kèm diff.
