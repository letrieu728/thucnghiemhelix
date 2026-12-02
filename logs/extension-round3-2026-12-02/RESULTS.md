# HELIX — Mở rộng vòng 3: hai đường hoàn thiện (2026-12-02)

Báo cáo này thực thi đúng kế hoạch đã đăng ký trước trong `DESIGN.md`
(thư mục `../extension-round3-prep-2026-12-02/`, viết trước khi chạy GPU;
Triệu duyệt thực thi 02/12/2026 14:10 +07). Mọi con số dưới đây được tính
lại độc lập từ output thô (`result.json` của từng lượt chạy) bằng
`analyze_round3.py`, không lấy từ file tóm tắt có sẵn. Adapter
`helix-lora-clean` **không** được huấn luyện lại; adapter vòng 2 vẫn là
bản chính thức.

## 1. Kế hoạch vs đã thực thi

| Hạng mục | Kế hoạch (DESIGN.md) | Đã thực thi |
|---|---|---|
| Đường A | Đúng 2 lần lặp mới (R4, R5) clean vs base, pi-mono, 30 bài held3+held4 (120 ô); báo cáo đủ 5 lần, không chọn lọc | Đủ 120 ô, 0 ô INFRA còn lại (10 ô INFRA đã chạy lại 1 lần, đều có điểm) |
| Đường B — thu trace | 20 bài lcb × opencode+hermes-agent × base+clean (80 ô) | Đủ 80 ô, 0 ô INFRA còn lại (1 ô chạy lại) |
| Đường B — cổng sản lượng | ≥ 6 SFT mới từ opencode+hermes thì mới train; < 6 thì DỪNG trước train | **4 SFT mới → DỪNG trước train** (đúng quy tắc đã đăng ký) |
| Đường B — train + đánh giá | Train `helix-lora-xfer` 1 lần; đánh giá 270 ô | **Không chạy** (cổng không đạt) |
| Ngân sách | trần cứng $8 metered cả hai đường; billed phải = $0,00 | **+$2,83 metered; billed $0,00 ở mọi điểm kiểm tra** |
| Kiểm chứng | `verify_scoring.py` phải cho 0 mismatch | 200 ô kiểm tra, **0 mismatch** |
| Biểu đồ | matplotlib, PNG 300 dpi + PDF, từ file dữ liệu đã lưu; thêm biểu đồ huấn luyện (đường cong loss + heatmap) theo chỉ đạo 14:11 | 7 hình trong `charts/`, dữ liệu trong `charts_data/` (xem §4) |

Tổng cộng: **200 ô có điểm + 11 lượt INFRA đã lưu trữ** (211
`result.json`), app Modal đã dừng và xác minh 0 task/0 container.

## 2. Đường A — hành vi của clean trên pi-mono có lặp lại được không? (5 lần lặp)

| Lần chạy | Base Pass@1 | Clean Pass@1 | Base text-only | Clean text-only | McNemar (clean vs base) |
|---|---|---|---|---|---|
| O2 (20/11) | 21/30 (70,0%; CI 52,1–83,3) | 24/30 (80,0%; CI 62,7–90,5) | 4/30 | 0/30 | p = 0,4531 (clean thắng riêng 5, base thắng riêng 2) |
| O1 (20/11) | 21/30 (70,0%; CI 52,1–83,3) | 26/30 (86,7%; CI 70,3–94,7) | 4/30 | 0/30 | p = 0,0625 (5–0) |
| R3 (25/11) | 23/30 (76,7%; CI 59,1–88,2) | 27/29 (93,1%; CI 78,0–98,1) | 2/30 | 0/29 | p = 0,0625 (5–0) |
| **R4 (02/12, MỚI)** | 25/30 (83,3%; CI 66,4–92,7) | 26/30 (86,7%; CI 70,3–94,7) | 1/30 | 0/30 | p = 1,0000 (4–3) |
| **R5 (02/12, MỚI)** | 22/30 (73,3%; CI 55,6–85,8) | 25/30 (83,3%; CI 66,4–92,7) | 2/30 | 0/30 | p = 0,3750 (4–1) |

Kiểm định theo tiêu chí đã đăng ký (DESIGN A3):

- **Chiều chênh lệch nhất quán:** clean ≥ base ở **5/5 lần** (tiêu chí
  yêu cầu ≥ 4/5) — ĐẠT.
- **Text-only của clean ở R4/R5:** 0/30 và 0/30 (tiêu chí ≤ 1/30) — ĐẠT.
- **Phán quyết: hành vi dùng tool của clean trên pi-mono lặp lại được.**
- Không lần lặp đơn lẻ nào đạt p < 0,05 (gần nhất 0,0625 ở O1 và R3;
  hai lần mới R4 p = 1,0 và R5 p = 0,375) — đúng như tiền lệ, không có
  khẳng định ý nghĩa thống kê ở từng lần chạy; nếu có một lần đạt
  p < 0,05 thì cũng phải ghi là 1 trong 5 lần kiểm định (multiplicity).
- Số gộp 5 lần (chỉ mô tả, cùng 30 bài dùng lại nên không phải mẫu độc
  lập): base **112/150** (74,7%), text-only 13/150; clean **128/149**
  (85,9%), text-only **0/149**. Ba lần cũ tính lại từ output thô khớp
  tuyệt đối với số đã ghi (65/90, 77/89).

![Hình 1 — Pass@1 theo 5 lần lặp](charts/fig1_pimono_5repeats_pass1.png)
*Hình 1: Pass@1 của base và clean trên pi-mono qua 5 lần lặp (CI 95% Wilson) — clean cao hơn hoặc bằng base ở cả 5 lần.*

![Hình 2 — Tỉ lệ text-only theo 5 lần lặp](charts/fig2_pimono_5repeats_textonly.png)
*Hình 2: Tỉ lệ text-only (0 tool call) qua 5 lần lặp — clean luôn 0, base 1–4/30.*

![Hình 4 — Heatmap từng bài pi-mono](charts/fig4_heatmap_pimono_per_task.png)
*Hình 4: Heatmap kết quả từng bài (30 bài × 5 lần lặp × 2 arm) — một số bài (vd h3_013, h4_004) cả hai arm đều FAIL ở hầu hết các lần.*

![Hình 7 — Thắng/thua từng bài R4/R5](charts/fig7_paired_R4R5_winloss.png)
*Hình 7: Kết quả cặp từng bài ở hai lần lặp mới R4/R5 kèm số tool call của từng arm.*

## 3. Đường B — adapter đa harness: DỪNG ở cổng sản lượng

Thu trace harness thật trên 20 bài train (lcb) — chỉ bài train, không
chạm bài đánh giá:

| Harness | Arm | Pass@1 | Text-only | PASS có dùng tool (nguồn SFT) |
|---|---|---|---|---|
| opencode | base | 0/20 | 20/20 | 0 |
| opencode | clean | 0/20 | 18/20 | 0 |
| hermes-agent | base | 0/20 | 15/20 | 0 |
| hermes-agent | clean | 4/20 (20,0%; CI 8,1–41,6) | 14/20 | **4** |

Trích xuất bằng `extract_data_xfer.py` (đúng quy tắc bản sửa realtool:
SFT = PASS + ≥1 tool call; DPO = cùng bài + cùng harness, chosen PASS có
tool, rejected FAIL 0 tool; định dạng Hermes `<tool_call>`, bỏ
tool_result, chuẩn hóa đường dẫn; kiểm tra shim-parse từng mẫu): thu
được **4 SFT mới** (toàn bộ từ hermes-agent/clean) + **2 DPO mới**.

**Phán quyết (DESIGN B3): 4 < 6 → DỪNG Đường B trước train.** Không hạ
ngưỡng, không bổ sung dữ liệu từ bài đánh giá. `helix-lora-xfer` không
được huấn luyện và 270 ô đánh giá không chạy. Đây là kết quả đã đăng ký
trước, không phải lỗi quy trình: nút thắt nằm ở phía harness — trên bài
train, opencode không cho PASS nào ở cả hai arm (0/40), hermes-agent/base
cũng 0/20; chỉ hermes-agent/clean cho trace PASS dùng được (4/20), không
đủ để train một adapter đa harness có ý nghĩa.

![Hình 3 — Thu trace theo harness](charts/fig3_collect_by_harness.png)
*Hình 3: Pass@1 và tỉ lệ text-only khi thu trace trên 20 bài train (lcb) — đây là thu dữ liệu train, không phải đánh giá.*

![Hình 5 — Heatmap thu trace từng bài](charts/fig5_heatmap_collect_per_task.png)
*Hình 5: Heatmap kết quả thu trace từng bài lcb theo harness × arm — chỉ 4 ô PASS+tools (hermes-agent/clean) là nguồn SFT mới.*

## 4. Biểu đồ huấn luyện

Theo chỉ đạo bổ sung (02/12 14:11): số liệu huấn luyện theo từng step
(loss, learning rate, grad norm) được lưu thành file dữ liệu
(`charts_data/training_loss_clean.csv`, xuất từ `loss_history.json` đã
lưu của lần train clean 20/11/2026) và vẽ thành biểu đồ đường cong loss
kiểu bài báo.

![Hình 6 — Đường cong loss của clean](charts/fig6_training_loss_clean.png)
*Hình 6: Đường cong loss huấn luyện của `helix-lora-clean` (SFT 9 step: 1,25 → 0,63; DPO 3 step) với lịch learning rate ở trục phụ — `helix-lora-xfer` không được huấn luyện (cổng sản lượng không đạt) nên không có đường cong loss của xfer để chồng lên.*

Nói thẳng: vì Đường B dừng ở cổng sản lượng, **không tồn tại số liệu
huấn luyện nào của `helix-lora-xfer`** trong đợt này — không có loss
theo step, không có eval loss, không có đường cong để so sánh clean vs
xfer. Hình 6 chỉ trình bày số liệu huấn luyện đã lưu của adapter clean
hiện hữu.

## 5. Chi phí

| Điểm kiểm tra | Metered (tháng 12) | Billed | Chênh lệch so với baseline |
|---|---|---|---|
| Trước khi chạy (baseline) | $1,9714 | $0,00 | — |
| Sau R4 | $2,9414 | $0,00 | +$0,97 |
| Sau Đường A (R4+R5) | $4,2328 | $0,00 | +$2,26 |
| Sau thu trace Đường B | $4,7628 | $0,00 | +$2,79 |
| Sau dừng app + đọc trễ | $4,8028 | $0,00 | **+$2,83** |

Dưới trần cứng $8 đã đăng ký cho cả hai đường (phần train + đánh giá
270 ô của Đường B không chạy nên tiết kiệm ~$3,1 so với ước tính).
**Billed $0,00 ở mọi điểm kiểm tra** — toàn bộ được bù bằng credit tháng
12, không trừ tiền thẻ.

## 6. Điểm đạt được

- **Đường A hoàn thành đúng đăng ký và đạt tiêu chí A3:** clean ≥ base
  ở 5/5 lần lặp pi-mono, text-only của clean = 0/30 ở cả hai lần mới
  R4/R5 (và 0/149 gộp 5 lần). Hành vi dùng tool của clean trên pi-mono
  nay có bằng chứng lặp lại qua 5 lần chạy độc lập thay vì 3.
- Mọi số lịch sử được tái lập độc lập khớp tuyệt đối (65/90, 77/89;
  0 mismatch khi chấm lại 200 ô) — chuỗi bằng chứng cũ không bị suy yếu.
- **Đường B cho một phát hiện rõ ràng về nút thắt phía harness:** trên
  bài train, opencode không sinh được trace PASS nào từ cả base lẫn
  clean (0/40), hermes-agent/base cũng 0/20 — muốn train adapter đa
  harness từ trace thật thì trước hết phải giải quyết việc harness
  không cho model PASS trên bài train, chứ không phải thiếu dữ liệu
  đánh giá. Quy tắc dừng đã đăng ký được tôn trọng nguyên vẹn (không hạ
  ngưỡng, không dùng bài đánh giá để bù dữ liệu).
- Chi phí +$2,83, billed $0,00, dưới trần $8; không train lại clean,
  không đụng adapter vòng 2, không sửa slide/báo cáo/GitHub.

## 7. Điểm chưa đạt / giới hạn (nói thẳng)

- **Đường B không tạo được adapter mới:** cổng sản lượng không đạt
  (4/6 SFT), nên câu hỏi "adapter đa harness có sửa được điểm yếu
  chuyển giao sang hermes không" vẫn chưa được trả lời. 4 trace SFT
  hermes thu được quá ít để train có ý nghĩa, và theo đăng ký thì
  không được hạ ngưỡng hay mượn dữ liệu từ bài đánh giá.
- **Đường A không cho điểm mới về ý nghĩa thống kê:** cả hai lần lặp
  mới đều không đạt p < 0,05 (R4 p = 1,0; R5 p = 0,375); bằng chứng
  mạnh nhất vẫn là tính nhất quán về chiều (5/5 lần clean ≥ base) và
  text-only 0/149 — mạnh hơn về độ lặp lại, không mạnh hơn về p-value.
  Số gộp 5 lần dùng chung 30 bài nên không phải mẫu độc lập.
- Thu trace chỉ chạy 1 lượt/ô trên opencode/hermes nên sản lượng 4/20
  của hermes/clean có thể dao động giữa các lần thu; tuy vậy khoảng
  cách tới ngưỡng 6 là đủ lớn để kết luận "không đủ" không phụ thuộc
  vào một ô đơn lẻ (kể cả khi cộng thêm ô INFRA đã chạy lại, vẫn 4).
- Không có số liệu huấn luyện của xfer (không train) nên yêu cầu biểu
  đồ loss xfer + chồng clean-vs-xfer không thực hiện được trong đợt
  này; Hình 6 chỉ có đường cong của clean.
- Số headline trên slide không đổi trong đợt này (chỉ đổi khi Triệu
  duyệt riêng); adapter vòng 2 vẫn là bản chính thức.

## 8. File bằng chứng

- `DESIGN.md` (đăng ký trước), `RUN_REGISTRY.md`, `RUN_LOG.md`
- `runs/pathA/R4|R5/`, `runs/pathB/collect/` — output thô từng lượt
  (+ 11 thư mục `.attempt1` của các lượt INFRA), `REPLACEMENTS.log`
- `data-xfer-new/` (4 SFT + 2 DPO đã trích xuất, `manifest_new.json`);
  `data-xfer/` không được tạo vì cổng không đạt
- `summary.json`, `summary.md`, `charts_data/*.csv` (gồm
  `training_loss_clean.csv`), `analyze_round3.py`
- `charts/fig1–fig7` (PNG 300 dpi + PDF), `make_charts_round3.py`
- `billing_*.json` (trước/sau từng giai đoạn/sau dừng/đọc trễ),
  `app_list_verified0.log` (0 task), `verify_scoring_round3.log`
- Script đã vá (diff kèm theo, bản gốc không đụng): `run_driver.py`,
  `verify_scoring.py`, `warmup.py`, `extract_data_xfer.py`; script đã
  chuẩn bị nhưng không chạy: `train_lora_xfer.py`, `build_data_xfer.py`,
  `01_modal_vllm_rebuild_C_xfer.py`
- Log từng sweep: `base_R4/R5_pi-mono.log`, `clean_R4/R5_pi-mono.log`,
  `collect_*.log`, `rerun_*.log`
