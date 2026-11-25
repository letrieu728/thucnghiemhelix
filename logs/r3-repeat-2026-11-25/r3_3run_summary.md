# R3 — Phân tích 3 lượt (O2 + O1 + R3, pi-mono, 30 bài chính)

Phạm vi: base + clean (30 ô × 3 lượt). Held2 không nằm trong phạm vi R3; nhánh realtool không lặp lại.

Tỉ lệ gộp 3 lượt là **tỉ lệ mô tả trên 3 lượt**, không phải một ước lượng độc lập mới. McNemar tính RIÊNG từng lượt, không gộp p-value qua các lượt. McNemar gộp 90 cặp chỉ dạng KHÁM PHÁ (90 cặp replicate, không phải 90 bài độc lập).

## 1. Tỉ lệ ô đồng thuận (cùng PASS/FAIL ở cả 3 lượt)

| model | tổng thể (ô đã chấm cả 3 lượt) | held3 | held4 |
|---|---|---|---|
| base | 16/30 (0.53) | 4/15 (0.27) | 12/15 (0.80) |
| clean | 25/29 (0.86) | 12/15 (0.80) | 13/14 (0.93) |

Ô đổi kết quả giữa các lượt — base (14 ô): held3_002_missing_number (PASS→FAIL→PASS), held3_004_group_anagrams (PASS→FAIL→PASS), held3_005_top_k_frequent (PASS→PASS→FAIL), held3_006_longest_substring_no_repeat (PASS→PASS→FAIL), held3_007_container_most_water (PASS→PASS→FAIL), held3_008_product_except_self (FAIL→PASS→PASS), held3_009_coin_change (FAIL→PASS→PASS), held3_010_house_robber (PASS→FAIL→PASS), held3_011_letter_combinations (FAIL→PASS→PASS), held3_012_min_window_substring (FAIL→PASS→PASS), held3_015_serialize_binary_tree (PASS→FAIL→PASS), held4_009_level_order (FAIL→FAIL→PASS), held4_013_max_path_sum (PASS→FAIL→PASS), held4_015_count_smaller (FAIL→PASS→FAIL)
Ô đổi kết quả giữa các lượt — clean (4 ô): held3_011_letter_combinations (FAIL→PASS→PASS), held3_012_min_window_substring (FAIL→PASS→PASS), held3_015_serialize_binary_tree (FAIL→FAIL→PASS), held4_013_max_path_sum (FAIL→FAIL→PASS)

## 2. Pass@1 gộp 3 lượt (mô tả) + Wilson 95% CI

| model | held3 (k/n ô đã chấm) | held4 (k/n ô đã chấm) | chính 30 bài (k/n ô đã chấm) |
|---|---|---|---|
| base | 31/45 [0.5434, 0.8047] | 34/45 [0.6133, 0.8576] | 65/90 [0.6220, 0.8042] |
| clean | 38/45 [0.7122, 0.9225] | 39/44 [0.7602, 0.9505] | 77/89 [0.7790, 0.9212] |

- base chính 30 bài: lượt O2 21/30, lượt O1 21/30, lượt R3 23/30 (ô INFRA không tính) → gộp 65/90 ô đã chấm.
- clean chính 30 bài: lượt O2 24/30, lượt O1 26/30, lượt R3 27/29 (ô INFRA không tính) → gộp 77/89 ô đã chấm.

## 3. So sánh chính clean vs base, 30 bài chưa thấy — McNemar RIÊNG từng lượt

| lượt | clean | base | chênh | gains | losses | same_pass | same_fail | p (exact, 2 phía) |
|---|---|---|---|---|---|---|---|---|
| O2 | 24/30 | 21/30 | +3 | 5 | 2 | 19 | 4 | 0.4531 |
| O1 | 26/30 | 21/30 | +5 | 5 | 0 | 21 | 4 | 0.0625 |
| R3 | 27/30 | 23/30 | +4 | 5 | 0 | 22 | 2 | 0.0625 |

Lượt R3: 1 cặp bị loại khỏi McNemar vì INFRA: held4_001_roman_to_integer (base PASS, clean INFRA) — cặp này KHÔNG tính là thắng/thua cho bên nào.
McNemar gộp KHÁM PHÁ (89 cặp replicate): gains 15, losses 2, p = 0.0023 — EXPLORATORY ONLY — replicate pairs (30+30+29 paired tasks; one pair excluded for INFRA), NOT independent tasks. Never used as main evidence for p < 0.05.

Text-only (C1) từng lượt, 30 bài chính: clean lượt O2 0/30, clean lượt O1 0/30, clean lượt R3 0/30 (ngưỡng ≤ 1/30); base lượt O2 4/30, base lượt O1 4/30, base lượt R3 2/30.

## 4. Kiểm tra base drift qua 3 lượt (base, cùng 30 bài)

- Base: lượt O2 21/30; lượt O1 21/30; lượt R3 23/30; số ô đổi kết quả giữa các lượt: **14/30**.
- Ô base đổi kết quả: held3_002_missing_number (PASS→FAIL→PASS), held3_004_group_anagrams (PASS→FAIL→PASS), held3_005_top_k_frequent (PASS→PASS→FAIL), held3_006_longest_substring_no_repeat (PASS→PASS→FAIL), held3_007_container_most_water (PASS→PASS→FAIL), held3_008_product_except_self (FAIL→PASS→PASS), held3_009_coin_change (FAIL→PASS→PASS), held3_010_house_robber (PASS→FAIL→PASS), held3_011_letter_combinations (FAIL→PASS→PASS), held3_012_min_window_substring (FAIL→PASS→PASS), held3_015_serialize_binary_tree (PASS→FAIL→PASS), held4_009_level_order (FAIL→FAIL→PASS), held4_013_max_path_sum (PASS→FAIL→PASS), held4_015_count_smaller (FAIL→PASS→FAIL)

## 5. Đọc lại phán quyết O2 dưới ánh sáng 3 lượt

- Lượt O2: C1 ĐẠT (text-only 0/30 ô), C2 ĐẠT (clean 24/30 ô đã chấm vs base 21/30 ô đã chấm, chênh +3).
- Lượt O1: C1 ĐẠT (text-only 0/30 ô), C2 ĐẠT (clean 26/30 ô đã chấm vs base 21/30 ô đã chấm, chênh +5).
- Lượt R3: C1 ĐẠT (text-only 0/30 ô), C2 ĐẠT (clean 27/29 ô đã chấm vs base 23/30 ô đã chấm, chênh +4).
- **phán quyết O2 ổn định qua 3 lượt**
