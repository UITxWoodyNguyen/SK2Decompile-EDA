# SK²Decompile: Independent Replication & 3-Iteration EDA Benchmark

[![Paper](https://img.shields.io/badge/arXiv-2509.22114-b31b1b.svg)](https://arxiv.org/abs/2509.22114)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![vLLM](https://img.shields.io/badge/vLLM-0.34.0-orange.svg)](https://github.com/vllm-project/vllm)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-red.svg)](https://pytorch.org/)
[![Hardware](https://img.shields.io/badge/GPU-2x%20NVIDIA%20Tesla%20T4%20(32GB)-green.svg)](https://www.kaggle.com/)
[![Institution](https://img.shields.io/badge/Institution-UIT%20%7C%20VNU--HCM-005696.svg)](https://www.uit.edu.vn/)

Thư mục nghiên cứu thực nghiệm độc lập, tái lập và đánh giá qua **3 lần chạy EDA** đối với mô hình biên dịch ngược nhị phân hai pha **SK²Decompile** (*Tan et al., arXiv:2509.22114: "LLM-based Two-Phase Binary Decompilation from Skeleton to Skin"*), phục vụ nghiên cứu phân tích mã độc và an toàn nhị phân tại Trường Đại học Công nghệ Thông tin – ĐHQG-HCM (UIT).

---

## 📌 MỤC LỤC
1. [Tổng quan Kiến trúc SK²Decompile](#-tổng-quan-kiến-trúc-sk2decompile)
2. [Tiến hóa Qua 3 Lần Chạy EDA (Run 1 → Run 2 → Run 3)](#-tiến-hóa-qua-3-lần-chạy-eda-run-1--run-2--run-3)
3. [Kết quả Mới Nhất (EDA Lần 3) & Ablation Phase 1 vs Phase 2](#-kết-quả-mới-nhất-eda-lần-3--ablation-phase-1-vs-phase-2)
   * [Bảng 1: Tập Dự án C Thực tế (880 mẫu)](#bảng-1-tập-dự-án-c-thực-tế-880-mẫu-eda-lần-3)
   * [Bảng 2: Benchmark HumanEval-C (567 mẫu — Ablation P1 vs P2)](#bảng-2-benchmark-humaneval-c-567-mẫu--ablation-p1-vs-p2)
   * [Đối chiếu với Bài báo Gốc (Gap Analysis)](#đối-chiếu-với-bài-báo-gốc-gap-analysis)
4. [Cấu trúc Thư mục Repository (`SK2Decompile-EDA`)](#-cấu-trúc-thư-mục-repository-sk2decompile-eda)
5. [Hướng dẫn Tái lập Thực nghiệm](#-hướng-dẫn-tái-lập-thực-nghiệm)
6. [Hệ thống Báo cáo 6 Phần & Slide Trình chiếu](#-hệ-thống-báo-cáo-6-phần--slide-trình-chiếu)
7. [Trích dẫn & Tài liệu Tham khảo](#-trích-dẫn--tài-liệu-tham-khảo)

---

## 🔍 TỔNG QUAN KIẾN TRÚC SK²DECOMPILE

**SK²Decompile** phân tách quá trình dịch ngược thành hai pha tuần tự trên nền mã giả IDA đã chuẩn hóa (`ida_pseudo_norm`):
1. **Phase 1 — Structure Recovery ("Skeleton", `sk2decompile-struct-6.7b`):** Tái tạo luồng điều khiển và cấu trúc thành biểu diễn trung gian (IR) với định danh ẩn danh (`var_0`, `func_0`), được tối ưu bằng Reinforcement Learning (RL).
2. **Phase 2 — Identifier Naming ("Skin", `sk2decompile-ident-6.7b`):** Chuyển đổi IR thành mã nguồn C giàu ngữ nghĩa định danh cho con người (*Readability*).

---

## 🛠️ TIẾN HÓA QUA 3 LẦN CHẠY EDA (RUN 1 → RUN 2 → RUN 3)

| Vòng EDA | Thay đổi & Can thiệp chính | Real-world C (880) Re-Comp / R2I (P1 / P2) | HumanEval-C (567) Re-Comp / Re-Exec | Phát hiện then chốt |
| :--- | :--- | :---: | :---: | :--- |
| **Lần 1 (Baseline)** | Chạy nguyên bản; còn rác BPE `Ġ/Ċ`, chưa khôi phục `func0`, R2I gộp `0.0` | `15.45%` \| `7.51 / 5.90` | `0.71%` / `0.71%` | Lỗi pipeline đánh giá che lấp năng lực thật của mô hình |
| **Lần 2 (Sanitizer v1)** | Lọc `sub[sub>0].mean()`, khôi phục `func0`, thêm regex tách từ khóa | `11.59%` \| `79.38 / 54.56` | `52.73%` / `27.51%` | HumanEval tăng vọt, nhưng regex `\b(kw)` cắt hỏng `int32_t`, `internal` (+87 syntax err P2) |
| **Lần 3 (Safe v2 + Stub + Ablation)** | Bỏ regex phá hoại, thêm `STD_HEADERS` + `Type-Stubbing`, `fix_param_shadowing`, `balance_braces`, đo **P1 vs P2** | **`15.45%`** *(**`15.91%` Stubbed**)* \| `76.09 / 57.85` | P2: **`53.62%` / `29.28%`**<br>P1: **`76.90%` / `38.45%`** | Syntax P2 Real-world giảm **-91 ca** (`270→179`); phát hiện Phase 2 **làm gãy 142 compile & 56 exec** của Phase 1 |

---

## 📊 KẾT QUẢ MỚI NHẤT (EDA LẦN 3) & ABLATION PHASE 1 VS PHASE 2

### Bảng 1: Tập Dự án C Thực tế (880 mẫu — EDA Lần 3)
*Nguồn dữ liệu:* [sk2_metrics_summary.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-eval-r2i/sk2_metrics_summary.csv) | [sk2_error_classification.json](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-eval-r2i/sk2_error_classification.json) | [r2i_results_results.txt](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-eval-r2i/r2i_results_results.txt)

| Opt | Re-Comp Strict (%) | Re-Comp Type-Stubbed (%) | Re-Exec (%) | R2I Phase 1 | R2I Phase 2 (Readability) | Edit Similarity (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | 22.07 | **22.97** | N/A* | 69.72 | 57.84 | 31.22 |
| **O1** | 8.29 | 8.29 | N/A* | 74.41 | 59.66 | 30.04 |
| **O2** | 13.00 | 13.00 | N/A* | 88.89 | 44.44 | 30.43 |
| **O3** | 17.84 | **18.67** | N/A* | 72.85 | 67.34 | 26.35 |
| **ALL_AVG** | **15.45** | **15.91** *(+4 rescued)* | **N/A\*** | **76.09** | **57.85** | **29.42** |

*\*Ghi chú: 880 mẫu trích lẻ từ dự án lớn (thiếu header/struct và không kèm unit-test) nên 565 ca ở Phase 2 rơi vào `type_or_symbol_error`; lỗi cú pháp Phase 1 giảm còn `130` và Phase 2 còn `179`.*

---

### Bảng 2: Benchmark HumanEval-C (567 mẫu — Ablation P1 vs P2)
*Nguồn dữ liệu:* [sk2_humaneval_metrics.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_metrics.csv) | [sk2_humaneval_p1_vs_p2.csv](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_p1_vs_p2.csv) | [sk2_humaneval_error_analysis.json](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/run-result/sk2-humaneval/sk2_humaneval_error_analysis.json)

| Opt | P1 Re-Comp (%) | P2 Re-Comp (%) | P1 Re-Exec (%) | P2 Re-Exec (%) | P1 Edit Sim (%) | P2 Edit Sim (%) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **O0** | **72.56** | 50.61 | **53.05** | 37.20 | 35.07 | **40.26** |
| **O1** | **75.82** | 56.21 | **39.22** | 35.29 | 31.16 | **33.63** |
| **O2** | **78.83** | 55.47 | **31.39** | 22.63 | 31.81 | **32.85** |
| **O3** | **82.30** | 52.21 | **24.78** | 17.70 | 31.44 | **32.03** |
| **ALL_AVG** | **76.90** | **53.62** | **38.45** *(218 pass)* | **29.28** *(166 pass)* | 32.50 | **35.04** |

> **Phát hiện Nghịch lý Readability–Correctness:** Dù Phase 2 nâng `Edit Similarity` (`32.50% → 35.04%`), Phase 2 tự do **làm gãy biên dịch 142 mẫu** (chỉ sửa được 10) và **làm hỏng unit-test 56 mẫu đã pass ở Phase 1** (chỉ cứu được 4), khiến `type_or_symbol_error` tăng gần 4× (`28 → 108`) và `syntax_error` tăng gần 2× (`51 → 98`) do dính token (`intmax`, `returnx`, `elsei`, `elsec`, `gotoL1`) và đụng độ tên chuẩn như `strlen`.

---

### Đối chiếu với Bài báo Gốc (Gap Analysis)

| Chỉ số HumanEval-C | Bài báo gốc (Full RL) | EDA Lần 3 — Phase 1 IR | EDA Lần 3 — Phase 2 | Gap (P1 / P2) & Nguyên nhân gốc |
| :--- | :---: | :---: | :---: | :--- |
| **Re-exec (`-O0`)** | **86.59%** | 53.05% | 37.20% | -33.54% / -49.39% |
| **Re-exec (`-O1`)** | **70.59%** | 39.22% | 35.29% | -31.37% / -35.30% |
| **Re-exec (`-O2`)** | **61.31%** | 31.39% | 22.63% | -29.92% / -38.68% |
| **Re-exec (`-O3`)** | **57.52%** | 24.78% | 17.70% | -32.74% / -39.82% |
| **Re-exec (`AVG`)** | **69.00%** *(no-RL: 63.75%)* | **38.45%** | **29.28%** | Lệch `ida_pseudo` vs `ida_pseudo_norm`, lệch prompt, rò rỉ `Ġ/Ċ`, `max_len=4096` & phá hủy AST ở P2 |

---

## 📂 CẤU TRÚC THƯ MỤC REPOSITORY (`SK2Decompile-EDA`)

```text
SK2Decompile-EDA/
├── README.md                                       # Tài liệu tổng quan & kết quả 3 lần EDA
├── docs/                                           # Hệ thống báo cáo 6 phần, slide & script vẽ biểu đồ
│   ├── BaoCao_ThucNghiem_SK2Decompile.html         # Báo cáo HTML sẵn sàng xuất PDF + biểu đồ SVG
│   ├── BaoCao_ThucNghiem_SK2Decompile.md           # Báo cáo Markdown chi tiết theo cấu trúc 6 phần
│   ├── BaoCao_ThucNghiem_SK2Decompile.tex          # Mã nguồn LaTeX báo cáo khoa học
│   ├── Slide_BaoCao_SK2Decompile.html              # Slide trình chiếu 14 slide tương tác (←/→)
│   ├── Slide_BaoCao_SK2Decompile.md                # Nội dung 14 slide dạng Markdown
│   └── plot_charts.py                              # Script vẽ biểu đồ so sánh 3 lần chạy & P1 vs P2
├── notebook/                                       # Jupyter Notebooks thực nghiệm Kaggle
│   ├── sk2decompile-inference.ipynb                # Pipeline suy luận 2 pha (2x NVIDIA T4, max_len=4096)
│   ├── sk2-evaluate-exe-r2i.ipynb                  # Đánh giá 880 mẫu Real-world C (Safe Sanitizer + Type-Stub)
│   └── sk2-humaneval-exe.ipynb                     # Đánh giá 567 mẫu HumanEval-C & Ablation P1 vs P2
├── dataset/                                        # Dữ liệu đầu vào & đầu ra suy luận trung gian
│   ├── llm4binary-subset/                          # Subset 1000 hàm C thực tế
│   └── sk2-outputs/                                # Logs tài nguyên & file JSONL IR / C đầu ra
└── run-result/                                     # Kết quả định lượng Lần 3
    ├── sk2-eval-r2i/                               # Kết quả 880 mẫu Real-world C
    │   ├── sk2_metrics_summary.csv                 # Chỉ số tổng hợp gồm re_comp_type_stubbed
    │   ├── sk2_error_classification.json           # Phân loại lỗi & rescued_by_type_stubbing
    │   └── r2i_results_results.txt                 # Điểm R2I P1/P2 theo từng mức O0–O3
    └── sk2-humaneval/                              # Kết quả 567 mẫu HumanEval-C
        ├── sk2_humaneval_metrics.csv               # Kết quả Phase 2 Lần 3
        ├── sk2_humaneval_p1_vs_p2.csv              # Bảng đối chiếu Ablation Phase 1 IR vs Phase 2
        ├── sk2_humaneval_error_analysis.json       # Phân loại lỗi & transition_stats (142 broken compile / 56 broken exec)
        ├── sk2_humaneval_recovered.jsonl           # Mã nguồn khôi phục kèm test harness
        ├── he_phase1.jsonl                         # Mã IR sau Phase 1
        ├── run_phase1.py                           # Script suy luận Phase 1
        └── run_phase2.py                           # Script suy luận Phase 2
```

---

## 🚀 HƯỚNG DẪN TÁI LẬP THỰC NGHIỆM

1. **Suy luận GPU (`2 × NVIDIA T4`):** Chạy [sk2decompile-inference.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2decompile-inference.ipynb) với `vLLM` (FP16, `tensor_parallel_size=2`). *(Khuyến nghị chuẩn hóa đầu vào về `ida_pseudo_norm` và giải mã sạch `Ġ/Ċ` trước Phase 2).*
2. **Đánh giá 880 mẫu Real-world C (CPU):** Chạy [sk2-evaluate-exe-r2i.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-evaluate-exe-r2i.ipynb) với Safe Sanitizer, `STD_HEADERS` + `GCC_COMPAT_FLAGS`, `generate_type_stubs` (`inf_type.py`) và lọc `sub[sub > 0].mean()` cho R2I.
3. **Đánh giá 567 mẫu HumanEval-C & Ablation P1 vs P2:** Chạy [sk2-humaneval-exe.ipynb](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/notebook/sk2-humaneval-exe.ipynb) (Phase 2 GPU + CPU GCC unit-test cho cả Phase 1 IR và Phase 2).

---

## 📑 HỆ THỐNG BÁO CÁO 6 PHẦN & SLIDE TRÌNH CHIẾU

| Tài liệu | Định dạng | Đường dẫn tệp | Mô tả nội dung |
| :--- | :---: | :---: | :--- |
| **Báo cáo HTML/PDF** | HTML / PDF | [BaoCao_ThucNghiem_SK2Decompile.html](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/BaoCao_ThucNghiem_SK2Decompile.html) | Báo cáo 6 phần đầy đủ, 3 biểu đồ SVG, sẵn sàng in PDF A4 |
| **Báo cáo Kỹ thuật** | Markdown | [BaoCao_ThucNghiem_SK2Decompile.md](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/BaoCao_ThucNghiem_SK2Decompile.md) | Báo cáo 6 phần chi tiết định dạng Markdown |
| **Báo cáo LaTeX** | LaTeX | [BaoCao_ThucNghiem_SK2Decompile.tex](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/BaoCao_ThucNghiem_SK2Decompile.tex) | Tài liệu LaTeX chuẩn `booktabs` cho 3 lần chạy EDA |
| **Slide Thuyết trình** | HTML Slides | [Slide_BaoCao_SK2Decompile.html](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/Slide_BaoCao_SK2Decompile.html) | 14 slide tương tác theo cấu trúc 6 phần (`←`/`→`, nút xuất PDF) |
| **Kịch bản Slide** | Markdown | [Slide_BaoCao_SK2Decompile.md](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/Slide_BaoCao_SK2Decompile.md) | Nội dung 14 slide định dạng Marp/Markdown |
| **Script Vẽ Biểu đồ** | Python | [plot_charts.py](file:///d:/UIT/Malw-Obf-LLM/SK2Decompile-EDA/docs/plot_charts.py) | Sinh 3 biểu đồ PNG 300 DPI từ số liệu Lần 1–3 |

---

## 📚 TRÍCH DẪN & TÀI LIỆU THAM KHẢO

1. **SK²Decompile:** Hanzhuo Tan et al. *"SK²Decompile: LLM-based Two-Phase Binary Decompilation from Skeleton to Skin."* arXiv:2509.22114.
2. **LLM4Decompile:** Ningke Li et al. *"LLM4Decompile: Decompiling Binary Code with Large Language Models."* EMNLP 2024.
3. **ExeBench:** Armengol-Estapé et al. *"ExeBench: An Industrial-Scale Dataset for Execution-Based Evaluation of Code Models."* NeurIPS 2022.
