# DESIGN — R3: Lặp lần 3 so sánh chính clean vs base (trần $1,30)

Ngày viết: 2026-11-25. Thiết kế đăng ký trước (pre-registered) TRƯỚC khi chạy bất kỳ lệnh GPU nào.
Người duyệt: Triệu — duyệt chạy ngày 2026-11-25 ("ok vậy làm di 1.3$").
Trần: **$1,30 metered** từ baseline dưới đây. Không vay ngân sách, không train mới.

## 0. Baseline billing (kiểm tra 2026-11-25 ~11:20 +07, trước GPU)

`modal billing summary --json`: metered **$29,4799**, credits **-$28,33**, billed **$0,00**.
Credit $30 còn lại ~$1,67 theo số 21/11; trần $1,30 để lại đệm ~$0,37 dưới
credit còn lại, và đệm này phải chịu billing lag ±$0,01–0,05 đã thấy ở các đợt trước.
`modal app list`: 0 app/task đang chạy.

## 1. Vấn đề (đã xác minh)

Adapter sạch `helix-lora-clean` (O2, train chỉ từ 20 bài train, 24 SFT + 5 DPO)
trên 30 bài thực sự chưa thấy (held3+held4, pi-mono):
- Lượt O2: clean 24/30 vs base 21/30, McNemar gains 5 / losses 2, p = 0,4531.
- Lượt O1 (lặp): clean 26/30 vs base 21/30, gains 5 / losses 0, p = 0,0625.
- Gộp 2 lượt (mô tả): clean 50/60 vs base 42/60, p = 0,0625 — sát ngưỡng 0,05
  nhưng chưa qua. Text-only clean 0/30 cả hai lượt, base 4/30 gộp.
- Headline fix 28/35 vẫn là số ô nhiễm (train trên đúng 35 bài đánh giá);
  headline sạch chưa đủ mạnh để thay hẳn nó làm headline chính trên deck.

R3 không tạo adapter mới, không tạo khẳng định mới. Nó cho lượt thứ 3 của
đúng so sánh chính này, để headline sạch có dải 3 lượt thay vì 2.

## 2. Phạm vi — đúng 60 lượt, không hơn

- Nhánh (2): base (`Qwen/Qwen2.5-Coder-7B-Instruct`) vs `helix-lora-clean`.
  Không chạy `helix-lora-realtool` (nhánh cũ đã bị cắt ở O1 theo luật billing;
  số của nó trên 30 bài đã có từ bước 4b).
- Bài (30): held3 (15) + held4 (15), pi-mono duy nhất. Không chạy held2
  (so sánh phụ), không chạy opencode/hermes, không viết bài mới.
- Giao thức: đúng O2 §4 / O1 §2 — deployment variant C (proxy+shim),
  driver `run_driver.py` của O2, `prompt_template.txt` byte-identical,
  max-steps 12, timeout 600 s, chấm ngoài bằng test suite, 1 lượt/ô.
- Tổng: **2 nhánh × 30 bài = 60 lượt**.
- Tái dùng: toàn bộ file O2 (run_driver.py, tasks.json 45 bài — chỉ lấy
  30 bài held3+held4, prompt_template.txt, verify_scoring.py,
  compute_stats.py) — copy sang thư mục này, diff-verified trước GPU,
  chỉ thay thư mục đích thành `runs-r3/` (không ghi đè kết quả O2/O1).
  Kết quả O2/O1 là read-only đối với bước này. Adapter trên volume
  `helix-adapters` giữ nguyên, không động vào, không train lại.

## 3. Phân tích — đăng ký trước (không đổi sau khi thấy kết quả)

- Báo cáo riêng từng lượt: Pass@1 + text-only của run3 cho base và clean
  trên 30 bài; McNemar exact 2-phía RIÊNG cho run3 (không gộp p-value
  qua các lượt — các lượt là replicate trên cùng 30 bài, không phải mẫu
  độc lập mới; xem O1 §3).
- Báo cáo mô tả gộp 3 lượt: k/90 cho mỗi nhánh trên 30 bài + Wilson 95% CI;
  tỉ lệ ô đồng thuận (cùng PASS/FAIL ở cả 3 lượt) theo nhánh; base drift
  giữa 3 lượt (O2 vs O1 vs R3 trên cùng 30 bài).
- McNemar gộp 3 lượt (90 cặp) chỉ tính dạng KHÁM PHÁ, ghi rõ "90 cặp
  replicate, không phải 90 bài độc lập" — không dùng nó làm bằng chứng
  chính để tuyên bố p < 0,05.
- Phán quyết (ghi vào RESULTS.md của R3, không sửa RESULTS.md của O2/O1):
  - C1 (hành vi): text-only clean run3 ≤ 1/30 → đạt; ≥ 2/30 → không đạt.
  - C2 (kết quả): clean run3 ≥ base run3 → "không thua base ở lượt 3";
    clean hơn base ≥ 4 bài ở run3 → ghi "thắng sạch ở lượt 3" (kèm p run3).
  - Nếu cả 3 lượt đều clean ≥ base và text-only clean ≤ 1/30 ở cả 3 lượt
    → "phán quyết O2 ổn định qua 3 lượt".
  - Nếu run3 đổi chiều (clean < base, hoặc text-only ≥ 2/30) → "phán quyết
    O2 KHÔNG ổn định — báo cáo cả 3 lượt, không chọn lượt đẹp".
  - Không được chọn lượt đẹp nhất trong 3 lượt để làm headline.

## 4. Chi phí ước tính (tỉ lệ đã đo)

- Deploy + warmup dùng chung: $0,15.
- 60 lượt pi-mono × $0,012/lượt = $0,72 → tổng **$0,87** (tỉ lệ tốt).
- × $0,0176/lượt (tỉ lệ xấu, fix pi-mono) = $1,06 → tổng **$1,21**.
- × $0,0238/lượt (tỉ lệ xấu nhất đã gặp ở O1, do INFRA wall-time) = $1,43
  → tổng **$1,58 — VƯỢT trần $1,30**.
- Vì vậy R3 bắt buộc chạy theo 2 đợt có checkpoint (xem §5), không chạy
  60 lượt một mạch.

## 5. Quy tắc cắt giảm + dừng — đăng ký trước (chỉ theo billing, không theo kết quả)

Thứ tự chạy: đợt A base 30 lượt → checkpoint billing → đợt B clean 30 lượt
→ checkpoint billing → dừng app.
- Sau đợt A: lấy `modal billing summary --json`. Nếu delta metered từ
  baseline (§0) > $0,65 → DỪNG R3 hoàn toàn, báo cáo chỉ đợt A (base lặp
  lần 3, dùng làm kiểm tra drift, không có so sánh). Không chạy đợt B.
- Sau đợt B: nếu delta metered từ baseline > $1,30 → ghi rõ đã vượt trần
  ở checkpoint cuối, dừng app ngay, báo cáo nguyên trạng, không chạy thêm
  ô nào, không rerun để "gỡ" số.
- Tối đa **2 rerun INFRA** cho cả R3 (1 rerun/ô, ghi REPLACEMENTS.log).
  Rerun thứ 3 trở đi: ô đó ghi INFRA, không chạy lại.
- Nếu billed_cost > $0,00 ở BẤT KỲ lần kiểm tra nào → DỪNG toàn bộ GPU
  ngay lập tức, dừng app, xác minh 0 task, báo cáo.
- Nếu auth Modal lỗi → DỪNG GPU ngay, báo cáo, không tự retry vòng lặp
  auth. (Billing kiểm tra 25/11 vẫn chạy được, nên auth hiện tại được
  coi là còn hiệu lực cho tới khi có bằng chứng ngược lại.)

## 6. Quy tắc sàn + an toàn (tuyệt đối, không ngoại lệ)

- Snapshot `modal billing summary --json` TRƯỚC mọi GPU, sau đợt A,
  sau đợt B, sau khi dừng app, và 1 lần delayed (billing có lag).
- Trước khi deploy: `modal app list`; chỉ deploy khi 0 task đang chạy;
  KHÔNG BAO GIỜ dừng app của người khác. Sau GPU cuối: dừng app + tự
  kiểm tra `modal app list` = 0 task (không tin lời subagent).
- Upstream git-clean kiểm tra trước deploy đầu và sau GPU cuối; fork ghi
  trạng thái trước/sau. KHÔNG commit/push ở đâu. KHÔNG sửa slide / Drive /
  GitHub / Canva trong chương trình GPU này (đồng bộ deck là việc $0
  riêng, làm sau, chỉ khi Triệu duyệt).
- Không train, không tune siêu tham số, không thêm bài/harness/nhánh.

## 7. Deliverables (dưới thư mục này)

DESIGN.md (file này), RUN_LOG.md, RESULTS.md, summary.json, summary.md,
billing JSONs (before / after-A / after-B / after-stop / delayed),
app-list logs, git-status snapshots,
`runs-r3/pi-mono/<model>/<task>/` (tối đa 60 ô, tách riêng khỏi runs O2/O1).
