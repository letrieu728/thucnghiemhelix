# R3 — Lặp lần 3 so sánh chính clean vs base (pi-mono, 30 bài chính)

Thiết kế đăng ký trước: DESIGN.md trong thư mục này (trần $1,30 metered).
Phạm vi: base vs `helix-lora-clean`, 30 bài held3+held4, pi-mono, 1 lượt/ô.
Số liệu dưới đây tính lại từ `runs-r3/pi-mono/*/​*/result.json` bằng
`compute_stats.py` (bản O2, chỉ đổi thư mục đích sang `runs-r3/`) và
`compute_stats_r3.py` (phân tích gộp 3 lượt). `verify_scoring.py`:
checked=59, infra_skipped=1, mismatches=0, hash_mismatches=0.

**Lưu ý mẫu số:** clean có 1 ô INFRA không chấm được
(`held4_001_roman_to_integer`, provider 500, đã hết 2 lượt rerun cho phép
nên không chạy lại). Mọi tỉ lệ của clean dưới đây tính trên ô đã chấm
(29 ô), không tính ô INFRA là FAIL. Cặp McNemar của lượt R3 vì vậy có
29 cặp, không phải 30 — cặp bị loại là đúng ô này (base PASS, clean INFRA),
ghi rõ để không ai tưởng clean thắng 27–23 trên cùng mẫu số.

## Phán quyết lượt R3 (đăng ký trước, DESIGN §3)

- C1 (hành vi): text-only clean = 0/30 ô (0/29 ô đã chấm; ô INFRA cũng
  đã gọi 6 tool call, không phải text-only) (ngưỡng ≤ 1/30) → ĐẠT
- C2 (kết quả): Pass@1 clean 27/29 ô đã chấm vs base 23/30 (chênh thô +4);
  trên 29 cặp đã chấm: clean 27 vs base 22 (chênh cặp +5) → ĐẠT
- McNemar lượt R3 (29 cặp): gains 5, losses 0, same_pass 22, same_fail 2,
  p = 0,0625 (exact, 2 phía)
- **C1+C2 ĐẠT ở lượt 3 — và clean hơn base ≥ 4 bài nên theo DESIGN §3
  ghi "thắng sạch ở lượt 3" (kèm p lượt 3 = 0,0625, chưa < 0,05).**

## Bảng lượt R3 (2 nhánh × 30 bài)

| model | Pass@1 | Wilson 95% | text-only | INFRA |
|---|---|---|---|---|
| base | 23/30 | [0.5907, 0.8821] | 2/30 | 0 |
| clean | 27/29 ô đã chấm | [0.7804, 0.9809] | 0/29 | 1 (held4_001_roman_to_integer) |

## Tách theo cohort, lượt R3

| model | cohort | Pass@1 | Wilson 95% | text-only |
|---|---|---|---|---|
| base | held3 | 11/15 | [0.4805, 0.8910] | 2/15 |
| base | held4 | 12/15 | [0.5481, 0.9295] | 0/15 |
| clean | held3 | 14/15 | [0.7018, 0.9881] | 0/15 |
| clean | held4 | 13/14 ô đã chấm | [0.6853, 0.9873] | 0/14 |

## Gộp 3 lượt (mô tả, không phải ước lượng độc lập mới)

| model | gộp 3 lượt | Wilson 95% | từng lượt (O2 / O1 / R3) |
|---|---|---|---|
| base | 65/90 | [0.6220, 0.8042] | 21/30, 21/30, 23/30 |
| clean | 77/89 ô đã chấm | [0.7790, 0.9212] | 24/30, 26/30, 27/29 |

- Tỉ lệ ô đồng thuận cả 3 lượt: base 16/30 (0,53), clean 25/29 (0,86).
- McNemar RIÊNG từng lượt (chính, 30 bài): O2 gains 5/losses 2, p = 0,4531;
  O1 gains 5/losses 0, p = 0,0625; R3 gains 5/losses 0 (29 cặp), p = 0,0625.
- McNemar gộp KHÁM PHÁ (89 cặp replicate, không phải 89 bài độc lập):
  gains 15, losses 2, p = 0,0023 — chỉ dạng khám phá, không dùng làm bằng
  chứng chính cho p < 0,05.
- Base drift qua 3 lượt (cùng 30 bài): 21 → 21 → 23; 14/30 ô đổi kết quả
  giữa các lượt. Base held3 chỉ đồng thuận 4/15 ô qua 3 lượt.
- **Đọc lại phán quyết O2: C1+C2 đạt ở cả 3 lượt → "phán quyết O2 ổn định
  qua 3 lượt". Lượt R3 không đổi chiều.**

## Chi phí (metered, billed luôn $0,00)

Baseline $29,4799 → sau đợt A $29,8299 (+$0,35) → sau đợt B $30,3099
(+$0,83) → sau 2 rerun +$0,86 → sau dừng app +$0,91 → delayed
$30,3499 (**+$0,87 cuối cùng, dưới trần $1,30**; metered hạ $0,04 sau
khi dừng app do billing lag/điều chỉnh, đã thấy ở O2).
