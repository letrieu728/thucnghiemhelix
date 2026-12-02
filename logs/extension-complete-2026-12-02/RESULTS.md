# HELIX — Hoàn thiện phần mở rộng: kết quả Phase 1 + Phase 2 (2026-12-02)

Báo cáo này thực thi đúng kế hoạch đã đăng ký trước trong `DESIGN.md`
(viết trước khi chạy GPU). Mọi con số dưới đây được tính lại độc lập từ
output thô (`result.json` của từng lượt chạy) bằng `analyze.py`, không lấy
từ file tóm tắt có sẵn. Adapter `helix-lora-clean` **không** được huấn
luyện lại; không có vòng huấn luyện mới nào.

## 1. Kế hoạch vs đã thực thi

| Hạng mục | Kế hoạch (DESIGN.md) | Đã thực thi |
|---|---|---|
| Phase 1 | clean vs base, opencode + hermes-agent, 30 bài held3+held4 (120 lượt) | Đủ 120 lượt, 0 ô INFRA còn lại (3 ô INFRA đã chạy lại 1 lần, đều có điểm) |
| Phase 2 | clean vs base, 16 fixture v6, pi-mono (32 ô) | Đủ 32 ô, 0 INFRA |
| Phase 2b (tùy chọn) | held2 15 bài, pi-mono, chỉ khi chênh lệch chi phí < $3 | Đã chạy (chênh lệch lúc đó +$1,31): 30 lượt, 0 ô INFRA còn lại (2 ô chạy lại đều PASS) |
| Ngân sách | trần cứng $8 metered; billed phải = $0,00 | **+$1,98 metered; billed $0,00 ở mọi điểm kiểm tra** |
| Kiểm chứng | `verify_scoring.py` phải cho 0 mismatch | 209 ô kiểm tra, **0 mismatch**; chấm lại độc lập 32 bài v6: **0 mismatch** |
| Biểu đồ | matplotlib, PNG 300 dpi + PDF, từ file dữ liệu đã lưu | 4 hình trong `charts/`, dữ liệu trong `charts_data/` |

Tổng cộng: **182 ô có điểm + 5 lượt INFRA đã lưu trữ** (187 `result.json`),
app Modal đã dừng và xác minh 0 task/0 container.

## 2. Phase 1 — clean có chuyển sang harness khác không? (30 bài held3+held4, MỚI)

| Harness | Arm | Pass@1 | Text-only | McNemar (clean vs base) |
|---|---|---|---|---|
| opencode | base | 0/30 (0,0%; CI 0,0–11,4) | 30/30 | p = 0,5000 (clean thắng riêng 2, base thắng riêng 0) |
| opencode | clean | **2/30 (6,7%; CI 1,8–21,3)** | 28/30 | |
| hermes-agent | base | **10/30 (33,3%; CI 19,2–51,2)** | 13/30 | p = 0,5488 (clean thắng riêng 4, base thắng riêng 7) |
| hermes-agent | clean | 7/30 (23,3%; CI 11,8–40,9) | 16/30 | |

Kiểm định theo quy tắc đã đăng ký (§3):

- **H1a** (text-only của clean ≤ base): opencode ĐẠT (28 ≤ 30);
  hermes-agent **KHÔNG ĐẠT** (16 > 13).
- **H1b** (Pass@1 của clean ≥ base): opencode ĐẠT (2 ≥ 0);
  hermes-agent **KHÔNG ĐẠT** (7 < 10).
- **Phán quyết: hành vi dùng tool của clean không chuyển sạch sang
  hermes-agent.** Trên opencode, clean đạt cả hai tiêu chí nhưng ở mức
  sàn: base không dùng tool ở cả 30/30 bài, clean chỉ dùng tool ở 2/30
  bài — và cả 2 bài đó đều PASS. Cả hai so sánh đều không có ý nghĩa
  thống kê (p = 0,50 và p = 0,55; n = 30, 1 lượt/ô), nên kết luận đúng
  mức là "chưa thấy bằng chứng chuyển giao trên hermes-agent", không phải
  "clean kém hơn base một cách chắc chắn".

![Hình 1 — Pass@1 theo harness](charts/fig1_pass1_by_harness.png)

![Hình 4 — Kết quả từng bài Phase 1](charts/fig4_phase1_paired_per_task.png)

## 3. Phase 2 — tập v6 (16 fixture, pi-mono)

> **Lưu ý bắt buộc (§4): fixture v6 là nội dung do NHÓM TỰ TÁI TẠO, chấm
> bằng PUBLIC TEST ONLY; đây không phải benchmark của tác giả. Loại bài
> khác held3/held4 nên chỉ mô tả song song, không thống kê chéo tập,
> không gộp số.**

| Arm | Pass@1 | Tham gia (đọc/sửa/chạy test) | Có dùng tool | Text-only |
|---|---|---|---|---|
| base | 0/16 | 4/16 | 4/16 | 12/16 |
| clean | 0/16 | 4/16 | 4/16 | 12/16 |

Chênh lệch tham gia (clean − base) = **0/16**; McNemar p = 1,0000
(clean tham gia riêng 4 fixture, base tham gia riêng 4 fixture — hai arm
tham gia ở các fixture khác nhau nhưng tổng bằng nhau).

**Phán quyết (§4): không thấy khác biệt tham gia rõ trên v6.** Cả hai arm
đều ở mức sàn Pass@1 0/16 như đã dự báo trước khi chạy (base ở bước 5
cũng 0/16), nên tập này ở quy mô hiện tại không phân biệt được hai arm.

![Hình 3 — Tham gia theo từng fixture v6](charts/fig3_phase2_v6_per_fixture.png)

## 4. Phase 2b — held2 (15 bài, pi-mono, chỉ mô tả)

> held2 là tập đã định hình thiết kế bản sửa (adaptation caveat) — chỉ
> mô tả, không dùng cho khẳng định tổng quát hóa (§5).

base 9/15 (60,0%; CI 35,7–80,2) vs clean 10/15 (66,7%; CI 41,7–84,8);
McNemar p = 1,0000 (clean thắng riêng 3, base thắng riêng 2); text-only:
base 2/15, clean 0/15. Không phát hiện khác biệt ở quy mô này.

## 5. Bối cảnh lịch sử (pi-mono, held3+held4, 3 lần chạy gộp)

Tính lại từ output thô của cả 3 lần chạy (O2 + O1 + R3): base **65/90**
(72,2%), text-only 10/90; clean **77/89** (86,5%), text-only **0/89** —
khớp tuyệt đối với `r3_3run_summary.json` đã ghi; McNemar từng lần chạy
tính lại: 0,4531 / 0,0625 / 0,0625 (khớp số đã ghi). Ba lần chạy dùng
chung 30 bài nên số gộp không phải mẫu độc lập; không khẳng định p < 0,05
từ số gộp (§6).

![Hình 2 — Tỉ lệ text-only theo harness/tập](charts/fig2_textonly_by_harness_set.png)

## 6. Chi phí

| Điểm kiểm tra | Metered (tháng 12) | Billed | Chênh lệch |
|---|---|---|---|
| Trước khi chạy | $0,0514 | $0,00 | — |
| Sau opencode | $0,3814 | $0,00 | +$0,33 |
| Sau hermes | $1,1614 | $0,00 | +$1,11 |
| Sau Phase 2 | $1,3614 | $0,00 | +$1,31 |
| Sau Phase 2b | $1,9514 | $0,00 | +$1,90 |
| Sau khi dừng app + đọc trễ | $2,0314 | $0,00 | **+$1,98** |

Nằm trong ước tính $2,0–2,8 đã đăng ký và dưới trần cứng $8. Toàn bộ
được bù bằng credit tháng 12 ($30 Starter, làm mới hàng tháng); **billed
$0,00 ở mọi điểm kiểm tra** — không trừ tiền thẻ.

## 7. Điểm đạt được

- Ma trận bằng chứng của phần mở rộng nay đầy đủ theo đúng đăng ký:
  clean được đo trên cả 3 harness với cùng 30 bài chưa từng thấy
  (trước đây chỉ có pi-mono), trên tập duy nhất clean chưa từng chạm
  (v6), và lặp lại trên held2 — 182 ô có điểm, không còn ô INFRA nào
  chưa xử lý.
- Trên opencode, clean là arm duy nhất từng dùng tool và PASS (2/30,
  cả hai đều dùng tool) trong khi base text-only 30/30 — hành vi dùng
  tool có xuất hiện ngoài pi-mono, dù hiếm.
- Mọi số lịch sử được tái lập độc lập khớp tuyệt đối (65/90, 77/89;
  0 mismatch khi chấm lại 209 ô + 32 bài v6) — chuỗi bằng chứng cũ
  không bị suy yếu bởi đợt chạy này.
- Chi phí +$1,98, billed $0,00; không huấn luyện lại, không vòng mới,
  adapter vòng 2 vẫn là bản chính thức.

## 8. Điểm chưa đạt / giới hạn (nói thẳng)

- **hermes-agent là kết quả âm tính cho khẳng định chuyển giao:** clean
  thua base ở cả hai chỉ số (Pass 7 vs 10; text-only 16 vs 13). Không
  có ý nghĩa thống kê (p = 0,55; n = 30; 1 lượt/ô) nhưng chiều hướng
  ngược với pi-mono, nên không thể nói hành vi của clean chuyển sang
  mọi harness.
- **v6 không phân biệt được hai arm:** Pass 0/16 cả hai, tham gia bằng
  nhau 4/16. Tập này chỉ cho thấy cả hai arm đều gần như không tham gia
  vào bài sửa lỗi kiểu này với prompt gốc.
- **opencode ở mức sàn:** base 0/30 nên so sánh gần như không có độ
  phân giải; "đạt H1a/H1b" ở đây là đạt trong điều kiện sàn, không phải
  bằng chứng mạnh.
- Mỗi ô mới chỉ chạy 1 lượt (không lặp lại trên opencode/hermes/v6/held2)
  nên chưa biết độ dao động giữa các lần chạy trên các harness này;
  trên pi-mono, các lần lặp dao động ±2 bài.
- Phase 2b (held2) mang adaptation caveat và p = 1,0 — không đóng góp
  bằng chứng tổng quát hóa.
- Không có kết quả nào trong đợt này đạt ý nghĩa thống kê; bằng chứng
  mạnh nhất của phần mở rộng vẫn là pi-mono gộp 3 lần (77/89 vs 65/90,
  text-only 0/89) với các caveat cũ.

## 9. File bằng chứng

- `DESIGN.md` (đăng ký trước), `RUN_REGISTRY.md`, `RUN_LOG.md`
- `runs/phase1|phase2|phase2b/` — output thô từng lượt (+ 5 thư mục
  `.attempt1` của các lượt INFRA), `REPLACEMENTS.log`
- `summary.json`, `summary.md`, `charts_data/*.csv`, `analyze.py`
- `charts/fig1–fig4` (PNG 300 dpi + PDF), `make_charts.py`
- `billing_*.json` (trước/sau từng phase/sau dừng/đọc trễ),
  `app_list_verified0.log` (0 task), `verify_scoring_phase1_phase2b.log`
- `run_v6_driver_phase2.py` + `run_v6_driver_phase2.diff` (thay đổi duy
  nhất so với driver bước 5: thêm arm clean)
- Log từng sweep: `base_full_*.log`, `clean_full_*.log`, `pilot_v6.log`,
  `full_v6.log`, `*_held2_pi-mono.log`, `rerun_*.log`
