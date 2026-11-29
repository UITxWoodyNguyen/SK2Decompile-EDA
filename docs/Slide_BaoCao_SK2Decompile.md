---
marp: true
theme: default
paginate: true
---

# Đánh Giá Thực Nghiệm SK²Decompile (arXiv:2509.22114)
## Tổng Hợp 3 Lần Chạy EDA, Ablation Phase 1 vs Phase 2 & Đối Chiếu Bài Báo Gốc

- **Dự án:** `Malw-Obf-LLM / SK2Decompile-EDA`
- **Tập dữ liệu kiểm thử:** 880 mẫu Real-world C (`O0–O3`) & 567 mẫu HumanEval-C (`O0–O3`)
- **Hạ tầng:** Kaggle `2 × NVIDIA T4` (vLLM FP16) & CPU GCC Compiler / R2I Evaluator

---

## Slide 2: Cấu Trúc Trình Bày (6 Phần)

1. **Nội dung bài báo gốc:** Vấn đề dịch ngược nhị phân & kiến trúc hai pha *Skeleton to Skin*.
2. **Thiết kế thực nghiệm & Kết quả gốc:** Benchmarks (HumanEval-C, MBPP, ExeBench, GitHub2025) & metrics.
3. **Kết quả từng lần EDA (1, 2, 3):** Thiết kế, dữ liệu, số liệu & hiệu chỉnh sau từng lần chạy + **Ablation P1 vs P2**.
4. **So sánh 3 lần chạy:** Tiến hóa từ Baseline lỗi (`0.71%`) → Lần 2 (`27.51%`) → Lần 3 (`29.28%` P2 / `38.45%` P1).
5. **So sánh với bài báo gốc:** Gap Analysis & 5 nguyên nhân gốc từ mã nguồn inference.
6. **Kết luận & Hướng phát triển:** Kiến trúc *"Safe Skin"* bảo toàn AST Phase 1 & ứng dụng phân tích mã độc.

---

## Slide 3: Phần 1 — Nội Dung Bài Báo Gốc (SK²Decompile)

- **Điểm nghẽn dịch ngược đơn pha:** IDA Pro tạo mã giả khó đọc (`v1`, `a1`, `_DWORD`); các LLM đơn pha bị quá tải khi vừa sửa cấu trúc `-O1..-O3` vừa đoán tên định danh ngữ nghĩa.
- **Giải pháp phân rã 2 pha (*Skeleton to Skin*):**
  - **Tiền xử lý:** Chuẩn hóa mã giả IDA thành `ida_pseudo_norm`.
  - **Phase 1 — Skeleton (`sk2decompile-struct-6.7b`):** Tái tạo luồng điều khiển & cấu trúc thành mã trung gian (IR) với tên biến ẩn danh (`var_0`, `func_0`), kết hợp **Reinforcement Learning (RL)**.
  - **Phase 2 — Skin (`sk2decompile-ident-6.7b`):** Nhận IR từ Phase 1 để suy luận tên biến, tên hàm dễ đọc cho con người (*Readability*).

---

## Slide 4: Phần 2 — Thiết Kế & Kết Quả Công Bố Của Bài Báo Gốc

- **Dữ liệu & Metrics:**
  - *HumanEval-C & MBPP-C (O0–O3):* Đo **Re-compilation** & **Re-executability** (pass unit-test `assert`).
  - *ExeBench & GitHub2025:* Đo **R2I** & **GPT-Judge Readability** (thang 1–5).

| Tập dữ liệu & Mô hình | O0 | O1 | O2 | O3 | AVG |
| :--- | :---: | :---: | :---: | :---: | :---: |
| HumanEval-C (Idioms / LLM4Decompile / GPT-5-mini) | — | — | — | — | 29.81% / 41.71% / 56.75% |
| **HumanEval-C — SK²Decompile (Full RL)** | **86.59%** | **70.59%** | **61.31%** | **57.52%** | **69.00%** *(GPT: 4.24/5)* |
| **MBPP-C — SK²Decompile (Full RL)** | **69.76%** | **62.33%** | **54.83%** | **51.58%** | **59.63%** *(GPT: 4.12/5)* |

- **Ablation gốc (HumanEval-C):** `pseudo-src` (~54.86%) → `pseudo-ir-src` (63.75%) → `+RL` (**69.00%**). R2I tăng **+18.4%** (ExeBench) & **+29.4%** (GitHub2025).

---

## Slide 5: Phần 3 (1/3) — EDA Lần 1 (Baseline)

- **Thiết kế & Dữ liệu:** Chạy nguyên bản suy luận từ `ida_pseudo` (`max_len = 4096`), giữ nguyên BPE `Ġ/Ċ`, không khôi phục tên hàm test trên HumanEval-C, tính trung bình R2I gồm cả mẫu `0.0`.
- **Kết quả Lần 1:**
  - *880 mẫu Real-world C:* Re-comp **15.45%**; R2I bị kéo xuống **7.51 / 5.90**; P1/P2 Syntax Err: `136 / 183`; Lan truyền lỗi: `727`.
  - *567 mẫu HumanEval-C:* Re-comp **0.71%**; Re-exec **0.71%** (chỉ 4/567 mẫu pass); Edit Sim **32.79%**.
- **4 lỗi hạ tầng phát hiện & cần sửa:**
  1. Ký tự BPE `Ġ`/`Ċ` làm GCC lỗi lexical.
  2. Sai lệch tên hàm driver (`func0`) trên HumanEval-C → lỗi linker `undefined reference`.
  3. Thiếu `STD_HEADERS` khi biên dịch độc lập.
  4. R2I gộp mẫu `0.0` (lỗi AST `pycparser`) làm méo trung bình.

---

## Slide 6: Phần 3 (2/3) — EDA Lần 2 (Sửa R2I & Phát Hiện Thoái Lui Regex)

- **Thiết kế hiệu chỉnh:** Lọc `sub[sub > 0].mean()` cho R2I; triển khai `sanitize_c_code` v1 (gỡ `Ġ/Ċ`, phục hồi tên `func0`) trên HumanEval-C; thêm regex tách từ khóa C trên tập 880 mẫu.
- **Kết quả Lần 2:**
  - *HumanEval-C (567):* Re-comp nhảy từ **0.71% → 52.73%**, Re-exec đạt **27.51%** (`O0: 40.24%`).
  - *Real-world C (880):* R2I P1/P2 đạt thực chất **79.38 / 54.56**; nhưng **Re-comp tụt từ 15.45% → 11.59%** và Syntax Err P2 tăng vọt `183 → 270`!
- **Nguyên nhân thoái lui & hướng sửa Lần 3:**
  - Regex `\b(kw)([a-zA-Z0-9_])` cắt vụn định danh hợp lệ (`int32_t → int 32_t`, `internal → int ernal`).
  - Lần 3: Xóa regex phá hoại, thêm typedef Hex-Rays/MySQL + Type-Stubbing, sửa `param shadowing`/`brace balancing` và chạy **Ablation P1 vs P2**.

---

## Slide 7: Phần 3 (3/3) — EDA Lần 3: Kết Quả Trên 880 Mẫu Real-world C

- **Hiệu chỉnh kỹ thuật:** Safe Sanitizer v2 (không cắt từ khóa), thêm `STD_HEADERS` (`uchar, uint, ulong, my_bool, _BYTE, _DWORD, _QWORD`), `GCC_COMPAT_FLAGS` và `generate_type_stubs` (`inf_type.py`).

| Mức tối ưu | Re-Comp Strict | Re-Comp Type-Stubbed | R2I Phase 1 | R2I Phase 2 | Edit Sim |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **O0 / O1** | 22.07% / 8.29% | **22.97%** / 8.29% | 69.72 / 74.41 | 57.84 / 59.66 | 31.22% / 30.04% |
| **O2 / O3** | 13.00% / 17.84% | 13.00% / **18.67%** | 88.89 / 72.85 | 44.44 / 67.34 | 30.43% / 26.35% |
| **ALL_AVG** | **15.45%** | **15.91%** *(+4 ca)* | **76.09** | **57.85** *(+3.29 vs L2)* | **29.42%** |

- **Phân loại lỗi:** P1 syntax giảm xuống **130** (thấp nhất 3 lần), P2 syntax giảm **-91 ca** (`270 → 179`), còn **565** lỗi `type_or_symbol_error` do thiếu ngữ cảnh struct/macro đa file.

---

## Slide 8: Phần 3 (Ablation) — EDA Lần 3: HumanEval-C Phase 1 vs Phase 2

- **Hiệu chỉnh & Thực nghiệm:** Chạy lại GPU Phase 2 (9m08s) với `fix_param_shadowing`, `balance_braces`, đồng thời đo trực tiếp cả **Phase 1 IR** lẫn **Phase 2** trên 567 mẫu.

| Mức tối ưu | P1 Re-Comp | P2 Re-Comp | P1 Re-Exec | P2 Re-Exec | P1 Edit Sim | P2 Edit Sim |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | **72.56%** | 50.61% | **53.05%** | 37.20% | 35.07% | **40.26%** |
| **O1** | **75.82%** | 56.21% | **39.22%** | 35.29% | 31.16% | **33.63%** |
| **O2** | **78.83%** | 55.47% | **31.39%** | 22.63% | 31.81% | **32.85%** |
| **O3** | **82.30%** | 52.21% | **24.78%** | 17.70% | 31.44% | **32.03%** |
| **ALL_AVG** | **76.90%** | **53.62%** | **38.45%** | **29.28%** | 32.50% | **35.04%** |

- **Bước tiến Lần 3 vs Lần 2:** Phase 2 tăng từ `27.51% → 29.28%` Re-exec (`O1: 35.29%`, `O2: 22.63%`, `O3: 17.70%`), và **Phase 1 IR đạt tới 76.90% Re-comp / 38.45% Re-exec**!

---

## Slide 9: Phần 3 (Ma Trận Chuyển Đổi) — Nghịch Lý Phase 1 → Phase 2

- **Thống kê dịch chuyển (`transition_stats`, 567 mẫu):**
  - Phase 2 sửa được: **10** compile / **4** exec.
  - Phase 2 **làm gãy**: **142 mẫu đã compile ở Phase 1** & **56 mẫu đã PASS unit-test ở Phase 1**!
- **Biến động phân loại lỗi (`P1 → P2`):**
  - `PASS (none)`: **218 → 166** (-52 mẫu)
  - `type_or_symbol_error`: **28 → 108** (**tăng 3.86×**)
  - `syntax_error`: **51 → 98** (**tăng 1.92×**)
- **Nguyên nhân từ `phase2_failed_examples`:** Sinh tên biến mới gây dính từ khóa (`intmax`, `returnx`, `elsei`, `elsec`, `gotoL1`) và đụng độ hàm thư viện chuẩn (`strlen`).

---

## Slide 10: Phần 4 — Tổng Hợp So Sánh 3 Lần Chạy EDA

| Thước đo | Lần 1 (Baseline) | Lần 2 (R2I + Regex lỗi) | Lần 3 (Safe v2 + Stub) | Lần 3 — Phase 1 IR |
| :--- | :---: | :---: | :---: | :---: |
| **HumanEval-C Re-Comp** | 0.71% | 52.73% | **53.62%** | **76.90%** |
| **HumanEval-C Re-Exec** | 0.71% | 27.51% | **29.28%** | **38.45%** |
| **HumanEval-C Edit Sim** | 32.79% | 34.99% | **35.04%** | 32.50% |
| **Real-world Re-Comp** | 15.45% | 11.59% *(thoái lui)* | **15.91%** *(Type-Stub)* | — |
| **Real-world R2I (P1 / P2)** | 7.51 / 5.90 | 79.38 / 54.56 | 76.09 / **57.85** | 76.09 |
| **Real-world P2 Syntax Err** | 183 | 270 | **179** | 130 (P1) |

- **Điểm nhấn:** Sửa pipeline đánh giá nâng Re-exec HumanEval-C **gấp 41 lần** (`0.71% → 29.28%`), sửa thoái lui regex nâng R2I Phase 2 lên `57.85` và Type-Stubbing đạt `15.91%`.

---

## Slide 11: Phần 5 (1/2) — Đối Chiếu Định Lượng Với Bài Báo Gốc

| Chỉ số HumanEval-C | Bài báo gốc (Full RL) | EDA Lần 3 — Phase 1 IR | EDA Lần 3 — Phase 2 | Khoảng cách (P1 / P2) |
| :--- | :---: | :---: | :---: | :---: |
| **Re-Exec (`-O0`)** | **86.59%** | 53.05% | 37.20% | -33.54% / -49.39% |
| **Re-Exec (`-O1`)** | **70.59%** | 39.22% | 35.29% | -31.37% / -35.30% |
| **Re-Exec (`-O2`)** | **61.31%** | 31.39% | 22.63% | -29.92% / -38.68% |
| **Re-Exec (`-O3`)** | **57.52%** | 24.78% | 17.70% | -32.74% / -39.82% |
| **Re-Exec (`AVG`)** | **69.00%** *(no-RL: 63.75%)* | **38.45%** | **29.28%** | **-30.55% / -39.72%** |

- Trên Real-world C, tập 880 mẫu đo **Readability (R2I 57.85)** tốt nhưng biên dịch tách lẻ đạt **15.91%** do thiếu header/struct của dự án gốc.

---

## Slide 12: Phần 5 (2/2) — Giải Mã 5 Nguyên Nhân Khoảng Cách

1. **Lệch chuẩn đầu vào (Input Normalization Mismatch):** Notebook `sk2decompile-inference.ipynb` dùng cột thô `ida_pseudo` thay vì `ida_pseudo_norm`.
2. **Lệch Prompt Template & rò rỉ BPE:** Prompt không khớp đặc tả huấn luyện chuẩn và `phase1_ir` còn ký tự `Ġ/Ċ` khi nạp vào Phase 2.
3. **Phase 2 viết lại toàn hàm làm gãy AST:** Phá hỏng 142 mẫu biên dịch và 56 mẫu thực thi đúng của Phase 1.
4. **Giới hạn ngữ cảnh & phần cứng:** `max_len = 4096` trên `2 × T4` gây cắt cụt các hàm dài ở `-O0/-O1`.
5. **Biên dịch hàm tách lẻ (Real-world C):** Thiếu context đa file tạo 565 lỗi `type_or_symbol_error`.

---

## Slide 13: Phần 6 (1/2) — Kết Luận Chính Từ 3 Lần Thực Nghiệm

- **Sửa lỗi pipeline cho kết quả thực chất:** Loại bỏ hoàn toàn tác động nhiễu của BPE token, lỗi driver test và zero-imputation R2I giúp phản ánh chính xác năng lực mô hình (`29.28%` P2 và `38.45%` P1 trên HumanEval-C; `-91` lỗi cú pháp P2 trên Real-world C).
- **Phase 1 thực sự vững vàng về cấu trúc:** `sk2decompile-struct-6.7b` đạt tới **76.90% Re-comp** (đỉnh **82.30%** tại `-O3`), chứng tỏ mô hình Skeleton hoàn toàn đáp ứng vai trò tái cấu trúc mã tối ưu cao.
- **Điểm nghẽn thực sự nằm ở khâu ghép Phase 2:** Cách sinh lại toàn bộ token tự do ở Phase 2 hiện tại gây thiệt hại lớn về tính đúng đắn (`-9.17%` Re-exec).

---

## Slide 14: Phần 6 (2/2) — Khuyến Nghị & Hướng Phát Triển

- **1. Kiến trúc "Safe Skin" (Bảo toàn AST Phase 1):** Dùng Phase 2 như bộ gợi ý từ điển đổi tên định danh (`var_i → semantic_name`), thay thế có kiểm soát (chống dính từ khóa & shadowing `strlen`) ngay trên cây AST của Phase 1 để giữ vững **≥ 38.45% Re-exec**.
- **2. Chuẩn hóa lại Inference Pipeline trên GPU:** Truyền đúng `ida_pseudo_norm`, khớp prompt chuẩn và giải mã sạch BPE giữa Phase 1 → Phase 2.
- **3. Ứng dụng Malware & Obfuscation Analysis:** Dùng **Phase 1 Skeleton (82.30% Re-comp ở -O3)** làm bộ chuẩn hóa cấu trúc cho mã độc bị làm rối trước khi phân tích hành vi.

> **Cảm ơn Thầy Cô và Các Bạn đã lắng nghe! — Hỏi & Đáp (Q&A)**
