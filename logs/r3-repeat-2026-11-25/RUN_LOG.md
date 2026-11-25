# RUN_LOG — R3: Lặp lần 3 so sánh chính clean vs base (trần $1,30)

Múi giờ ghi log: UTC trong file (giờ +07 = UTC+7). Thiết kế đăng ký trước:
DESIGN.md trong thư mục này (Triệu duyệt chạy 2026-11-25 "ok vậy làm di 1.3$").
Trần: **$1,30 metered** từ baseline §0. Không train mới, không thêm bài/harness/nhánh.

## Giai đoạn 0 — Billing baseline + app list + git (trước GPU)

- Billing baseline (billing_before.json, 2026-11-25 11:23 +07): metered
  **$29,47988656**, credits **-$28,33**, billed **$0,00** — khớp DESIGN §0
  ($29,4799 / -$28,33 / $0,00).
- `modal app list` trước deploy: 0 app, 0 task (app_list_before_deploy.log).
- Upstream git clean trước GPU (HEAD b5adffa6065931b4d8833f6576188ce93006217f,
  status trống — upstream_git_status_before.txt).
- Fork (thucnghiemhelix, HEAD bf6fdfc "live re-run 2026-11-12"): 525 ?? + 14 M
  (539 dòng — fork_git_status_before.txt). Trạng thái này khác con số O2 ghi
  (94 D + 2 ??) — thay đổi đã có từ trước R3 (fixture v6 + log tích lũy);
  R3 chỉ ghi lại nguyên trạng, không commit/push, kiểm tra lại sau GPU.

## Giai đoạn 1 — Chuẩn bị file (offline, $0)

- Copy 7 file từ O2-clean-retrain (run_driver.py, tasks.json,
  prompt_template.txt, verify_scoring.py, compute_stats.py,
  01_modal_vllm_rebuild_C_clean.py, warmup.py) sang thư mục này.
  Diff kiểm chứng: cả 7 file byte-identical với bản O2 (sha256 khớp;
  prompt_template 3e100f24…, warmup 892a96b4…, deploy 20b698ca… — khớp
  số O2 RUN_LOG đã ghi).
- Thay đổi DUY NHẤT so với O2 (theo DESIGN §2, mẫu đúng diff O1):
  thư mục đích `runs/` → `runs-r3/` trong run_driver.py, verify_scoring.py,
  compute_stats.py. Không sửa scoring, prompt, test, tham số nào khác.
  py_compile OK cho cả 4 script.
- tasks.json giữ nguyên 45 bài (assert 45 của driver vẫn qua); R3 chỉ lấy
  30 bài held3+held4 (15+15, không bài lcb_* nào) — danh sách trong
  tasks_r3.txt, truyền tường minh qua --tasks.
- compute_stats_r3.py (phân tích gộp 3 lượt, theo DESIGN §3): viết mới từ
  compute_stats_o1.py của O1, đổi nguồn đọc thành O2 runs/ (read-only) +
  O1 runs-repeat/ (read-only) + R3 runs-r3/, phạm vi chỉ 30 bài chính
  held3+held4; McNemar tính RIÊNG từng lượt, McNemar gộp 90 cặp chỉ dạng
  KHÁM PHÁ và ghi rõ "90 cặp replicate, không phải 90 bài độc lập".
  (Sau khi thấy 1 ô INFRA ở lượt R3: paired_mcnemar đổi sang loại cặp
  INFRA như hàm paired() của O2 — không tính thắng/thua; agreement/pooled
  chỉ tính trên ô đã chấm; McNemar gộp sửa thành 89 cặp thực tế
  30+30+29. Các sửa này ghi rõ trong file, không đổi quy tắc phán quyết.)

## Giai đoạn 2 — Deploy + warmup

- Deploy 11:24 +07: `modal deploy 01_modal_vllm_rebuild_C_clean.py`, exit 0
  (2,45 s, image cached). Endpoint giữ nguyên
  https://letrieu728--helix-vllm-engine-vllmserver-serve.us-east.modal.run
  (modal_deploy_pi-mono.log).
- Warmup 63,2 s (7 attempts): /health 200, lora_enabled=true,
  adapters=[helix-lora, helix-lora-realtool, helix-lora-clean],
  shim=true; /v1/models đủ 4 model id (base + 3 LoRA).
  Xem warmup_pi-mono.json, v1_models_pi-mono.json.

## Giai đoạn 3 — Đợt A: base 30 lượt

- Lệnh: `python3 run_driver.py --endpoint $ENDPOINT --product pi-mono
  --model base --tasks <30 id held3+held4>`. Driver exit 0, 30/30
  result.json, 0 INFRA. Thời gian ~11,6 phút.
- Kết quả đợt A (đếm từ result.json): base 23/30 PASS, text-only 2/30.
- Checkpoint billing (billing_after_A.json): metered $29,8299, billed
  $0,00, delta **+$0,35** ≤ $0,65 → TIẾP TỤC đợt B theo DESIGN §5.

## Giai đoạn 4 — Đợt B: clean 30 lượt

- Lệnh tương tự, --model clean. Driver exit 0, 30/30 result.json.
  Thời gian ~27,2 phút (3 ô INFRA, mỗi ô ~325–331 s wall trước khi lỗi).
- Kết quả sweep đợt B (trước rerun): clean 25/30 PASS, 2 FAIL, 3 INFRA.
  Cả 3 INFRA đều `harness_error`, finish `provider_error`, lỗi
  "Provider openai-compatible request failed (500 Internal Server Error)"
  từ vLLM server — cùng nguyên nhân như 3 INFRA của O2.
  Các ô: held3_009_coin_change (330,92 s), held3_011_letter_combinations
  (324,38 s), held4_001_roman_to_integer (330,26 s).
- Checkpoint billing (billing_after_B.json): metered $30,3099, billed
  $0,00, delta **+$0,83** — dưới trần $1,30, còn đệm $0,47.

## Giai đoạn 5 — Rerun INFRA (tối đa 2, DESIGN §5)

- Rerun 1: held3_009_coin_change --rerun (lý do: provider 500
  harness_error — INFRA rerun 1 of max 2). → PASS sau 20,67 s.
  Billing sau rerun 1: delta +$0,83 (lag), billed $0,00.
- Rerun 2: held3_011_letter_combinations --rerun (lý do tương tự —
  INFRA rerun 2 of max 2). → PASS sau 21,14 s.
- Cả 2 rerun đều PASS nhanh → lỗi 500 là nhất thời, không phải lỗi
  model/harness. REPLACEMENTS.log ghi đủ 2 dòng (driver tự ghi khi
  archive .attempt1).
- Ô thứ 3 (held4_001_roman_to_integer) KHÔNG rerun — đã hết 2 lượt cho
  phép; đứng INFRA trong kết quả cuối.
- Kết quả cuối đợt B: clean 27/29 ô đã chấm PASS, 2 FAIL
  (held3_013_burst_balloons, held4_004_rotate_array), 1 INFRA.
- Billing sau rerun (billing_after_reruns.json): delta +$0,86, billed $0,00.

## Giai đoạn 6 — Dừng app + kiểm chứng + phân tích + git sau GPU

- Dừng app: `modal app stop --yes helix-vllm-engine`, exit 0.
  `modal app list` sau dừng: 1 app stopped, **0 task**
  (app_list_after_stop.log). Endpoint sau dừng trả lỗi như kỳ vọng.
- Billing sau dừng (billing_after_stop.json): delta +$0,91, billed $0,00.
  Billing delayed (billing_delayed.json): metered $30,3499, delta
  **+$0,87 cuối cùng**, billed $0,00 — dưới trần $1,30, đệm $0,43.
  Metered hạ $0,04 sau khi dừng app (lag/điều chỉnh, đã thấy ở O2).
- verify_scoring.py: **checked=59, infra_skipped=1, mismatches=0,
  hash_mismatches=0** (exit 0).
- compute_stats.py → summary.json + summary.md (bản summary.md viết lại
  cho phạm vi R3 30 bài — bản máy sinh mang tiêu đề O2 và cột /45 gây
  hiểu lầm; mọi số giữ nguyên từ summary.json).
- compute_stats_r3.py → r3_3run_summary.json + r3_3run_summary.md.
  Số liệu đầy đủ ở RESULTS.md.
- Upstream git clean sau GPU (HEAD b5adffa, status trống);
  fork không đổi (539 dòng trước = 539 dòng sau, diff trống).
  O2/O1 không động vào (138 và 94 file result.json, đếm lại sau R3
  vẫn vậy). KHÔNG commit/push ở đâu. KHÔNG động deck/báo cáo/Drive/
  GitHub/Canva.

## Tổng chi phí R3 (theo lần đọc delayed)

| Hạng mục | Metered |
|---|---|
| Deploy + warmup + đợt A base 30 | +$0,35 |
| Đợt B clean 30 (+ 3 ô INFRA dài) | +$0,48 |
| 2 rerun INFRA | +$0,03 |
| Billing lag/điều chỉnh sau dừng app (ròng) | +$0,01 (qua các lần đọc +$0,91 sau dừng rồi +$0,87 delayed) |
| **Tổng R3** | **+$0,87** |
| Billed | **$0,00** (mọi checkpoint) |

