# Báo Cáo Thực Nghiệm & Phân Tích Đánh Giá SK²Decompile (arXiv:2509.22114) — Tổng Hợp 3 Lần Chạy EDA

> **Dự án:** `Malw-Obf-LLM / SK2Decompile-EDA`  
> **Bài báo gốc:** *SK²Decompile: LLM-based Two-Phase Binary Decompilation from Skeleton to Skin* (`arXiv:2509.22114`, ACL / Research Paper)  
> **Phạm vi thực nghiệm:** Tái lập, kiểm chứng độc lập và tinh chỉnh hậu xử lý / đánh giá trên môi trường Kaggle (`2 × NVIDIA T4` cho suy luận Phase 1/Phase 2 và `CPU 4-core` cho biên dịch/thực thi GCC) qua **3 lần chạy EDA** trên hai tập dữ liệu: **880 mẫu mã C thực tế** (220 hàm × 4 mức tối ưu `O0–O3`) và **567 mẫu HumanEval-C** (chỉ số biên dịch & unit-test thực thi).

---

## Mục Lục (Cấu Trúc 6 Phần)

1. [Nội Dung Bài Báo Gốc (SK²Decompile)](#1-nội-dung-bài-báo-gốc-sk2decompile)
2. [Thiết Kế Thực Nghiệm, Dữ Liệu & Kết Quả Bài Báo Gốc](#2-thiết-kế-thực-nghiệm-dữ-liệu--kết-quả-bài-báo-gốc)
3. [Kết Quả Từng Lần EDA (Lần 1, Lần 2, Lần 3)](#3-kết-quả-từng-lần-eda-lần-1-lần-2-lần-3)
   - [3.1. EDA Lần 1 — Tái Lập Cơ Bản (Baseline)](#31-eda-lần-1--tái-lập-cơ-bản-baseline)
   - [3.2. EDA Lần 2 — Khắc Phục R2I & Sanitizer v1 (Phát Hiện Thoái Lui Regex)](#32-eda-lần-2--khắc-phục-r2i--sanitizer-v1-phát-hiện-thoái-lui-regex)
   - [3.3. EDA Lần 3 — Safe Sanitizer v2, Type-Stubbing & Ablation Phase 1 vs Phase 2](#33-eda-lần-3--safe-sanitizer-v2-type-stubbing--ablation-phase-1-vs-phase-2)
4. [So Sánh 3 Lần Chạy EDA](#4-so-sánh-3-lần-chạy-eda)
5. [So Sánh Với Bài Báo Gốc](#5-so-sánh-với-bài-báo-gốc)
6. [Kết Luận & Hướng Phát Triển](#6-kết-luận--hướng-phát-triển)

---

## 1. Nội Dung Bài Báo Gốc (SK²Decompile)

### 1.1. Bối cảnh và Bài toán
Dịch ngược nhị phân (*Binary Decompilation*) là quá trình tái tạo mã nguồn cấp cao (như C/C++) từ mã máy hoặc mã giả cấp thấp (*pseudo-code*) sinh ra bởi các công cụ tĩnh như IDA Pro / Ghidra. Dù các mô hình ngôn ngữ lớn chuyên biệt như **LLM4Decompile** đã cải thiện đáng kể khả năng dịch ngược so với các decompiler truyền thống, các phương pháp đơn pha (*one-stage end-to-end*) vẫn gặp hai điểm nghẽn lớn:
1. **Nhiễu cấu trúc & dư thừa đặc thù của mã giả:** Mã giả IDA Pro chứa nhiều thanh ghi ảo, biến giả (`v1`, `a1`), ép kiểu lồng nhau (`_DWORD`, `LODWORD`) và luồng điều khiển phức tạp sau tối ưu hóa trình biên dịch (`-O1` đến `-O3`).
2. **Xung đột mục tiêu giữa Cấu trúc (Structure) và Khả năng đọc (Readability):** Khi mô hình phải đồng thời khôi phục luồng điều khiển/logic toán học chính xác *và* dự đoán tên hàm/tên biến giàu ngữ nghĩa trong một lần sinh, xác suất sai lệch ngữ nghĩa hoặc lỗi cú pháp tăng mạnh.

### 1.2. Kiến Trúc Hai Pha "Skeleton to Skin"
Bài báo **SK²Decompile** giải quyết bài toán bằng cách tách rời hoàn toàn quá trình dịch ngược thành hai pha tuần tự:

```text
Binary / Stripped O0-O3
        │
        ▼ (IDA Pro / Ghidra)
  Raw Pseudo-Code
        │
        ▼ (Normalization / Anonymization)
  Normalized Pseudo-Code (ida_pseudo_norm)
        │
        ▼ ── Phase 1: "Skeleton" (sk2decompile-struct-6.7b) ──
  Intermediate Representation (IR) — Cấu trúc đúng, tên định danh ẩn danh (func_1, var_1)
        │
        ▼ ── Phase 2: "Skin" (sk2decompile-ident-6.7b) ─────
  Human-Readable Source Code — Tên hàm, biến, hằng số giàu ngữ nghĩa
```

- **Phase 1 — Structure Recovery ("Skeleton", `sk2decompile-struct-6.7b`):**  
  Nhận đầu vào là mã giả IDA đã chuẩn hóa (ẩn danh các định danh), thực hiện tái cấu trúc luồng điều khiển (`if/else`, vòng lặp), kiểu dữ liệu và biểu thức thành một dạng biểu diễn trung gian (*Intermediate Representation — IR*) sạch nhưng giữ định danh trừu tượng (`var_0`, `func_0`).
- **Phase 2 — Identifier Naming ("Skin", `sk2decompile-ident-6.7b`):**  
  Nhận IR từ Phase 1 làm đầu vào và chỉ tập trung suy luận ngữ nghĩa để gán lại tên biến, tên tham số và tên hàm dễ đọc cho con người, đồng thời giữ nguyên bộ khung logic từ Phase 1.

### 1.3. Chuẩn Hóa & Tối Ưu Hóa Bằng Học Tăng Cường (RL)
- **Tiền xử lý dữ liệu (Data Normalization):** Loại bỏ thông tin nhiễu và chuẩn hóa biểu diễn IDA thành `ida_pseudo_norm` trước khi đưa vào Phase 1.
- **Tối ưu hóa bằng Reinforcement Learning (GRPO / RL):** Ở Phase 1, bài báo áp dụng bước tinh chỉnh RL (`pseudo-ir-src-rl`) sử dụng phần thưởng kết hợp giữa độ tương đồng cấu trúc, khả năng biên dịch (*Re-compilation*) và kiểm tra thực thi (*Re-executability*) để ép mô hình giữ vững tính đúng đắn chức năng trước khi chuyển sang Phase 2.

---

## 2. Thiết Kế Thực Nghiệm, Dữ Liệu & Kết Quả Bài Báo Gốc

### 2.1. Dữ Liệu & Cấu Hình Thực Nghiệm Trong Bài Báo
Bài báo đánh giá SK²Decompile trên các bộ benchmark chuẩn và tập mã thực tế biên dịch ở 4 mức tối ưu hóa (`-O0`, `-O1`, `-O2`, `-O3`):
- **HumanEval-C & MBPP-C:** Các hàm thuật toán độc lập kèm bộ unit-test (`assert`) để đo khả năng biên dịch và chạy đúng logic sau khi strip nhị phân.
- **ExeBench & GitHub2025:** Các hàm C lấy từ kho mã nguồn thực tế, có ngữ cảnh struct/macro dự án và định danh phức tạp, phục vụ đánh giá **khả năng đọc (Readability)** và đặt tên định danh.

### 2.2. Hệ Thống Thước Đo (Metrics)
1. **Re-compilation Rate (%):** Tỷ lệ mẫu sau dịch ngược được trình biên dịch `gcc` biên dịch thành công thành object file / binary.
2. **Re-executability Rate (%):** Tỷ lệ mẫu không chỉ biên dịch được mà còn vượt qua toàn bộ unit-test gốc (thước đo vàng về bảo toàn ngữ nghĩa).
3. **R2I (Relative Readability Index):** Thước đo tự động đánh giá chất lượng đặt tên định danh của Phase 2 so với Phase 1 và Ground Truth (trên thang phần trăm, đo mức cải thiện khả năng đọc tương đối).
4. **GPT-Judge Readability (1–5) & Edit Similarity:** Điểm chấm khả năng đọc bởi LLM (thang 5) và độ tương đồng chuỗi/token với mã nguồn gốc.

### 2.3. Kết Quả Công Bố Chính Thức Trong Bài Báo Gốc

| Tập dữ liệu & Mô hình | O0 | O1 | O2 | O3 | Trung bình (AVG) | Ghi chú |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **HumanEval-C — Re-executability (%)** | | | | | | |
| Idioms (Baseline) | — | — | — | — | **29.81%** | Baseline học sâu |
| LLM4Decompile | — | — | — | — | **41.71%** | Baseline end-to-end |
| GPT-5-mini | — | — | — | — | **56.75%** | General LLM |
| **SK²Decompile (Full RL)** | **86.59%** | **70.59%** | **61.31%** | **57.52%** | **69.00%** | Kèm GPT-Judge **4.24 / 5** |
| **MBPP-C — Re-executability (%)** | | | | | | |
| Idioms / LLM4Decompile / GPT-5-mini | — | — | — | — | 24.01% / 43.05% / 47.23% | Các baseline đối chiếu |
| **SK²Decompile (Full RL)** | **69.76%** | **62.33%** | **54.83%** | **51.58%** | **59.63%** | Kèm GPT-Judge **4.12 / 5** |

**Nghiên cứu Ablation trong bài báo gốc trên HumanEval-C:**
- `pseudo-src` (dịch ngược trực tiếp không qua IR trung gian): **~54.86%** Re-executability.
- `pseudo-ir-src` (hai pha Skeleton → Skin, chưa có RL): **63.75%** Re-executability.
- `pseudo-ir-src-rl` (hai pha + tối ưu RL cho Phase 1): **69.00%** Re-executability.
- **Cải thiện Readability (R2I):** Tăng **+18.4%** trên ExeBench và **+29.4%** trên GitHub2025.

---

## 3. Kết Quả Từng Lần EDA (Lần 1, Lần 2, Lần 3)

Trong toàn bộ 3 lần EDA, các notebook được chạy trên hạ tầng Kaggle với nguồn sinh suy luận cố định (ngoại trừ việc chạy lại Phase 2 cho HumanEval-C trên GPU ở Lần 3 sau khi sửa tên hàm & prompt):
- **Tập 1 — Real-world C (880 mẫu):** 220 hàm thực tế (nhiều hàm trích từ mã nguồn hệ thống như MySQL/MariaDB/C-libraries) × 4 mức tối ưu `O0, O1, O2, O3`, suy luận qua [sk2decompile-inference.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2decompile-inference.ipynb) (`max_len = 4096`) và đánh giá bởi [sk2-evaluate-exe-r2i.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-evaluate-exe-r2i.ipynb).
- **Tập 2 — HumanEval-C (567 mẫu):** Toàn bộ hàm HumanEval-C ở 4 mức tối ưu `O0–O3`, suy luận & chấm unit-test bởi [sk2-humaneval-exe.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-humaneval-exe.ipynb).

---

### 3.1. EDA Lần 1 — Tái Lập Cơ Bản (Baseline)

#### Quy trình thiết kế thực nghiệm & Dữ liệu
- Chạy nguyên bản chuỗi suy luận từ mã giả thô `ida_pseudo` (880 mẫu Real-world C) và HumanEval-C (567 mẫu) với các notebook ban đầu.
- Giữ nguyên đầu ra token BPE thô từ tokenizer (`Ġ`, `Ċ`), không khôi phục tên hàm cho unit-test driver trên HumanEval-C, và tính R2I bằng công thức trung bình trực tiếp trên mảng chứa cả các giá trị `0.0` (khi hàm không tạo được AST hợp lệ cho `pycparser`).

#### Kết quả EDA Lần 1
- **Tập 880 mẫu Real-world C:**
  - **Re-compilation:** **15.45%** (`O0: 22.07%`, `O1: 8.29%`, `O2: 13.00%`, `O3: 17.84%`).
  - **R2I Phase 1 / Phase 2:** **7.51 / 5.90** (`O0: 6.49/5.38`, `O1: 13.53/10.85`, `O2: 4.94/2.47`, `O3: 5.15/4.76`) — bị kéo tụt giả tạo do hàng trăm mẫu bằng `0.0`.
  - **Edit Similarity:** **29.42%**.
  - **Phân loại lỗi (880 mẫu):** Phase 1 có `136` lỗi cú pháp + `598` lỗi kiểu/biểu tượng; Phase 2 có `183` lỗi cú pháp + `561` lỗi kiểu; `727` lỗi lan truyền từ Phase 1 sang Phase 2, Phase 2 chỉ tự sửa được `7` mẫu.
- **Tập 567 mẫu HumanEval-C:**
  - **Re-compilation:** **0.71%** (`O0: 1.22%`, `O1: 0.65%`, `O2: 0.73%`, `O3: 0.00%`).
  - **Re-executability:** **0.71%** (chỉ 4/567 mẫu qua test).
  - **Edit Similarity:** **32.79%**.

#### Chẩn đoán nguyên nhân & Hiệu chỉnh sau Lần 1
Qua kiểm tra trực tiếp dữ liệu log ở Lần 1, 4 lỗi hạ tầng đánh giá (evaluation bugs) đã được xác định:
1. **Rác BPE chưa giải mã:** Các ký tự đặc biệt `Ġ` (khoảng trắng) và `Ċ` (xuống dòng) sót lại trong chuỗi đầu ra khiến `gcc` báo lỗi lexical ngay từ dòng đầu.
2. **Lệch tên hàm trên HumanEval-C:** Driver unit-test gọi đúng tên hàm gốc (ví dụ `func0(...)`), trong khi mô hình Phase 2 đổi thành tên mang ngữ nghĩa khác (ví dụ `has_close_elements(...)`), gây lỗi linker `undefined reference` hàng loạt (đẩy Re-exec xuống `0.71%`).
3. **Thiếu thư viện chuẩn C (`STD_HEADERS`)** và cờ GCC chặt chẽ khi biên dịch tách lẻ.
4. **Lỗi thống kê R2I:** Gộp các mẫu `0.0` (lỗi parse `pycparser` vì mã không biên dịch được / thiếu kiểu) vào mẫu số làm méo hoàn toàn chỉ số khả năng đọc của những hàm parse được.

---

### 3.2. EDA Lần 2 — Khắc Phục R2I & Sanitizer v1 (Phát Hiện Thoái Lui Regex)

#### Quy trình thiết kế thực nghiệm & Dữ liệu
- Trên **567 mẫu HumanEval-C**: Viết hàm làm sạch `sanitize_c_code` (gỡ `Ġ`/`Ċ`, loại bỏ markdown fence) và bổ sung bước tự động ép đổi tên hàm định nghĩa đầu tiên về đúng tên hàm test trong driver (`func0`).
- Trên **880 mẫu Real-world C**: Áp dụng cơ chế lọc chỉ tính trung bình R2I trên nhóm mẫu hợp lệ (`sub[sub > 0].mean()`) và thêm quy tắc regex hậu xử lý nhằm tách các từ khóa C dính liền token sau khi giải mã BPE.

#### Kết quả EDA Lần 2
- **Tập 880 mẫu Real-world C:**
  - **Re-compilation:** **11.59%** (`O0: 15.32%`, `O1: 5.53%`, `O2: 9.00%`, `O3: 15.77%`) — **giảm -3.86% so với Lần 1**.
  - **R2I Phase 1 / Phase 2:** **79.38 / 54.56** (`O0: 67.53/62.53`, `O1: 79.76/51.77`, `O2: 100.00/33.33`, `O3: 72.85/67.34`) — phản ánh thực chất chất lượng đặt tên trên tập hàm hợp lệ AST.
  - **Edit Similarity:** **29.42%**.
  - **Phân loại lỗi:** Lỗi cú pháp Phase 1 tăng `136 → 178`, lỗi cú pháp Phase 2 vọt từ **`183 → 270` (+87 mẫu)**; lỗi lan truyền tăng `727 → 760`.
- **Tập 567 mẫu HumanEval-C:**
  - **Re-compilation:** **52.73%** (`O0: 55.49%`, `O1: 55.56%`, `O2: 50.36%`, `O3: 47.79%`) — **tăng vọt +52.02%**.
  - **Re-executability:** **27.51%** (`O0: 40.24%`, `O1: 29.41%`, `O2: 21.17%`, `O3: 14.16%`) — **tăng +26.80%**.
  - **Edit Similarity:** **34.99%**.

#### Chẩn đoán nguyên nhân & Hiệu chỉnh sau Lần 2
- **Phát hiện thoái lui do Regex trên 880 mẫu:** Vòng lặp regex ở Lần 2 dùng biểu thức `\b(kw)([a-zA-Z0-9_])` để tách từ khóa (`int`, `char`, `for`, `return`, `void`...) nhưng không kiểm tra biên từ định danh, dẫn tới **cắt vụn hàng loạt định danh hợp lệ** chứa tiền tố từ khóa: `int32_t` → `int 32_t`, `internal` → `int ernal`, `charset` → `char set`, `return_val` → `return _val`, `format` → `for mat`.
- **Những lỗ hổng còn lại ở Lần 2 cần sửa tiếp cho Lần 3:**
  1. Cần xóa bỏ hoàn toàn vòng lặp regex phá hoại nói trên, chỉ giữ sửa lỗi BPE an toàn và ghép lại từ khóa bị BPE xé rách có kiểm chứng.
  2. Trên Real-world C, nhiều hàm dùng kiểu dữ liệu đặc thù IDA/Hex-Rays/MySQL (`_BYTE`, `_WORD`, `_DWORD`, `_QWORD`, `uchar`, `uint`, `ulong`, `my_bool`) hoặc thiếu khai báo struct/macro dự án nên chết ở lỗi `unknown type name` (508 mẫu ở P2). Cần bổ sung `STD_HEADERS` + cờ tương thích GCC (`-Wno-implicit-function-declaration`, `-Wno-int-conversion`...) và thử nghiệm **Type-Stubbing** (suy diễn kiểu từ `inf_type.py`).
  3. Trên HumanEval-C, còn nhiều lỗi do **tham số trùng tên hàm** (`int func0(int func0)` khi đổi tên hàm), **thiếu dấu ngoặc nhọn `{}`** khi kết thúc suy luận, và đặc biệt chưa đo **tác động thực sự của Phase 2 lên tính đúng đắn** (so sánh trực tiếp Phase 1 IR vs Phase 2 Output).

---

### 3.3. EDA Lần 3 — Safe Sanitizer v2, Type-Stubbing & Ablation Phase 1 vs Phase 2

#### Quy trình thiết kế thực nghiệm & Dữ liệu
Lần chạy 3 giữ nguyên tập dữ liệu kiểm thử (880 Real-world C & 567 HumanEval-C) và thực hiện 4 nâng cấp kỹ thuật trọng tâm:
1. **Trên [sk2-evaluate-exe-r2i.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-evaluate-exe-r2i.ipynb) (CPU, Real-world C — 880 mẫu):**
   - Loại bỏ hoàn toàn regex phá định danh; làm sạch token BPE (`Ġ`/`Ċ`) an toàn ở cả Phase 1 và Phase 2.
   - Bổ sung typedef chuẩn và macro IDA/MySQL vào `STD_HEADERS` (`uchar`, `uint`, `ulong`, `my_bool`, `_BYTE`, `_WORD`, `_DWORD`, `_QWORD`, `bool`) kèm `GCC_COMPAT_FLAGS`.
   - Thêm cột đánh giá song song **`re_comp_type_stubbed`** bằng hàm `generate_type_stubs` (khai thác `inf_type.py` để chèn forward-declaration / struct stub cho các kiểu thiếu khai báo).
2. **Trên [sk2-humaneval-exe.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-humaneval-exe.ipynb) (Kaggle GPU + CPU, HumanEval-C — 567 mẫu):**
   - Chạy lại Phase 2 trên GPU (9 phút 08 giây) và cập nhật `sanitize_c_code` v2 với `SAFE_PREFIX_PATTERN`, hàm `fix_param_shadowing` (tránh đổi nhầm tên tham số trùng `func0`), và `balance_braces` (cân bằng dấu `{}` bị cắt cụt).
   - **Thực hiện thí nghiệm Ablation toàn diện Phase 1 IR vs Phase 2 Output** trên cùng 567 mẫu và phân loại chi tiết ma trận dịch chuyển trạng thái (*transition matrix*: mẫu nào được Phase 2 sửa đúng, mẫu nào bị Phase 2 phá hỏng).

#### Kết quả EDA Lần 3 — Tập 1: 880 Mẫu Real-world C
Trích từ [sk2_metrics_summary.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-eval-r2i/sk2_metrics_summary.csv) và [sk2_error_classification.json](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-eval-r2i/sk2_error_classification.json):

| Mức tối ưu (`opt`) | Re-Comp Strict (%) | Re-Comp Type-Stubbed (%) | Re-Exec (%) | R2I Phase 1 | R2I Phase 2 | Edit Similarity (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | 22.07 | **22.97** | 0.00 | 69.72 | 57.84 | 31.22 |
| **O1** | 8.29 | 8.29 | 0.00 | 74.41 | 59.66 | 30.04 |
| **O2** | 13.00 | 13.00 | 0.00 | 88.89 | 44.44 | 30.43 |
| **O3** | 17.84 | **18.67** | 0.00 | 72.85 | 67.34 | 26.35 |
| **ALL_AVG** | **15.45** | **15.91** | **0.00** | **76.09** | **57.85** | **29.42** |

- **Phân tích lỗi Real-world C (Lần 3):**
  - `phase1_syntax_errors`: giảm xuống **130** (thấp nhất cả 3 lần chạy; Lần 1 là 136, Lần 2 là 178).
  - `phase2_syntax_errors`: giảm mạnh **-91 mẫu**, từ **270 → 179**.
  - `phase2_type_errors`: **565** mẫu (`phase1_type_errors`: 604), phản ánh đúng nút thắt cốt lõi của mã nguồn thực tế đa file (thiếu định nghĩa struct, enum, macro toàn dự án khi biên dịch độc lập từng hàm).
  - `rescued_by_type_stubbing`: **+4 mẫu** được cứu biên dịch thành công (`15.45% → 15.91%`, cải thiện tại `O0` và `O3`).
  - `propagated_errors_p1_to_p2`: **727** mẫu; `fixed_by_phase2`: **7** mẫu; `logic_runtime_errors`: `0` (do tập 880 mẫu Real-world C chỉ có mã nguồn trích xuất chứ không kèm bộ test runner thực thi).

#### Kết quả EDA Lần 3 — Tập 2: 567 Mẫu HumanEval-C & Phát Hiện Trade-off Phase 1 vs Phase 2
Trích từ [sk2_humaneval_metrics.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_metrics.csv), [sk2_humaneval_p1_vs_p2.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_p1_vs_p2.csv) và [sk2_humaneval_error_analysis.json](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_error_analysis.json):

| Mức tối ưu (`opt`) | P1 Re-Comp (%) | P2 Re-Comp (%) | P1 Re-Exec (%) | P2 Re-Exec (%) | P1 Edit Sim (%) | P2 Edit Sim (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | **72.56** | 50.61 | **53.05** | 37.20 | 35.07 | **40.26** |
| **O1** | **75.82** | 56.21 | **39.22** | 35.29 | 31.16 | **33.63** |
| **O2** | **78.83** | 55.47 | **31.39** | 22.63 | 31.81 | **32.85** |
| **O3** | **82.30** | 52.21 | **24.78** | 17.70 | 31.44 | **32.03** |
| **ALL_AVG** | **76.90** | **53.62** | **38.45** | **29.28** | **32.50** | **35.04** |

> [!IMPORTANT]
> **Phát hiện quan trọng nhất của EDA Lần 3 (Readability–Correctness Trade-off):**  
> Ở **Phase 1 IR** (`sk2decompile-struct-6.7b`), mô hình đạt tỷ lệ biên dịch cực cao tới **76.90%** (lên đến **82.30%** ở mức tối ưu `-O3`!) và thực thi đúng **38.45%** (**218 / 567 mẫu** pass unit-test). Tuy nhiên, khi đi qua **Phase 2** (`sk2decompile-ident-6.7b`) để đặt lại tên dễ đọc, `Edit Similarity` tăng từ **32.50% → 35.04%**, nhưng tỷ lệ biên dịch rơi thẳng **-23.28 điểm %** (còn **53.62%**) và tỷ lệ pass unit-test rơi **-9.17 điểm %** (còn **29.28%**, tức **166 / 567 mẫu**).

**Phân tích dịch chuyển lỗi từ Phase 1 sang Phase 2 (567 mẫu HumanEval-C):**

| Nhóm trạng thái / Loại lỗi | Phase 1 (Số mẫu) | Phase 2 (Số mẫu) | Biến động (P1 → P2) |
| :--- | :---: | :---: | :---: |
| **Pass toàn bộ unit-test (`none`)** | **218** | **166** | **-52** (-23.85%) |
| `type_or_symbol_error` (lỗi kiểu / định danh) | 28 | **108** | **+80** (gấp **3.86 lần**) |
| `syntax_error` (lỗi cú pháp) | 51 | **98** | **+47** (gấp **1.92 lần**) |
| `other_compile_error` | 52 | 57 | +5 |
| `assertion_or_abort_error` (sai logic unit-test) | 177 | 114 | -63 *(chuyển thành lỗi compile)* |
| `segfault_error` | 29 | 17 | -12 |
| `infinite_loop_timeout` / `runtime_signal_error` | 8 / 4 | 4 / 3 | -4 / -1 |

**Ma trận chuyển đổi (`transition_stats`):**
- `fixed_compile_by_phase2`: Phase 2 chỉ sửa biên dịch được **10 mẫu** bị lỗi ở Phase 1.
- `broken_compile_by_phase2`: Phase 2 **làm gãy biên dịch tới 142 mẫu** vốn đã biên dịch thành công ở Phase 1!
- `fixed_exec_by_phase2`: Phase 2 chỉ cứu chạy đúng thêm **4 mẫu**.
- `broken_exec_by_phase2`: Phase 2 **phá hỏng mất 56 mẫu** vốn đã PASS toàn bộ unit-test ở Phase 1!

**Kiểm tra mẫu thực tế từ `phase2_failed_examples`:** Nguyên nhân Phase 2 làm gãy mã chuẩn của Phase 1 tập trung vào:
1. **Dính token giữa từ khóa C và tên biến giàu ngữ nghĩa mới sinh:** Ví dụ `intmax`, `returnx`, `elsei`, `elsec`, `gotoL1` — hiện tượng gần như không xảy ra ở Phase 1 vì Phase 1 dùng tên ẩn danh chuẩn hóa (`var_1`).
2. **Đụng độ tên hàm thư viện chuẩn (Symbol Shadowing):** Phase 2 đặt tên biến hoặc tên hàm trung gian trùng với hàm chuẩn trong `<string.h>` / `<stdlib.h>`, ví dụ khai báo biến `int strlen` hoặc tham số `strlen`, gây xung đột kiểu biên dịch.
3. **Thay đổi cấu trúc / làm rơi câu lệnh:** Khi sinh lại toàn bộ thân hàm thay vì chỉ ánh xạ bảng ký hiệu (*symbol table rename*), Phase 2 vô tình cắt bớt điều kiện biên hoặc làm lệch biểu thức logic dẫn tới fail `assert`.

#### Hiệu chỉnh tiếp theo đề xuất sau Lần 3
- Không thay đổi toàn bộ thân hàm ở Phase 2 theo kiểu autoregressive tự do; áp dụng **AST/Regex Token-Guided Naming** (chỉ thay thế định danh `var_i` theo ánh xạ từ điển mà Phase 2 gợi ý, hoặc ràng buộc grammar/post-check với `pycparser`/`gcc`).
- Khắc phục triệt để 3 lỗi suy luận ở [sk2decompile-inference.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2decompile-inference.ipynb) (xem Mục 5).

---

## 4. So Sánh 3 Lần Chạy EDA

### 4.1. Tổng Hợp Tiến Hóa Trên Tập 880 Mẫu Real-World C

| Chỉ số đánh giá | Lần 1 (Baseline) | Lần 2 (R2I Fix + Regex Lỗi) | Lần 3 (Safe Sanitizer + Type-Stub) | Chênh lệch (Lần 3 vs Lần 1) |
| :--- | :---: | :---: | :---: | :---: |
| **Re-Compilation Strict (%)** | 15.45% | 11.59% *(thoái lui)* | **15.45%** | 0.00% *(khôi phục hoàn toàn)* |
| **Re-Comp Type-Stubbed (%)** | — | — | **15.91%** | **+0.46%** (+4 mẫu tại O0, O3) |
| **R2I Phase 1** | 7.51 *(lệch bởi 0.0)* | **79.38** | 76.09 | Phản ánh trung thực |
| **R2I Phase 2 (Readability)** | 5.90 *(lệch bởi 0.0)* | 54.56 | **57.85** | **+3.29** so với Lần 2 |
| **Edit Similarity (%)** | 29.42% | 29.42% | 29.42% | Không đổi (giữ nguyên inference) |
| **Phase 1 Syntax Errors** | 136 | 178 *(tăng do regex)* | **130** *(thấp nhất)* | **-6 mẫu** |
| **Phase 2 Syntax Errors** | 183 | 270 *(bùng phát)* | **179** *(thấp nhất)* | **-4 mẫu** (**-91** vs Lần 2) |
| **Phase 2 Type Errors** | 561 | 508 | 565 | Rào cản thiếu context dự án |

### 4.2. Tổng Hợp Tiến Hóa Trên Tập 567 Mẫu HumanEval-C

| Chỉ số đánh giá | Lần 1 (Raw BPE) | Lần 2 (Sanitized v1) | Lần 3 (P2 v2) | Lần 3 (Phase 1 IR — Ablation) |
| :--- | :---: | :---: | :---: | :---: |
| **Re-Compilation (%)** | 0.71% | 52.73% | **53.62%** | **76.90%** *(O3 đạt 82.30%)* |
| **Re-Executability (%)** | 0.71% | 27.51% | **29.28%** | **38.45%** *(O0 đạt 53.05%)* |
| **O0 / O1 / O2 / O3 Re-Exec** | 1.22 / 0.65 / 0.73 / 0.00 | 40.24 / 29.41 / 21.17 / 14.16 | 37.20 / **35.29** / **22.63** / **17.70** | **53.05 / 39.22 / 31.39 / 24.78** |
| **Edit Similarity (%)** | 32.79% | 34.99% | **35.04%** | 32.50% |

**Nhận xét tổng hợp qua 3 lần chạy:**
1. Trên **HumanEval-C**, chỉ bằng sửa lỗi pipeline đánh giá & hậu xử lý (không đụng tới trọng số mô hình), Re-executability nhảy từ **0.71% (Lần 1) → 27.51% (Lần 2) → 29.28% (Lần 3)** (tăng **+28.57 điểm %**, gấp 41 lần), riêng Phase 1 IR đạt **38.45%**. Ở Lần 3, dù `O0` giảm nhẹ từ `40.24% → 37.20%` do sinh lại dữ liệu Phase 2 mới trên GPU (mang tính xác suất khi sinh token), cả 3 mức tối ưu khó hơn (`O1: 35.29%`, `O2: 22.63%`, `O3: 17.70%`) đều tăng rõ rệt so với Lần 2.
2. Trên **880 mẫu Real-world C**, Lần 2 phát hiện sai lầm nghiêm trọng của regex hậu xử lý thô bạo (`11.59%`), Lần 3 đã xử lý triệt để điểm nghẽn cú pháp (giảm 91 lỗi syntax P2) và nâng `R2I Phase 2` lên `57.85`, chứng minh giới hạn biên dịch ~15.91% hiện tại chủ yếu đến từ ngữ cảnh đa file và cấu hình đầu vào inference.

---

## 5. So Sánh Với Bài Báo Gốc

### 5.1. Bảng Đối Chiếu Định Lượng

| Thước đo & Tập dữ liệu | Bài báo gốc (SK²Decompile RL) | Thực nghiệm EDA Lần 3 (Phase 2) | Thực nghiệm EDA Lần 3 (Phase 1 IR) | Khoảng cách (Gap) |
| :--- | :---: | :---: | :---: | :---: |
| **HumanEval-C Re-Comp (AVG)** | ~85%+ *(giả định từ RL)* | **53.62%** | **76.90%** | -8.1% (P1) / -31.4% (P2) |
| **HumanEval-C Re-Exec (O0)** | **86.59%** | 37.20% | **53.05%** | -33.54% (P1) / -49.39% (P2) |
| **HumanEval-C Re-Exec (O1)** | **70.59%** | 35.29% | **39.22%** | -31.37% (P1) / -35.30% (P2) |
| **HumanEval-C Re-Exec (O2)** | **61.31%** | 22.63% | **31.39%** | -29.92% (P1) / -38.68% (P2) |
| **HumanEval-C Re-Exec (O3)** | **57.52%** | 17.70% | **24.78%** | -32.74% (P1) / -39.82% (P2) |
| **HumanEval-C Re-Exec (AVG)** | **69.00%** *(no-RL: 63.75%)* | **29.28%** | **38.45%** | **-30.55% (P1) / -39.72% (P2)** |
| **Real-world C Re-Comp** | — *(đo trên harness dự án)* | **15.91%** *(Type-stubbed)* | — | Phụ thuộc header dự án |
| **Readability (R2I P2 / GPT)** | +18.4% ExeBench / +29.4% GitHub | **57.85 R2I** *(P1: 76.09)* | 76.09 | Khác thang đo & dữ liệu |

### 5.2. Giải Mã Nguyên Nhân Khoảng Cách (Root Cause Analysis)
Qua kiểm tra trực tiếp mã nguồn [sk2decompile-inference.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2decompile-inference.ipynb) và dữ liệu đầu ra qua 3 lần chạy, khoảng cách giữa thực nghiệm độc lập trên Kaggle và con số công bố của tác giả xuất phát từ **5 nguyên nhân cốt lõi**:

1. **Lệch chuẩn đầu vào (Input Normalization Mismatch) — Tác nhân lớn nhất trên 880 mẫu:**  
   Notebook suy luận đã truyền cột mã giả thô `ida_pseudo` (còn nguyên macro, kiểu Hex-Rays chưa chuẩn hóa) thay vì `ida_pseudo_norm` mà mô hình Phase 1 được huấn luyện.
2. **Lệch Prompt Template & Rác BPE trong `phase1_ir`:**  
   Prompt sử dụng trong notebook (`### Instruction: Decompile...`) khác với định dạng huấn luyện chuẩn của SK²Decompile; đồng thời chuỗi `phase1_ir` truyền sang Phase 2 vẫn giữ nguyên ký tự BPE thô `Ġ`/`Ċ`, làm giảm chất lượng sinh của Phase 2 và gây ra hiện tượng **142 mẫu gãy biên dịch, 56 mẫu gãy thực thi** ở HumanEval-C.
3. **Thiếu bước tinh chỉnh RL (`pseudo-ir-src-rl`) hoặc suy luận Phase 2 chưa bảo toàn AST:**  
   Trong bài báo, chênh lệch từ `pseudo-ir-src` (63.75%) lên `69.00%` đến từ RL, và đặc biệt pipeline của tác giả có hậu xử lý đồng bộ Phase 1 → Phase 2 chặt chẽ hơn. Ở trọng số công khai hiện tại, **Phase 2 đang đánh đổi mạnh tính đúng đắn lấy khả năng đọc** (`38.45% → 29.28%`).
4. **Giới hạn ngữ cảnh (`max_len = 4096`) & phần cứng (`2 × T4`):**  
   Nhiều hàm thực tế dài sau khi dịch ngược ở `-O0`/`-O1` bị cắt cụt ở cuối, tạo lỗi thiếu dấu ngoặc nhọn hoặc biến chưa khai báo.
5. **Khác biệt môi trường biên dịch tách lẻ (Standalone Function Compilation):**  
   Với 880 mẫu Real-world C trích từ kho mã nguồn lớn (MySQL, thư viện hệ thống), việc tách riêng một hàm ra khỏi file `.h`/`.c` gốc tất yếu tạo ra **565 mẫu lỗi `type_or_symbol_error`**. Bài báo gốc đánh giá Readability trên tập này và đánh giá Re-executability trên các benchmark tự chứa (*self-contained*) như HumanEval-C và MBPP-C.

---

## 6. Kết Luận & Hướng Phát Triển

### 6.1. Kết Luận Chính
1. **Hiệu quả thực chất của việc làm sạch & sửa pipeline đánh giá:** Qua 3 lần chạy EDA, bằng việc phân tích đúng nguyên nhân gốc và sửa các lỗi kỹ thuật thuần CPU (loại bỏ `Ġ/Ċ`, khôi phục tên hàm driver, sửa lỗi gộp `0.0` trong R2I, gỡ bỏ regex phá hoại, thêm `STD_HEADERS` và `Type-Stubbing`), hiệu năng đo được trên HumanEval-C đã tăng từ mức gần như bằng không (**0.71%**) lên **29.28% Re-exec** (**53.62% Re-comp**) ở Phase 2, và **38.45% Re-exec** (**76.90% Re-comp**) ở Phase 1. Trên Real-world C, số lỗi cú pháp Phase 2 giảm mạnh từ 270 xuống còn 179 và Re-comp đạt **15.91%** với Type-Stubbing.
2. **Phát hiện quan trọng về kiến trúc hai pha (Phase 1 vs Phase 2 Trade-off):** Phase 1 (`sk2decompile-struct-6.7b`) thực sự mạnh trong việc tái tạo bộ khung cấu trúc và logic biên dịch được (**76.90% Re-comp**, đỉnh **82.30%** tại `-O3`). Ngược lại, việc để Phase 2 (`sk2decompile-ident-6.7b`) tự do sinh lại toàn bộ mã nguồn gây ra thoái lui nghiêm trọng: làm gãy **142 mẫu compile** và **56 mẫu pass unit-test**, khiến `type_or_symbol_error` tăng gần 4 lần (`28 → 108`).
3. **Tính tái lập và giới hạn thực tế:** Dù chưa đạt mức `69.00%` như công bố gốc do lệch chuẩn đầu vào (`ida_pseudo` vs `ida_pseudo_norm`), khác biệt prompt và rò rỉ BPE giữa hai pha, thực nghiệm EDA đã bóc tách chính xác đâu là giới hạn của **pipeline đánh giá**, đâu là giới hạn của **ngữ cảnh đa file**, và đâu là điểm nghẽn trong **cách ghép nối Phase 1 → Phase 2**.

### 6.2. Khuyến Nghị Cho Các Bước Tiếp Theo
1. **Kiến trúc "Safe Skin" (Bảo toàn cấu trúc Phase 1):** Thay vì dùng đầu ra văn bản thô của Phase 2, chỉ sử dụng Phase 2 để trích xuất bảng ánh xạ tên định danh (`var_1 → threshold`, `func_0 → find_max`), sau đó **thay thế có kiểm soát trên cây AST của Phase 1** (kiểm tra trùng từ khóa C, tránh trùng symbol `<string.h>/<stdlib.h>`). Điều này hứa hẹn giữ được mức Re-exec **≥ 38.45%** của Phase 1 trong khi vẫn đạt điểm Readability cao của Phase 2.
2. **Chuẩn hóa lại pipeline suy luận (`sk2decompile-inference.ipynb`):** Sử dụng đúng đầu vào `ida_pseudo_norm`, chuẩn hóa prompt khớp với đặc tả huấn luyện của mô hình, giải mã sạch `Ġ/Ċ` *trước khi* đưa `phase1_ir` vào Phase 2, và thực hiện lại trên GPU để thu hẹp triệt để khoảng cách với `63.75%–69.00%` của bài báo gốc.
3. **Ứng dụng vào bài toán Phân tích Mã độc & Mã bị Rối (Malware / Obfuscation):** Với đặc tính **Phase 1 đạt 82.30% khả năng biên dịch lại ngay cả ở `-O3`**, pha Skeleton hoàn toàn có thể đóng vai trò bước **chuẩn hóa và gỡ rối cấu trúc** trước khi đưa vào các mô hình phân tích ngữ nghĩa hoặc suy luận hành vi mã độc.
