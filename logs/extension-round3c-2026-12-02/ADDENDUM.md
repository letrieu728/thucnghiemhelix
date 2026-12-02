# ADDENDUM — Vòng fix mở rộng HELIX (round-3c, đăng ký trước 2026-12-02)

Ngày viết: 2026-12-02 (trước khi chạy bất kỳ lệnh GPU nào của vòng này).
Chỉ đạo của Triệu 02/12/2026 19:50 +07: "Chạy vòng fix: thu thêm trace,
train lại, đánh giá lặp" — sửa các điểm yếu đã biết của kết quả vòng 3b
(dữ liệu đa harness mỏng, đánh giá mới 1 lần, text-only còn sót trên
opencode). Bổ sung 19:51 +07: lưu bộ biểu đồ đa dạng kiểu bài báo khoa học
(đường, nhiệt, cột có CI, thắng/thua cặp, sản lượng thu trace) — mọi hình
sinh từ CSV đã lưu trong `charts_data/`.

Bối cảnh (bằng chứng vòng 3b, `../extension-round3b-2026-12-02/RESULTS.md`):
`helix-lora-xfer` train trên 37 SFT + 7 DPO (chỉ bài train lcb); đánh giá
270 ô một lần: pi-mono base/clean/xfer = 24/24/26, opencode 0/3/10,
hermes-agent 5/6/19; cả 3 tiêu chí H-xfer đạt; chi phí vòng 3b +$3,34.
Điểm yếu cần sửa: (a) SFT đa harness mới chỉ 13 mẫu (10 hermes + 3
opencode), DPO đa harness chỉ 2 cặp; (b) đánh giá mới chạy 1 lần — chưa
biết độ ổn định lặp; (c) text-only của xfer trên opencode còn 16/30.

Kế hoạch gốc: `DESIGN.md` (copy từ `../extension-round3-prep-2026-12-02/`).
Vòng này KHÔNG làm lại Đường A, KHÔNG train lại `helix-lora-clean`,
KHÔNG đụng `helix-lora-xfer`, adapter vòng 2 (`helix-lora`) vẫn chính thức.
Số headline trên slide chỉ đổi khi Triệu duyệt riêng.

## 0. Cấu hình dùng chung (giống hệt vòng 3b)

| Hạng mục | Giá trị |
|---|---|
| Modal workspace | letrieu728 |
| Modal app | `helix-vllm-engine`, variant C (proxy + shim), A10G, scaledown 180 s |
| Base model | Qwen/Qwen2.5-Coder-7B-Instruct |
| Driver | `run_driver_r3c.py` (copy của driver vòng 3b; chỉ thêm model `xfer2` → `helix-lora-xfer2`; diff ghi lại) |
| Max steps / CLI timeout | 12 / 600 s |
| Chấm điểm | test suite ngoài (`run_test_cases`, sandbox 5 s) từ `tasks.json`; `verify_scoring` phải 0 mismatch |
| Quy tắc INFRA | mỗi ô INFRA chạy lại đúng 1 lần (ghi `REPLACEMENTS.log`), chạy lại trong cùng đợt serve của stage đó |
| Task set | `tasks.json` 65 bài (20 lcb + 45 held2/3/4, byte-identical vòng 3b); thu trace dùng 20 `lcb_*`, đánh giá dùng 30 held3+held4 |

## 1. Thu trace vòng 3 (chỉ bài train lcb × opencode + hermes-agent)

Ba stage, tổng trần **≤ 200 ô, ≤ ~$2 metered** cho cả phần thu:

| Stage | Arm / phương pháp | Serve | Ô |
|---|---|---|---|
| 3a | `helix-lora-xfer` temp 0.0 | chuẩn (`01_modal_vllm_rebuild_C_xfer.py`, không sửa) | 20 lcb × 2 harness = 40 |
| 3b | `helix-lora-xfer` temp 0.7, 2 mẫu/bài | sampling (`01_modal_vllm_rebuild_C_sample3c.py`: proxy ép `temperature=0.7` cho `helix-lora-xfer` + `helix-lora-clean`; diff ghi lại) | 20 × 2 × 2 mẫu = 80 |
| 3c | `helix-lora-clean` temp 0.7, 2 mẫu/bài | sampling (cùng deployment với 3b) | 20 × 2 × 2 mẫu = 80 |

Lý do chọn arm: xfer là arm PASS nhiều nhất trên cả hai harness ở vòng 3b
(opencode 10/30, hermes 19/30 trên bài đánh giá) nên kỳ vọng sinh nhiều
trace PASS+tools nhất trên bài train; lấy mẫu temp 0.7 (rejection
sampling) tăng đa dạng và sản lượng so với greedy tất định; clean temp 0.7
bổ sung nguồn trace độc lập với xfer. Mọi trace chỉ sinh trên **bài train
lcb** — không ô nhiễm bài đánh giá.

Thứ tự: 3a → (snapshot billing) → 3b → 3c → dừng app. Nếu sau bất kỳ stage
nào, chi phí thu tích lũy dự báo vượt ~$2 hoặc tổng vòng dự báo vượt trần
$10 → dừng thu, chuyển sang trích xuất với phần đã có.

## 2. Trích xuất và cổng sản lượng

Trích xuất bằng `extract_data_xfer_r3.py` (copy của bản r2 vòng 3b, diff ghi
lại): SFT = PASS + ≥1 tool call, định dạng Hermes `<tool_call>`, bỏ
tool_result, chuẩn hóa đường dẫn, shim-parse verify từng mẫu; dedupe theo
sha256(task_id + nội dung assistant) **trong vòng 3 và so với 37 SFT của
`data-xfer` vòng 3b** (mẫu trùng với dữ liệu cũ không tính là MỚI).

DPO: cùng bài + cùng harness, chosen = PASS có tool, rejected = FAIL 0 tool
call (text-only), cùng prompt (kiểm tra prompt_sha256); tối đa 1 cặp/(harness,
bài); thứ tự ưu tiên ứng viên [xfer-t0, xfer07-s1, xfer07-s2, clean07-s1,
clean07-s2] cho cả hai phía; dedupe so với 7 DPO của vòng 3b theo
sha256(task_id + chosen + rejected). Mục tiêu DPO vòng này: phạt đúng lỗi
text-only, đặc biệt trên opencode.

**Cổng sản lượng (stop rule trước train):** chỉ train khi vòng 3 cho
**≥ 10 SFT đa harness MỚI** (sau dedupe; tích lũy ≥ 23 so với 13 của vòng
3b). Nếu < 10 → **DỪNG trước train**, báo cáo nguyên trạng; không hạ
ngưỡng, không bổ sung dữ liệu từ bài đánh giá, không thu thêm vòng nữa.

## 3. Huấn luyện `helix-lora-xfer2` (nếu cổng đạt — đúng một lần)

- Dữ liệu `data-xfer2/` = `data-xfer` vòng 3b (37 SFT + 7 DPO, nguyên văn)
  + SFT/DPO mới vòng 3 (build bằng `build_data_xfer2.py`, diff ghi lại;
  assert 0 task_id ngoài `lcb_*`; manifest + provenance ghi counts/sha256).
- Script `train_lora_xfer2.py`: copy của `train_lora_xfer.py` vòng 3b, chỉ
  đổi `LOCAL_DATA_DIR` → `data-xfer2/` và `final_adapter_dir` →
  `helix-lora-xfer2` (diff ghi lại). Công thức y hệt clean/xfer: Unsloth
  4-bit QLoRA + TRL SFT→DPO, r=16, alpha=32, max_seq 4096, seed 42,
  epochs 3, SFT lr 2,0e-4 (batch 2×4), DPO lr 5,0e-6 (batch 1×8),
  `logging_steps=1`, A100.
- **Đúng một lần train**; lỗi kỹ thuật được chạy lại đúng 1 lần với cấu hình
  y hệt (ghi log). Loss không giảm → báo cáo nguyên trạng, dừng.
- Loss/LR/grad_norm từng step lưu ở `training_runs/<run_id>/loss_history.json`
  và xuất `charts_data/training_loss_xfer2.csv` để vẽ đường cong loss chồng
  clean + xfer (từ CSV đã lưu của các vòng trước).

## 4. Đánh giá lặp (nếu đã train)

- **30 bài held3+held4 × 3 harness (pi-mono, opencode, hermes-agent) ×
  3 arm (base, `helix-lora-xfer`, `helix-lora-xfer2`) × 2 lần lặp = 540 ô**,
  cùng deployment (serve variant `01_modal_vllm_rebuild_C_xfer2.py`: thêm
  adapter `helix-lora-xfer2`, `--max-loras 5`; diff ghi lại), temp 0.0,
  cùng giao thức §0. Cả hai lần lặp đều chạy mới trong đợt này (số vòng 3b
  chỉ dùng làm tham chiếu mô tả).
- Chỉ số: Pass@1, tỉ lệ text-only, Wilson 95% CI; McNemar exact 2-phía
  (khám phá) cho xfer2-vs-xfer và xfer2-vs-base theo từng harness, từng lần
  lặp và gộp (gộp kèm caveat tương quan lặp: cùng 30 bài dùng lại).
- `verify_scoring` phải 0 mismatch.

**Tiêu chí đăng ký trước:**
- **Chính (gộp 2 lần lặp):** trên hermes-agent + opencode, Pass@1 gộp của
  xfer2 ≥ xfer và text-only gộp của xfer2 không tệ hơn xfer (từng harness).
- **Không hồi quy pi-mono:** Pass@1 gộp của xfer2 ≥ xfer trên pi-mono
  (text-only báo cáo kèm).
- Không đạt → báo cáo nguyên trạng (âm tính/hỗn hợp), không đổi tiêu chí
  sau khi thấy kết quả. p < 0,05 không phải điều kiện của phán quyết
  (n = 30 bài/harness × 2 lần lặp, kiểm định khám phá, multiplicity ghi rõ).

## 5. Chi phí

- **Trần cứng vòng này: $10,00 metered** tính từ baseline
  `billing_before_round3c.json` (December metered $8,1095 → trần December
  metered ≤ $18,1095). Credit tháng 12 còn ~$21,9.
- **Billed phải = $0,00 ở mọi snapshot**; billed > $0,00 → DỪNG toàn bộ GPU.
- Ước tính (đơn giá vòng 3b ≈ $0,0106/ô đánh giá, ~$0,0075/ô thu):
  thu 200 ô ~$1,5–2,0; train ~$0,2; đánh giá 540 ô ~$5,7; tổng ~$7,4–7,9.
- Snapshot billing: mở đầu, sau 3a, sau 3b+3c, sau train, sau mỗi khối đánh
  giá (theo harness × lần lặp), sau dừng app + 1 lần đọc trễ (~60 s).
  Spend guard của driver (`--clock-start-epoch` + `--spend-cap-usd`, planning
  rate $1,50/3600 s) đặt theo ngân sách còn lại của từng đợt deploy.
- Quy tắc dừng theo chi phí: sau mỗi sweep, nếu $/ô quan sát × số ô còn lại
  dự báo vượt trần → dừng sau ô hiện tại, dừng app, báo cáo phần đã xong.

## 6. Biểu đồ (chỉ đạo bổ sung 19:51 — đa dạng kiểu bài báo)

Mọi hình: matplotlib serif, palette muted, PNG 300 dpi + PDF, sinh **chỉ**
từ CSV đã lưu trong `charts_data/` (mỗi hình truy vết được về file số liệu);
RESULTS.md trích mỗi hình kèm chú thích một dòng. Bộ hình tối thiểu:

1. **Đường (line):** đường cong loss huấn luyện xfer2 (SFT + DPO, trục phụ
   LR) chồng clean + xfer từ CSV đã lưu; Pass@1 qua các lần lặp theo
   harness × arm (đường ổn định lặp 1 vs lặp 2, điểm tham chiếu vòng 3b
   cho xfer khi so sánh được).
2. **Nhiệt (heatmap):** kết quả từng bài đánh giá (30 bài × harness × arm
   {base, xfer, xfer2}, gộp 2 lần lặp); sản lượng thu trace vòng 3 từng
   bài × harness/arm-phương pháp.
3. **Cột có CI:** Pass@1 và tỉ lệ text-only theo harness × arm (gộp 2 lần
   lặp, Wilson 95% CI, điểm từng lần lặp chồng lên nếu đọc được).
4. **So sánh cặp:** thắng/thua/hòa từng bài xfer2-vs-xfer và xfer2-vs-base
   (dumbbell hoặc cột thắng/thua chồng theo harness).
5. **Sản lượng thu:** số SFT/DPO mới theo harness × arm-phương pháp của
   vòng 3 + tích lũy so với 13 của vòng 3b (kèm vạch cổng ≥ 10 mới).

## 7. An toàn và ranh giới

- Trước mỗi deploy: `modal app list` = 0 task; không dừng app của người
  khác. Cuối đợt: dừng app + xác minh 0 task/0 container.
- Không sửa slide/báo cáo/script/Canva/Drive/GitHub; không commit/push ở
  đâu; upstream git status ghi trước mỗi sweep (driver tự ghi).
- Không đụng `helix-lora-xfer`, `helix-lora-clean`, adapter vòng 2
  (`helix-lora`/`helix-lora-final`), `helix-lora-realtool`; thư mục bằng
  chứng các vòng trước chỉ đọc (chỉ copy dữ liệu đầu vào ra).
- Token Modal lỗi auth → dừng GPU, báo cáo (Triệu cấp lại trong trình duyệt).

## 8. Deliverables (thư mục này)

`ADDENDUM.md` (file này), `DESIGN.md` (copy), `RUN_REGISTRY.md`,
`RUN_LOG.md`, `RESULTS.md` (tiếng Việt: phán quyết theo cổng/tiêu chí, chi
phí + kiểm tra billed $0,00, điểm đạt được VÀ điểm chưa đạt nói dễ hiểu,
chú thích một dòng/hình), `summary.json`, `summary.md`, `data-xfer-new3/`,
`data-xfer2/` (+ manifest/provenance), `training_runs/<run_id>/`,
`runs/collect3a|collect3b-s1|collect3b-s2|collect3c-s1|collect3c-s2/`,
`runs/eval-r1/`, `runs/eval-r2/` (output thô từng ô + thư mục `.attemptN`
của lượt INFRA), `billing_*.json`, log từng sweep, `REPLACEMENTS.log`,
`charts_data/*.csv`, `charts/fig*` (PNG 300 dpi + PDF), script đã vá kèm
diff (`run_driver_r3c.py`, `01_modal_vllm_rebuild_C_sample3c.py`,
`01_modal_vllm_rebuild_C_xfer2.py`, `extract_data_xfer_r3.py`,
`build_data_xfer2.py`, `train_lora_xfer2.py`, `verify_scoring_r3c.py`,
`analyze_round3c.py`, `make_charts_round3c.py`).
