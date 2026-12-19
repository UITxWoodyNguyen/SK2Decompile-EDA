# Báo cáo Thực nghiệm SK²Decompile (Phase 2) — Lần chạy 1

> [!IMPORTANT]
> **Phạm vi nghiên cứu (Pre-DR-DAR Framing):** Báo cáo này ghi nhận kết quả **đánh giá thăm dò (EDA) Lần chạy 1** của framework mã nguồn mở **SK²Decompile** (*Tan et al., ICLR 2026*) trên dữ liệu [`run-result-v1`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1). Mục tiêu là tái lập chuẩn đối chiếu và chẩn đoán điểm nghẽn kỹ thuật làm cơ sở thiết kế **DR-DAR** trong giai đoạn sau; **hệ thống DR-DAR chưa được triển khai hay đánh giá trong lần chạy này**.

---

## 1. Thiết lập & Cấu hình Thực nghiệm (Lần chạy 1)

### 1.1. Hạ tầng & Môi trường thực thi
- **Suy luận (`01_sk2decompile_inference.ipynb`):** Kaggle Cloud **`2× NVIDIA Tesla T4`** (`15,360 MiB / GPU`), `vLLM`, `dtype = float16`, `tensor_parallel_size = 2`, cô lập Phase 1 và Phase 2 qua hai subprocess riêng với `VLLM_WORKER_MULTIPROC_METHOD=spawn` + `multiprocessing.freeze_support()`, lưu cache mô hình tại `/kaggle/tmp/hf_cache` và chỉ xóa sau khi tiến trình con trả `returncode == 0`.
- **Đánh giá (`02_sk2_evaluate_exe_r2i.ipynb`):** Kaggle Cloud **CPU (`None`, `0h GPU`)**, `NUM_WORKERS = 4`, đặt thư mục làm việc `R2I` và file tạm `.c/.h` tại `/kaggle/tmp/evaluation`.

### 1.2. Dữ liệu & Siêu tham số suy luận
| Tham số / Thành phần | Thiết lập Lần chạy 1 | Ghi chú kỹ thuật |
| :--- | :--- | :--- |
| **Tập Real-world C** | `decompile-eval-subset-1000.jsonl` (**`N = 880`**) | Đánh giá `Re-comp`, `Edit Sim`, `R2I` (không kèm unit-test) |
| **Tập HumanEval-C** | `humaneval_normsrcpseudo.json` (**`N = 567`**) | Đánh giá `Re-comp`, `Re-exec` (unit-test `assert`), `Edit Sim`, `R2I` |
| **Trường đầu vào Phase 1** | `ida_pseudo_norm` (`USE_STRIPPED_HUMANEVAL = False`) | Bản mã giả IDA đã chuẩn hóa, chưa strip tên hàm trên HumanEval-C |
| **Mô hình Phase 1 (Struct)** | `LLM4Binary/sk2decompile-struct-6.7b` | Prompt: `"# This is the assembly code:\n" + code + "\n# What is the source code?\n"` |
| **Mô hình Phase 2 (Ident)** | `LLM4Binary/sk2decompile-ident-6.7b` | Prompt: `"# This is the normalized code:\n" + clean_p1_ir + "\n# What is the source code?\n"` |
| **Giải mã & Context** | `temperature = 0.0`, `MAX_MODEL_LEN = 8192`, `MAX_NEW_TOKENS = 2048` | Greedy decoding; checkpoint `.jsonl` mỗi `BATCH_SIZE = 25` mẫu |
| **Cơ chế chống mất space** | Không round-trip `encode→decode` với prompt đủ ngắn + fallback GPT-2 ByteLevel | Ưu tiên `raw_text` sạch hoặc `bytelevel_tokens` từ `convert_ids_to_tokens` |
| **Thiết kế Ablation (`02`)** | **Raw** vs **Safe-Spaced** vs **Type-Stubbed**; **R2I** kèm `ida_baseline` | Không dùng regex cắt từ khóa tham lam; kiểm tra tự động bằng assert |

---

## 2. Kiến trúc Thực nghiệm & Flow Thực thi

Quy trình Phase 2 được tách thành đúng **2 notebook** lưu bản snapshot chạy thực tế tại [`run-result-v1/set-up/`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/set-up):

```mermaid
flowchart TD
    A["Datasets Input<br/>decompile-eval-subset-1000 (N=880)<br/>humaneval_normsrcpseudo (N=567)"] --> B["01_sk2decompile_inference.ipynb (2x T4 GPU)<br/>Phase 1: sk2decompile-struct-6.7b<br/>+ ByteLevel BPE Decode + Checkpoint (BS=25)"]
    B --> C["Clean /kaggle/tmp/hf_cache<br/>(Verify returncode == 0)"]
    C --> D["Phase 2: sk2decompile-ident-6.7b<br/>Input: clean phase1_ir (no round-trip)<br/>+ ByteLevel Fallback"]
    D --> E["inference/outputs/*.jsonl<br/>sk2_recovered_code_c.jsonl (880)<br/>sk2_humaneval_recovered.jsonl (567)"]
    E --> F["02_sk2_evaluate_exe_r2i.ipynb (CPU, 0h GPU)<br/>Raw vs Safe-Spaced vs Type-Stubbed<br/>GCC Compile + Unit-Test + Edit Sim"]
    E --> G["R2I Relative Readability (/kaggle/tmp/evaluation)<br/>ida_baseline vs sk2_phase1 vs sk2_phase2"]
    F --> H["r2i/outputs/*.csv & r2i/logs/*.json<br/>+ Paper Gap Table (ICLR 2026)"]
    G --> H
```

1. **Chặng `01` (`GPU 2× T4`):** Nạp `sk2decompile-struct-6.7b` **1 lần duy nhất** để suy luận lần lượt Real-world C (`880`) và HumanEval-C (`567`), lưu `sk2_phase1_ir.jsonl` và `sk2_humaneval_phase1_ir.jsonl`. Xác minh `returncode == 0` rồi dọn sạch cache Phase 1 trước khi nạp `sk2decompile-ident-6.7b` để xuất `sk2_recovered_code_c.jsonl` và `sk2_humaneval_recovered.jsonl`.
2. **Chặng `02` (`CPU None`):** Chạy bộ tự kiểm tra chống hồi quy `safe_space_code`, biên dịch GCC (`-O0 -std=gnu99`) và unit-test trên cả `IDA Baseline`, `Phase 1 IR` và `Phase 2` (tách riêng `Raw` và `Safe-Spaced`, bổ sung `Type-Stubbed` cho Real-world C), đồng thời chạy `evaluate_r2i.py` với đủ 3 đối chứng (`ida_baseline`, `sk2_phase1`, `sk2_phase2`) và xuất bảng đối chiếu Bảng 1/2/4/5 của bài báo gốc.

---

## 3. Kết quả Thực nghiệm Lần 1

### 3.1. Hiệu năng & Chi phí vận hành
Dữ liệu từ [`sk2_inference_time.log`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/inference/logs/sk2_inference_time.log) và [`02-sk2-evaluate-exe-r2i.log`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/02-sk2-evaluate-exe-r2i.log):

| Chặng / Tập dữ liệu | Số mẫu (`Trunc`) | Load (s) | Inference (s) | s/hàm | Tốc độ (tok/s) | VRAM đỉnh / GPU | `DecodeMethods` | Chi phí (`GPU-h/100`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **P1 — Real-world C** | 880 (`0`) | 407.26 | 4,171.13 | 4.740 | 69.78 | 13,069 MiB | `bytelevel`: 870, `raw`: 10 | **0.26** |
| **P1 — HumanEval-C** | 567 (`1`) | *(dùng chung)* | 1,237.71 | 2.183 | 96.85 | 13,069 MiB | `bytelevel`: 529, `raw`: 38 | **0.12** |
| **P2 — Real-world C** | 880 (`0`) | 385.43 | 4,651.06 | 5.285 | 69.70 | 13,317 MiB | `raw`: 782, `bytelevel`: 98 | **0.29** |
| **P2 — HumanEval-C** | 567 (`0`) | *(dùng chung)* | 969.03 | 1.709 | 98.65 | 13,317 MiB | `raw`: 538, `bytelevel`: 29 | **0.09** |
| **Đánh giá `02` (CPU)** | 880 + 567 | — | `~740.65s` | — | — | CPU (`4` workers) | 6/6 file output `[OK]` | **0.00** |

- Tổng wall-clock suy luận GPU (`01`): **`11,821.62s` (`~3.28 giờ`)** (trong đó thời gian suy luận thuần là `11,028.93s`).
- **Phát hiện quan trọng ngay trong log suy luận:** Dù `phase1_ir` truyền sang Phase 2 đã được giải mã khoảng trắng sạch (không round-trip prompt), `sk2decompile-ident-6.7b` vẫn trực tiếp sinh chuỗi không khoảng trắng (`RAW == CLEAN`, ví dụ: `intlonglongfunc0(float*x,intn,floateps){inti,j;...}`) trên **`782/880 (88.86%)`** mẫu Real-world C và **`538/567 (94.89%)`** mẫu HumanEval-C — không có ký tự `Ġ/Ċ/ĉ` nên logic ưu tiên `raw_text` không kích hoạt fallback.

### 3.2. Kết quả Tập Real-world C (`N = 880`)
Tổng hợp từ [`sk2_metrics_summary.csv`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/sk2_metrics_summary.csv), [`sk2_eval_results.txt`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/r2i_results/sk2_eval/sk2_eval_results.txt) và [`sk2_error_classification.json`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/logs/sk2_error_classification.json):

| Opt | IDA Re-Comp (%) | P1 Raw (%) | P1 Safe (%) | P2 Raw (%) | P2 Safe (%) | P2 Stubbed (%) | P1 / P2 Edit Sim (%) | R2I (`0–100`): IDA / P1 / P2 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | 56.76 | 20.72 | 21.62 | 0.90 | 14.41 | 15.32 | 27.88 / 27.51 | 43.52 / 69.29 / **70.26** |
| **O1** | 37.79 | 9.22 | 9.22 | 0.00 | 6.45 | 6.91 | 25.31 / 24.11 | 42.22 / 70.12 / **71.04** |
| **O2** | 40.50 | 13.00 | 13.00 | 0.00 | 6.50 | 7.50 | 26.98 / 25.26 | 43.57 / 69.90 / **70.23** |
| **O3** | 39.83 | 20.75 | 21.99 | 0.41 | 13.69 | 13.69 | 23.83 / 22.69 | 45.85 / 67.70 / **67.71** |
| **ALL_AVG** | **43.75** | **16.14** | **16.70** | **0.34** | **10.45** | **11.02** | **25.93 / 24.84** | CSV (`0–1`): 0.44 / 0.69 / **0.70** |

*(Tập Real-world C trích lẻ từ dự án lớn, không có unit-test nên `re_executability = N/A (0.0)`. Do lỗi thiếu header dự án, có `576` ca `type_or_symbol_error` ở P1 và `573` ca ở P2 Safe.)*

- **Phân loại lỗi & chuyển đổi (`sk2_error_classification.json`):**
  - P1 Safe: `type_or_symbol_error = 576`, `none = 147`, `syntax_error = 116`, `other_compile_error = 41`.
  - P2 Raw: `type_or_symbol_error = 692`, `syntax_error = 184`, `none = 3`, `other_compile_error = 1`.
  - P2 Safe: `type_or_symbol_error = 573`, `syntax_error = 191`, `none = 92`, `other_compile_error = 24`.
  - Chuyển đổi & cứu lỗi: `propagated_errors_p1_to_p2 = 727`, `fixed_by_phase2 = 6`, `broken_by_phase2 = 61`, `rescued_by_safe_spacer_p1 = 6`, `rescued_by_safe_spacer_p2 = 89`, `rescued_by_type_stubbing = 5`.
  - Gợi ý lỗi Phụ lục A.8: `other = 662`, `contextual_boundary = 126`, `none = 92`.

### 3.3. Kết quả Benchmark HumanEval-C (`N = 567`)
Tổng hợp từ [`sk2_humaneval_p1_vs_p2.csv`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/sk2_humaneval_p1_vs_p2.csv), [`humaneval_eval_results.txt`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/r2i_results/humaneval_eval/humaneval_eval_results.txt), [`r2i_detail.jsonl`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/r2i_results/r2i_detail.jsonl) và [`sk2_humaneval_error_analysis.json`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/logs/sk2_humaneval_error_analysis.json):

| Opt | IDA Comp / Exec (%) | P1 Raw Comp / Exec (%) | P1 Safe Comp / Exec (%) | P2 Raw Comp / Exec (%) | P2 Safe Comp / Exec (%) | P1 / P2 Edit Sim (%) | R2I (`0–100`): IDA / P1 / P2 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | 79.88 / 73.17 | 73.17 / 53.05 | **80.49 / 59.15** | 1.22 / 1.22 | 51.22 / 37.20 | 35.21 / **39.48** | 42.90 / 69.09 / **72.09** |
| **O1** | 73.20 / 66.01 | 76.47 / 39.87 | **81.70 / 43.14** | 0.65 / 0.65 | 54.90 / 35.29 | 31.31 / **32.55** | 43.71 / 73.89 / **74.47** |
| **O2** | 61.31 / 52.55 | 77.37 / 32.85 | **81.02 / 33.58** | 0.73 / 0.73 | 53.28 / 23.36 | 31.92 / **32.35** | 39.14 / 76.28 / **76.66** |
| **O3** | 48.67 / 41.59 | 79.65 / 24.78 | **83.19 / 25.66** | 0.00 / 0.00 | 50.44 / 16.81 | 31.48 / **31.59** | 37.80 / 76.39 / **76.26** |
| **ALL_AVG** | **67.37 / 59.96** | **76.37 / 38.98** | **81.48 / 41.98** *(238 pass)* | **0.71 / 0.71** *(4 pass)* | **52.56 / 29.28** *(166 pass)* | **32.62 / 34.31** | CSV (`0–1`): 0.41 / 0.73 / **0.75** |

- **Ma trận chuyển đổi P1 → P2 (HumanEval-C, `N = 567`):**
  - **Safe-Spaced Compile:** `both_pass = 292`, `fixed_by_p2 = 6`, **`broken_by_p2 = 170`**, `both_fail = 99` (`rescued_by_safe_spacer_p1_comp = 40`, `rescued_by_safe_spacer_p2_comp = 294`).
  - **Safe-Spaced Exec:** `both_pass = 164`, `fixed_by_p2 = 2`, **`broken_by_p2 = 74`**, `both_fail = 327`.
  - **Raw Compile / Exec:** Compile (`both_pass = 4`, `fixed = 0`, `broken = 429`, `both_fail = 134`); Exec (`both_pass = 4`, `fixed = 0`, `broken = 217`, `both_fail = 346`).
- **Phân rã lỗi chính (HumanEval-C):**
  - **P1 Safe:** `none = 238`, `assertion_or_abort_error = 187`, `syntax_error = 48`, `segfault_error = 30`, `other_compile_error = 30`, `type_or_symbol_error = 27`, `infinite_loop_timeout = 6`, `runtime_signal_error = 1`.
  - **P2 Raw:** `type_or_symbol_error = 420`, `syntax_error = 143`, `none = 4`.
  - **P2 Safe:** `none = 166`, `assertion_or_abort_error = 113`, `type_or_symbol_error = 110`, `syntax_error = 100`, `other_compile_error = 59`, `segfault_error = 17`, `infinite_loop_timeout = 2`.
  - **Gợi ý lỗi Phụ lục A.8:** `other = 274`, `none = 166`, `contextual_boundary = 120`, `arithmetic_magic_const = 7`.
- **Độ phủ R2I thực tế (`r2i_detail.jsonl`):** Sau bước lọc giao (`common sieve`) của `R2I`, số hàm được chấm qua `O0/O1/O2/O3` là `128 + 133 + 137 + 129 = 527 / 567 (92.95%)`, với `parse_rate_pct = 100.0%` tính trên tập `527` hàm sau sieve.

### 3.4. Đối chiếu với Bài báo gốc *SK²Decompile (ICLR 2026)*
Trích từ [`sk2_phase2_paper_comparison.csv`](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result-v1/r2i/outputs/sk2_phase2_paper_comparison.csv) (tập HumanEval-C, Linux x64 GCC):

| Opt | Paper IDA Re-exec | Local IDA Re-exec | Paper `pseudo-ir-rl` | Local P1 Re-exec | Paper `SK²Decompile` | Local P2 Re-exec | Gap P2 (%) | Paper IDA / P2 R2I (`0–100`) | Local IDA / P2 R2I (`0–100`*) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | 56.09 | 73.17 | 87.80 | 59.15 | 86.59 | 37.20 | **-49.39** | 38.16 / 76.62 | 42.90 / **72.09** |
| **O1** | 47.05 | 66.01 | 69.28 | 43.14 | 70.59 | 35.29 | **-35.30** | — / — | 43.71 / 74.47 |
| **O2** | 35.03 | 52.55 | 59.85 | 33.58 | 61.31 | 23.36 | **-37.95** | — / — | 39.14 / 76.66 |
| **O3** | 25.66 | 41.59 | 58.41 | 25.66 | 57.52 | 16.81 | **-40.71** | 40.74 / 77.72 | 37.80 / **76.26** |
| **ALL_AVG** | **40.95** | **59.96** | **68.84** | **41.98** | **69.00** | **29.28** | **-39.72** | **39.45 / 77.17** | **~41 / ~75** *(CSV: 0.41 / 0.75)* |

*\*Lưu ý đơn vị:* File `evaluate_r2i.py` in trong `humaneval_eval_results.txt` theo thang `0–100` (khớp Bảng 2 bài báo), trong khi `r2i_detail.jsonl` ghi theo thang `0–1` (`0.72` tương đương `72.09`). Do đó cột `local_p2_r2i_valid` trong `sk2_phase2_paper_comparison.csv` cần nhân `100` khi đọc trực tiếp cạnh cột `paper_p2_r2i`.

---

## 4. Đánh giá Kết quả & Gợi mở Tiền DR-DAR

### 4.1. Điểm đạt được nổi bật
1. **Tái lập tốt khả năng nâng cao độ dễ đọc (R2I):** Trên cùng ngữ cảnh tương đối có `ida_baseline`, cả Phase 1 và Phase 2 đều cải thiện vượt bậc so với IDA — Real-world C tăng từ `~44` lên **`~69 / ~70`**, HumanEval-C tăng từ `~41` lên **`~73 / ~75`** (sát mốc **`77.17`** của bài báo ICLR 2026).
2. **Phase 1 tái tạo cấu trúc biên dịch rất mạnh:** Trên HumanEval-C, `p1_re_compilation` đạt **`81.48%`** (tăng `+14.11 điểm %` so với IDA `67.37%`, riêng `-O3` đạt **`83.19%`** so với IDA `48.67%`).
3. **Chi phí GPU thực tế rất thấp và ổn định:** Toàn bộ `880 + 567` mẫu qua cả 2 pha chỉ tốn **`0.09 – 0.29 GPU-h / 100 mẫu`** (~`3.28h` trên `2× T4`), đánh giá CPU hoàn tất trong `~12.3 phút`.

### 4.2. Bốn nguyên nhân gốc rễ giải thích khoảng cách `-39.72%` Re-exec & `74` ca gãy ở Phase 2
1. **Đầu ra không khoảng trắng từ chính `sk2decompile-ident-6.7b`:** Trên `88.86%` Real-world C và `94.89%` HumanEval-C, `raw_text` không chứa `Ġ/Ċ/ĉ` nhưng lại bị dính sát toàn bộ token (`intlonglongfunc0...`), làm `Raw` sụp về `0.34%` (Real-world) và `0.71%` (HumanEval). Điều này chứng tỏ nguyên nhân không chỉ nằm ở bước round-trip prompt mà xuất phát từ cách tokenizer/detokenizer của `vLLM` xử lý checkpoint `ident-6.7b`.
2. **Các điểm hở còn sót trong bộ Safe-Spacer:**
   - Regex `SAFE_PREFIX_PATTERN` vô tình chặn mất cụm `intmax` (khiến các ca `HumanEval-C-6 O0`, `C-9 O0..O3`, `C-12 O3` báo lỗi `'intmax' undeclared; did you mean 'intmax_t'?`, trong khi thực tế mô hình muốn sinh `int max`).
   - Một số mẫu ghép chưa tách hết ở chế độ `was_collapsed`: `returnx` (`C-2 O0`), `elsei` (`C-5 O0`), `elsec` (`C-11 O0`), `gotoL1` (`C-10 O1`), `constunsignedchar`, `staticboolnuma_initialized`, `unsignedshortblocksize`, `conststructggml_init_neuron`, `va_listap`, `returnp`; cùng lỗi biến cục bộ che khuất hàm chuẩn `strlen` (`C-17 O1/O2`) và khai báo lại `num_matching_strings` (`C-7 O0`).
3. **Sai lệch logic nền tại Phase 1 & khác biệt môi trường IDA baseline:** Riêng Phase 1 đã có `187` ca `assertion_or_abort_error` (`SIGABRT`) và `30` ca `segfault_error` (`SIGSEGV`), cho thấy `41.98%` Re-exec ở Phase 1 vẫn thấp hơn `68.84%` của bài báo (`pseudo-ir-rl`). Đồng thời, `local_ida_reexec = 59.96%` cao hơn `paper_ida_reexec = 40.95%` do cấu hình chạy đang dùng `ida_pseudo_norm` (chưa strip tên hàm gốc) thay vì bản binary stripped hoàn toàn.
4. **Hai điểm sai lệch nhỏ trong hiển thị metric ở `02`:** (i) Thang đo `R2I` ghi `0–1` trong `r2i_detail.jsonl` / CSV nhưng bài báo gốc và `evaluate_r2i.py` dùng `0–100`; (ii) `parse_rate_pct = 100.0%` tính trên mẫu số sau bước `common sieve` (`527` mẫu) thay vì tổng `N = 567` (`92.95%`).

### 4.3. Hướng tinh chỉnh & Hàm ý cho DR-DAR (Chưa triển khai)
- **Tinh chỉnh ngắn hạn cho Phase 2 (`SK²Decompile`):** (1) Tách riêng `intmax_t` khỏi `intmax` trong `SAFE_PREFIX_PATTERN` và bổ sung luật tách `else`/`goto`/`conststruct`/`staticbool` trong nhánh `was_collapsed`; (2) Ép giải mã `bytelevel_tokens` cho `ident-6.7b` (hoặc thử `transformers` detokenize trên 10 mẫu để xác nhận lỗi nằm ở `vLLM` hay trọng số model); (3) Nhân `100` cho cột R2I CSV và tính `parse_rate_pct` trên tổng `N`.
- **Hàm ý cho nghiên cứu **DR-DAR** tương lai:** Kết quả khẳng định mô hình 2 pha giúp nâng mạnh **R2I**, nhưng **giai đoạn đặt tên tự do (Phase 2) có thể làm hỏng `170` ca biên dịch và `74` ca unit-test vốn đang chạy đúng ở Phase 1**. Thiết kế **DR-DAR** về sau cần **khóa bất biến AST/chữ ký hàm** khi đặt tên (identifier renaming có kiểm chứng) và kết hợp **phản hồi kiểm thử hành vi** thay vì chấp nhận output tự do của LLM.
