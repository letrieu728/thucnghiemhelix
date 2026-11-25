# RESULTS — R3: Lặp lần 3 so sánh chính clean vs base (trần $1,30)

Ngày chạy: 2026-11-25. Thiết kế đăng ký trước: DESIGN.md trong thư mục này
(Triệu duyệt chạy 2026-11-25). Không train mới, không thêm bài/harness/nhánh.
Adapter trên volume `helix-adapters` giữ nguyên, không động vào.

## 0. Đã chạy gì

- Đợt A — base, 30 bài held3+held4, pi-mono: 30/30 ô, 0 INFRA, driver exit 0.
- Đợt B — clean, 30 bài held3+held4, pi-mono: 30/30 ô, 3 INFRA (đều
  provider 500, `harness_error`, mỗi ô ~325–331 s wall trước khi lỗi).
- Rerun INFRA (tối đa 2, theo DESIGN §5, thứ tự thời gian, không chọn theo
  kết quả — cả 3 ô đều INFRA nên không có gì để chọn):
  1. `held3_009_coin_change` → PASS (20,67 s).
  2. `held3_011_letter_combinations` → PASS (21,14 s).
  - Ô thứ 3, `held4_001_roman_to_integer`, KHÔNG được rerun (đã hết 2 lượt
    cho phép) — đứng INFRA trong kết quả cuối, ghi rõ ở mọi bảng.
- Tổng: **60 lượt sweep + 2 rerun = 62 lượt chạy**, 59 ô đã chấm, 1 ô INFRA.
- `verify_scoring.py`: **checked=59, infra_skipped=1, mismatches=0,
  hash_mismatches=0** (exit 0). Mọi số headline dưới đây tính lại từ
  `runs-r3/pi-mono/*/*/result.json` (compute_stats.py + compute_stats_r3.py),
  không copy từ trí nhớ hay từ các đợt trước.

## 1. Chi phí — dưới trần, billed $0,00 ở mọi checkpoint

| Checkpoint | Metered | Delta từ baseline | Billed | Ghi chú |
|---|---|---|---|---|
| Baseline (trước GPU) | $29,4799 | — | $0,00 | Khớp DESIGN §0 |
| Sau đợt A (base 30) | $29,8299 | +$0,35 | $0,00 | ≤ $0,65 → TIẾP TỤC đợt B |
| Sau đợt B (clean 30) | $30,3099 | +$0,83 | $0,00 | Dưới trần $1,30 |
| Sau 2 rerun | — | +$0,86 | $0,00 | |
| Sau dừng app | — | +$0,91 | $0,00 | |
| Delayed (cuối) | $30,3499 | **+$0,87** | **$0,00** | Metered hạ $0,04 sau khi dừng app do billing lag/điều chỉnh (đã thấy ở O2) |

Không quy tắc dừng nào kích hoạt. App `helix-vllm-engine` đã dừng,
`modal app list` = 1 app stopped, **0 task**.

## 2. Kết quả lượt R3 (30 bài chính, pi-mono)

| model | Pass@1 | Wilson 95% | text-only | INFRA |
|---|---|---|---|---|
| base | 23/30 | [0.5907, 0.8821] | 2/30 | 0 |
| clean | 27/29 ô đã chấm | [0.7804, 0.9809] | 0/29 | 1 |

Tách cohort, lượt R3: base held3 11/15 (text-only 2/15), held4 12/15 (0/15);
clean held3 14/15 (0/15), held4 13/14 ô đã chấm (0/14).
Clean FAIL ở lượt R3: `held3_013_burst_balloons`, `held4_004_rotate_array`.
Base FAIL ở lượt R3 (7 bài): `held3_005_top_k_frequent`,
`held3_006_longest_substring_no_repeat`, `held3_007_container_most_water`,
`held3_013_burst_balloons`, `held4_004_rotate_array`,
`held4_014_candy`, `held4_015_count_smaller`.

McNemar lượt R3 (base vs clean, 29 cặp đã chấm): gains 5, losses 0,
same_pass 22, same_fail 2, **p = 0,0625** (exact, 2 phía). Cặp bị loại:
`held4_001_roman_to_integer` (base PASS, clean INFRA) — không tính là
thắng/thua cho bên nào; chính vì cặp này bị loại nên chênh cặp là +5
trong khi chênh thô là +4 (27−23). Cả hai con số đều được báo cáo, không
giấu cặp bị loại.

### Phán quyết lượt R3 (DESIGN §3)

- **C1 (hành vi): ĐẠT** — text-only clean 0/30 ô (ngưỡng ≤ 1/30). Ô INFRA
  cũng đã gọi 6 tool call nên không phải text-only.
- **C2 (kết quả): ĐẠT** — clean 27/29 ô đã chấm vs base 23/30; chênh thô
  +4, chênh cặp +5.
- Vì clean hơn base ≥ 4 bài ở lượt R3 nên theo DESIGN §3 ghi
  **"thắng sạch ở lượt 3"**, kèm p lượt 3 = 0,0625 — vẫn chưa < 0,05.
- Lượt R3 không đổi chiều: không có reversal.

## 3. Phân tích 3 lượt (O2 + O1 + R3, mô tả)

| model | từng lượt (O2 / O1 / R3) | gộp 3 lượt | Wilson 95% |
|---|---|---|---|
| base | 21/30, 21/30, 23/30 | 65/90 | [0.6220, 0.8042] |
| clean | 24/30, 26/30, 27/29 | 77/89 ô đã chấm | [0.7790, 0.9212] |

- McNemar RIÊNG từng lượt (không gộp p-value): O2 gains 5/losses 2,
  p = 0,4531; O1 gains 5/losses 0, p = 0,0625; R3 gains 5/losses 0
  (29 cặp), p = 0,0625. Cả 3 lượt đều có gains = 5; losses chỉ xuất hiện
  ở lượt O2 (2 bài).
- McNemar gộp KHÁM PHÁ (89 cặp replicate = 30+30+29, không phải 89 bài
  độc lập): gains 15, losses 2, p = 0,0023. **Chỉ dạng khám phá** — không
  dùng làm bằng chứng chính cho p < 0,05, vì 3 lượt là replicate trên
  cùng 30 bài.
- Tỉ lệ ô đồng thuận cả 3 lượt: base **16/30 (0,53)**, clean **25/29
  (0,86)**. Base held3 chỉ đồng thuận 4/15 ô (0,27); base held4 12/15
  (0,80). Clean held3 12/15 (0,80), held4 13/14 (0,93).
- Base drift qua 3 lượt (cùng 30 bài): 21 → 21 → 23; **14/30 ô đổi kết
  quả giữa các lượt**. Clean chỉ đổi 4/29 ô.
- **Đọc lại phán quyết O2: C1+C2 đạt ở cả 3 lượt → "phán quyết O2 ổn
  định qua 3 lượt".**

## 4. Điểm tốt hơn / điểm đạt được

- Lượt 3 là lượt mạnh nhất của clean tới nay: 27/29 (so với 24/30 và
  26/30), 0 losses trong McNemar 2 lượt lặp liên tiếp (O1 và R3 đều 5/0),
  text-only 0 ở cả 3 lượt.
- Clean ổn định hơn base rõ rệt qua 3 lượt (đồng thuận 0,86 so với 0,53);
  hành vi dùng tool của clean không còn là chuyện may rủi từng lượt nữa.
- Cả 2 rerun INFRA đều PASS nhanh (~21 s), chứng tỏ 3 lỗi 500 là lỗi
  provider nhất thời, không phải lỗi của model hay của harness.
- Chi phí cuối +$0,87, dưới trần $1,30 với đệm $0,43; billed $0,00 suốt.

## 5. Điểm chưa đạt / giới hạn (báo cáo nguyên trạng)

- **p từng lượt vẫn chưa < 0,05**: cả O1 và R3 đều dừng ở p = 0,0625
  (gains 5/losses 0). Với n = 30, 5/0 là kết quả tốt nhất có thể mà vẫn
  chưa qua ngưỡng — muốn p < 0,05 từng lượt thì cần gains ≥ 6/losses 0.
  Chỉ số gộp khám phá p = 0,0023 không được dùng để tuyên bố ý nghĩa.
- **1 ô INFRA không giải quyết được**: `held4_001_roman_to_integer`
  (clean) đứng INFRA vì đã hết 2 lượt rerun cho phép. Cặp này là base
  PASS nên việc loại nó khỏi McNemar có lợi cho clean (+5 cặp thay vì
  +4 thô) — đã ghi rõ, không giấu.
- **Base trôi mạnh**: 14/30 ô base đổi kết quả qua 3 lượt, riêng held3
  chỉ đồng thuận 4/15. Mọi so sánh một-lần-chạy với base đều phải đọc
  kèm dải 3 lượt (base 21–23/30), không đọc một số đơn.
- Chỉ pi-mono, chỉ bài hàm LeetCode-style Python assert; không khái quát
  sang harness khác hay kiểu bài khác. Headline fix 28/35 vẫn là số ô
  nhiễm (không phải held-out sạch) — R3 không thay đổi điều đó, R3 chỉ
  làm cho headline sạch (clean trên bài chưa thấy) có dải 3 lượt.

## 6. Deliverables (thư mục này)

DESIGN.md, RUN_LOG.md, RESULTS.md (file này), summary.json, summary.md,
r3_3run_summary.json, r3_3run_summary.md, compute_stats_r3.py,
billing_before / billing_after_A / billing_after_B / billing_after_reruns /
billing_after_stop / billing_delayed (.json),
app_list_before_deploy / app_list_after_stop (.log),
upstream_git_status_before / after, fork_git_status_before / after,
modal_deploy_pi-mono.log, warmup_pi-mono.json, v1_models_pi-mono.json,
base_full_pi-mono.log, clean_full_pi-mono.log,
rerun_infra_pi-mono_clean.log, rerun_infra_pi-mono_clean_2.log,
REPLACEMENTS.log (2 dòng), tasks_r3.txt,
`runs-r3/pi-mono/<model>/<task>/` (60 ô + 2 thư mục `.attempt1` đã lưu).
O2/O1 không động vào (138 và 94 file result.json, đếm lại sau R3 vẫn vậy).
Upstream HEAD b5adffa, clean trước và sau GPU; fork 539 dòng, không đổi.
KHÔNG commit/push ở đâu. KHÔNG sửa slide/Drive/GitHub/Canva.
