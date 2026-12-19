# Hướng dẫn chạy Thực nghiệm SK²Decompile (Phase 2 — Kaggle Cloud)

> **Phạm vi nghiên cứu (Pre-DR-DAR Framing):** Bộ 2 notebook trong `SK2Decompile-EDA/notebook/` tái lập và đánh giá thăm dò (EDA) mô hình mã nguồn mở **SK²Decompile** (*Tan et al., ICLR 2026*) nhằm xây dựng mốc baseline sạch và bản đồ lỗi cho định hướng thiết kế **DR-DAR** tiếp theo (chưa phải hệ thống DR-DAR).

---

## 1. Cấu trúc 2 Notebook (khớp `plan.md` Phase 2)

Không cần chạy lại notebook thiết lập môi trường (`00_setup_environment_test.ipynb`). Toàn bộ Phase 2 được gộp gọn thành đúng **2 notebook** theo `BINDEOFBENCH/docs/plan.md`:

| Thứ tự | Notebook | Tài nguyên Kaggle | Nhiệm vụ | Thời lượng ước tính |
| :---: | :--- | :---: | :--- | :---: |
| **1** | [`01_sk2decompile_inference.ipynb`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/01_sk2decompile_inference.ipynb) | **`GPU T4 x2`** | **Task 2:** Chạy suy luận 2 pha (`struct-6.7b` → `ident-6.7b`) cho cả **Real-world C** (`880` mẫu) và **HumanEval-C** (`567` mẫu). Mỗi mô hình chỉ nạp **1 lần duy nhất**. | **~2.5 – 3.5 giờ GPU** *(smoke test 10 mẫu: ~10–15 phút)* |
| **2** | [`02_sk2_evaluate_exe_r2i.ipynb`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/02_sk2_evaluate_exe_r2i.ipynb) | **`None (CPU)`** | **Task 3:** Đo `Re-compilation`, `Re-executability`, `Edit Similarity`, **R2I** (so sánh tương đối gồm `ida_baseline`, `sk2_phase1`, `sk2_phase2`), phân loại lỗi 2 pha & bảng đối chiếu bài báo gốc. | **~5 – 8 phút (0h GPU)** |

---

## 2. Dataset đầu vào dùng chung (Attach vào Kaggle)

### Cho `01_sk2decompile_inference.ipynb` (`GPU T4 x2`, `Internet: On`)
Attach 2 dataset có sẵn của bạn ở cột **Input** bên phải Kaggle:
1. `sk2decompile-autodecomp-repos` (chứa `LLM4Decompile/sk2decompile/evaluation/data/humaneval_normsrcpseudo.json`)
2. `llm4binary-subset` (chứa `decompile-eval-subset-1000.jsonl`)

*(Nếu resume từ checkpoint cũ, attach thêm dataset chứa các file `.jsonl` đã lưu và bật `RESUME_FROM_INPUT = True`.)*

### Cho `02_sk2_evaluate_exe_r2i.ipynb` (`CPU None`, `Internet: On`)
1. `sk2decompile-autodecomp-repos` (dùng script `evaluate_r2i.py` và `inf_type.py`)
2. Output từ `01_sk2decompile_inference.ipynb` (lưu thành Kaggle Dataset hoặc chọn **Add Input → Your Notebooks → Output**) chứa:
   - `outputs/sk2_recovered_code_c.jsonl`
   - `outputs/sk2_humaneval_recovered.jsonl`

> `Internet: On` ở notebook `02` chỉ dùng để `git clone https://github.com/e0mh4/R2I.git` (và cài `editdistance`/`ply` nếu thiếu).

---

## 3. Các bước thực thi chi tiết

### Bước 1 — Chạy `01_sk2decompile_inference.ipynb` (GPU `2× T4`)
1. Upload notebook lên Kaggle → **Settings**:
   - **Accelerator:** `GPU T4 x2`
   - **Internet:** `On`
   - **Persistence:** `Files only` (khuyến nghị)
2. **Kiểm tra nhanh (tùy chọn nhưng nên làm lần đầu):**
   - Trong Cell cấu hình (`nb01-config`), đặt `"MAX_SAMPLES": 10` rồi bấm **Run All**.
   - Kiểm tra log in ra ở cuối Cell chạy Phase 1 & Phase 2:
     - `DecodeMethods` ghi rõ phương thức giải mã (không còn ký tự `Ġ`, `Ċ`, `ĉ` trong `CLEAN`).
     - `SamplePreview` của `P2 C` có **khoảng trắng bình thường** (`int func0(float *x, int n)` thay vì `intlonglongfunc0(float*x,intn)`).
3. **Chạy toàn tập:**
   - Đổi `"MAX_SAMPLES": None` (giữ `"BATCH_SIZE": 25`).
   - Bấm **Save Version → Save & Run All (Commit)** để chạy nền an toàn (tự động checkpoint mỗi 25 mẫu vào `/kaggle/working/outputs/*.jsonl`).
4. **Sau khi chạy xong:**
   - Tải/lưu toàn bộ thư mục `/kaggle/working/outputs/` và `/kaggle/working/logs/` thành một Kaggle Dataset (ví dụ `sk2-outputs-v2`), sau đó **Stop Session** ngay để tiết kiệm quota 30h GPU/tuần.

### Bước 2 — Chạy `02_sk2_evaluate_exe_r2i.ipynb` (CPU — 0h GPU)
1. Upload notebook lên Kaggle → **Settings**:
   - **Accelerator:** `None` (CPU)
   - **Internet:** `On`
2. Attach `sk2decompile-autodecomp-repos` và output của Bước 1.
3. Bấm **Run All** (hoặc **Save & Run All**). Cell 3 sẽ tự chạy assert kiểm tra bộ `safe_space_code` không cắt hỏng `int32_t`, `uint64_t`, `internal`, `charset`, `return_val`, `int_count`, `char_buf`.
4. Kiểm tra bảng **OUTPUT CHECKLIST** ở Cell cuối hiện đủ `[OK]` và tải kết quả về.

---

## 4. Các cờ cấu hình chính

### Trong `01_sk2decompile_inference.ipynb` (`CONFIG`)
| Cờ | Mặc định | Ý nghĩa |
| :--- | :---: | :--- |
| `RUN_REALWORLD` | `True` | Chạy suy luận trên `decompile-eval-subset-1000.jsonl` |
| `RUN_HUMANEVAL` | `True` | Chạy suy luận trên `humaneval_normsrcpseudo.json` (chỉ ngôn ngữ `c`) |
| `USE_STRIPPED_HUMANEVAL` | `False` | `True` để chạy bản stripped (`ida_strip_pseudo_norm`) thay vì `ida_pseudo_norm` |
| `RESUME_FROM_INPUT` | `False` | `True` để copy checkpoint `.jsonl` có sẵn từ `/kaggle/input` và chạy tiếp |
| `MAX_SAMPLES` | `None` | Giới hạn số mẫu (vd. `10` để test nhanh); `None` = chạy đủ |
| `BATCH_SIZE` | `25` | Tần suất ghi checkpoint `.jsonl` |
| `MAX_MODEL_LEN` / `MAX_NEW_TOKENS` / `MAX_PROMPT_TOKENS` | `8192` / `2048` / `6000` | Tránh cắt cụt mẫu dài trên `2× T4` |

### Trong `02_sk2_evaluate_exe_r2i.ipynb` (`EVAL_CONFIG`)
| Cờ | Mặc định | Ý nghĩa |
| :--- | :---: | :--- |
| `RUN_REALWORLD` / `RUN_HUMANEVAL` | `True` / `True` | Bật/tắt đánh giá GCC cho từng tập |
| `RUN_R2I_REALWORLD` / `RUN_R2I_HUMANEVAL` | `True` / `True` | Bật/tắt chạy `evaluate_r2i.py` (kèm `ida_baseline`, `sk2_phase1`, `sk2_phase2`) |
| `NUM_WORKERS` | `min(4, cpu_count)` | Số tiến trình song song biên dịch/chạy GCC trên CPU |

---

## 5. Danh sách Output mong đợi (khớp `plan.md`)

- Từ `01_sk2decompile_inference.ipynb`:
  - `/kaggle/working/outputs/sk2_phase1_ir.jsonl`
  - `/kaggle/working/outputs/sk2_humaneval_phase1_ir.jsonl`
  - `/kaggle/working/outputs/sk2_recovered_code_c.jsonl`
  - `/kaggle/working/outputs/sk2_humaneval_recovered.jsonl`
  - `/kaggle/working/logs/sk2_inference_time.log`
- Từ `02_sk2_evaluate_exe_r2i.ipynb`:
  - `/kaggle/working/outputs/sk2_metrics_summary.csv` *(gồm Raw vs Safe vs Type-Stubbed + `r2i_ida`, `r2i_phase1`, `r2i_readability`, `r2i_parse_rate_p2`, `r2i_p2_paper_zerofill`)*
  - `/kaggle/working/logs/sk2_error_classification.json`
  - `/kaggle/working/outputs/sk2_humaneval_metrics.csv`
  - `/kaggle/working/outputs/sk2_humaneval_p1_vs_p2.csv` *(gồm `ida_re_comp`, `ida_re_exec`, Raw vs Safe P1/P2 + R2I)*
  - `/kaggle/working/logs/sk2_humaneval_error_analysis.json`
  - `/kaggle/working/outputs/sk2_phase2_paper_comparison.csv` *(đối chiếu Bảng 1, 2, 4, 5 bài báo ICLR 2026)*
  - `/kaggle/working/outputs/r2i_results/r2i_detail.jsonl`

---

## 6. Xử lý sự cố thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
| :--- | :--- | :--- |
| `RuntimeError: ... bootstrapping phase` ở `vLLM` | Thiếu guard `spawn` | Notebook mới đã đặt `multiprocessing.freeze_support()` trong `run_phase1.py` & `run_phase2.py`; đảm bảo không sửa mất khối `if __name__ == "__main__":`. |
| Phiên Kaggle ngắt giữa chừng | Vượt 9–12h hoặc mất kết nối | Tạo dataset tạm từ `/kaggle/working/outputs/*.jsonl`, attach lại, bật `RESUME_FROM_INPUT = True` rồi chạy tiếp (chỉ xử lý các mẫu còn thiếu). |
| Đầu ra Phase 2 còn dính chữ (`intlonglong...`) | Backend tokenizer của `vLLM` trả text thiếu space | Kiểm tra cột `DecodeMethods` và `SamplePreview` trong `sk2_inference_time.log`; đảm bảo `bytelevel_tokens` được chọn, đồng thời xem ablation `Raw` vs `Safe-Spaced` ở `02`. |
| `r2i_readability` = `0.0` | Chưa có mạng để clone `R2I` hoặc `EVAL_DIR` chưa attach | Bật `Internet: On`, attach `sk2decompile-autodecomp-repos`, rồi chạy lại riêng Cell `nb02-r2i-setup` và `nb02-r2i-run`. |
| Tràn ổ `/kaggle/working` (20 GB) | Cache HuggingFace ghi nhầm thư mục | Không đổi biến `HF_HOME=/kaggle/tmp/hf_cache`; cache Phase 1 chỉ bị xóa sau khi `run_phase1.py` trả `returncode == 0`. |
