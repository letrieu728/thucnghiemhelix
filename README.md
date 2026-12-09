# thucnghiemhelix

Code, cấu hình, patch và dữ liệu máy đọc được của phần thực nghiệm và mở rộng HELIX do nhóm tự chạy. Repo này chỉ giữ phần kĩ thuật để chạy lại và kiểm tra số liệu: không có ảnh, slide, kịch bản thuyết trình, ghi chú văn bản hay lịch trình.

Bản đầy đủ trước khi dọn nằm ở nhánh `archive/truoc-khi-don-2026-12-09`.

## Số liệu cốt lõi

| Hạng mục | Kết quả |
| --- | --- |
| Adapter sạch (pi-mono, gộp 3 lần chạy) | 77/89, so với mô hình gốc 65/90 |
| Adapter đa harness 2 - pi-mono | 51/60 |
| Adapter đa harness 2 - opencode | 31/60 |
| Adapter đa harness 2 - hermes | 35/60 |
| Đa harness 2 so với mô hình gốc | p <= 0.0015 ở opencode và hermes, cả 2 lần lặp |
| Đa harness 2 so với đa harness 1 | opencode p = 0.0059; hermes p = 0.2153 |
| Không dùng tool - opencode (đa harness 2) | 14/60 |
| Tổng lượt chạy harness thật | 3.116 |

Số liệu chi tiết nằm ở các file `summary.json`, `*_summary.json` và `charts_data/*.csv` trong từng thư mục vòng chạy dưới `logs/`, cùng dữ liệu phân tích dưới `closed-loop/data/` và `results/`.

## Cấu trúc còn giữ

```text
.
|-- LICENSE
|-- README.md
|-- closed-loop/            # pipeline chính
|   |-- configs/            # harnesses.json, lora_config.yaml
|   |-- data/               # bài toán, raw_traces (660 trace JSON), processed (SFT/DPO), training_runs
|   |-- notebooks/          # code phân tích vòng 1-2
|   |-- scripts/            # 01 deploy vLLM, 02 chạy đánh giá, 03 trích SFT/DPO, 04 train LoRA
|   |-- tests/              # test pipeline
|   |-- requirements.txt
|   `-- .env.template
|-- logs/                   # code, patch và dữ liệu từng vòng mở rộng
|   |-- extension-complete-2026-12-02/
|   |-- extension-round3-2026-12-02/
|   |-- extension-round3b-2026-12-02/
|   |-- extension-round3c-2026-12-02/
|   |-- improvement-6usd-2026-11-20/   # o1-repeats, o2-clean-retrain, o3-opencode-prompt, o5-v6-probe
|   `-- r3-repeat-2026-11-25/
|-- results/                # code kiểm tra và dữ liệu máy đọc được của các đợt audit/bổ sung
`-- scripts/                # check_fixture_symlinks.py, run-offline.ps1
```

Một file `.md` được giữ lại là `results/2026-11-15-hang2-hang5/JUDGE_PROMPT.md` vì `run_judge.py` đọc trực tiếp file này khi chạy.

## Cách chạy lại

Test offline (không cần GPU):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r closed-loop/requirements.txt
cd closed-loop
python -m unittest discover -s tests
```

Chạy live (cần tài khoản Modal và GPU):

1. Sao `closed-loop/.env.template` thành `.env` và điền endpoint sau khi deploy. Không commit secret hay token.
2. Deploy vLLM bằng `closed-loop/scripts/01_modal_vllm.py`.
3. Thu trace và đánh giá bằng `closed-loop/scripts/02_run_helix_eval.py`.
4. Trích dữ liệu SFT/DPO bằng `closed-loop/scripts/03_extract_pairs.py`.
5. Train LoRA bằng `closed-loop/scripts/04_train_lora.py` với cấu hình ở `closed-loop/configs/lora_config.yaml`.
6. Các vòng mở rộng dùng code, patch (`.diff`) và dữ liệu huấn luyện trong thư mục vòng tương ứng dưới `logs/`; code phân tích của từng vòng là các file `analyze*.py` / `compute_stats*.py` trong cùng thư mục.

## License

MIT, xem `LICENSE`.
