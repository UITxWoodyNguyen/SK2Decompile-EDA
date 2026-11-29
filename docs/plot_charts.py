import matplotlib.pyplot as plt
import numpy as np

# Cấu hình font và phong cách hiển thị
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#cccccc'
plt.rcParams['axes.linewidth'] = 0.8


def autolabel(ax, rects, fontsize=7.5):
    for rect in rects:
        height = rect.get_height()
        if height > 0:
            ax.annotate(
                f'{height:.1f}%',
                xy=(rect.get_x() + rect.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha='center',
                va='bottom',
                fontsize=fontsize,
                fontweight='bold',
            )


# ==========================================
# BIỂU ĐỒ 1: HumanEval-C — Bài báo gốc vs EDA Lần 3 (Phase 1 IR & Phase 2)
# ==========================================
opts = ['-O0', '-O1', '-O2', '-O3', 'ALL_AVG']
x = np.arange(len(opts))
width = 0.20

re_exe_paper = [86.59, 70.59, 61.31, 57.52, 69.00]
p1_re_comp = [72.56, 75.82, 78.83, 82.30, 76.90]
p1_re_exe = [53.05, 39.22, 31.39, 24.78, 38.45]
p2_re_exe = [37.20, 35.29, 22.63, 17.70, 29.28]

fig, ax = plt.subplots(figsize=(12, 6), dpi=300)

rects1 = ax.bar(x - 1.5 * width, re_exe_paper, width, label='Bài báo gốc (Full RL) - Re-exec', color='#d97706', alpha=0.92)
rects2 = ax.bar(x - 0.5 * width, p1_re_comp, width, label='EDA Lần 3 - Phase 1 IR Re-comp', color='#0f766e', alpha=0.90)
rects3 = ax.bar(x + 0.5 * width, p1_re_exe, width, label='EDA Lần 3 - Phase 1 IR Re-exec', color='#2ca02c', alpha=0.90)
rects4 = ax.bar(x + 1.5 * width, p2_re_exe, width, label='EDA Lần 3 - Phase 2 Re-exec', color='#1e3a8a', alpha=0.90)

ax.set_ylabel('Tỷ lệ thành công (%)', fontsize=12, fontweight='bold')
ax.set_title(
    'HumanEval-C (567 mẫu): Bài báo gốc vs. EDA Lần 3 (Phase 1 IR vs Phase 2)',
    fontsize=13,
    fontweight='bold',
    pad=15,
)
ax.set_xticks(x)
ax.set_xticklabels(opts, fontsize=11, fontweight='bold')
ax.legend(fontsize=9.5, loc='upper right', framealpha=0.95)
ax.grid(axis='y', linestyle='--', alpha=0.5)
ax.set_ylim(0, 102)

autolabel(ax, rects1)
autolabel(ax, rects2)
autolabel(ax, rects3)
autolabel(ax, rects4)

plt.tight_layout()
plt.savefig('humaneval_comparison_chart.png', dpi=300)
print("Đã lưu biểu đồ 1: humaneval_comparison_chart.png")
plt.close()

# ==========================================
# BIỂU ĐỒ 2: Phân bố lỗi & Lan truyền lỗi giữa Pha 1 và Pha 2 (880 mẫu Real-world C — EDA Lần 3)
# ==========================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=300)

categories = [
    'Lỗi cú pháp\n(Syntax Error)',
    'Lỗi kiểu & Định danh\n(Type/Symbol Error)',
    'Biên dịch thành công\n(Compilation Strict)',
]
# Từ sk2_error_classification.json (880 mẫu, Lần 3):
# P1: 130 syntax, 604 type -> 146 còn lại; P2: 179 syntax, 565 type -> 136 biên dịch thành công (15.45%), Stubbed: 140 (15.91%)
phase1_counts = [130, 604, 146]
phase2_counts = [179, 565, 136]

x_cat = np.arange(len(categories))
w = 0.35

ax1.bar(x_cat - w / 2, phase1_counts, w, label='Phase 1 (Structure IR)', color='#0f766e', alpha=0.88)
ax1.bar(x_cat + w / 2, phase2_counts, w, label='Phase 2 (Identifier Skin)', color='#1e3a8a', alpha=0.88)

ax1.set_ylabel('Số lượng mẫu (trên tổng 880)', fontsize=11, fontweight='bold')
ax1.set_title('Real-world C (Lần 3): Phân bố lỗi Phase 1 vs Phase 2', fontsize=12, fontweight='bold')
ax1.set_xticks(x_cat)
ax1.set_xticklabels(categories, fontsize=10)
ax1.legend(fontsize=10)
ax1.grid(axis='y', linestyle='--', alpha=0.5)

for i in range(len(categories)):
    ax1.annotate(f'{phase1_counts[i]}', xy=(x_cat[i] - w / 2, phase1_counts[i]), xytext=(0, 3), textcoords="offset points", ha='center', fontweight='bold')
    ax1.annotate(f'{phase2_counts[i]}', xy=(x_cat[i] + w / 2, phase2_counts[i]), xytext=(0, 3), textcoords="offset points", ha='center', fontweight='bold')

labels_prop = [
    'Lan truyền sang Phase 2\n(Propagated: 727 ca - 99.05%)',
    'Phase 2 tự sửa được\n(Fixed: 7 ca - 0.95%)',
]
sizes_prop = [727, 7]
colors_prop = ['#ef4444', '#38bdf8']
explode = (0, 0.15)

ax2.pie(
    sizes_prop,
    explode=explode,
    labels=labels_prop,
    colors=colors_prop,
    autopct='%1.2f%%',
    shadow=True,
    startangle=140,
    textprops={'fontsize': 10, 'weight': 'bold'},
)
ax2.set_title('Lan truyền lỗi P1 → P2 trên 880 mẫu (Lần 3)\n(+4 ca được cứu bởi Type-Stubbing: 15.45% → 15.91%)', fontsize=11.5, fontweight='bold')

plt.tight_layout()
plt.savefig('sk2_error_propagation_chart.png', dpi=300)
print("Đã lưu biểu đồ 2: sk2_error_propagation_chart.png")
plt.close()

# ==========================================
# BIỂU ĐỒ 3: Tiến hóa 3 lần EDA & Dịch chuyển lỗi P1 -> P2 (HumanEval-C)
# ==========================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=300)

runs = ['Lần 1\n(Baseline)', 'Lần 2\n(Sanitizer v1)', 'Lần 3 P2\n(Safe v2)', 'Lần 3 P1\n(Skeleton IR)']
he_comp = [0.71, 52.73, 53.62, 76.90]
he_exec = [0.71, 27.51, 29.28, 38.45]
xr = np.arange(len(runs))
wr = 0.34

b1 = ax1.bar(xr - wr / 2, he_comp, wr, label='Re-compilation (%)', color='#3b82f6', alpha=0.9)
b2 = ax1.bar(xr + wr / 2, he_exec, wr, label='Re-executability (%)', color='#10b981', alpha=0.9)
ax1.set_xticks(xr)
ax1.set_xticklabels(runs, fontsize=10, fontweight='bold')
ax1.set_ylabel('Tỷ lệ (%)', fontsize=11, fontweight='bold')
ax1.set_title('Tiến hóa HumanEval-C qua 3 lần chạy EDA', fontsize=12, fontweight='bold')
ax1.set_ylim(0, 90)
ax1.legend(fontsize=9.5)
ax1.grid(axis='y', linestyle='--', alpha=0.5)
autolabel(ax1, b1, fontsize=8.5)
autolabel(ax1, b2, fontsize=8.5)

err_cats = ['PASS\n(none)', 'Type/\nSymbol', 'Syntax\nError', 'Other\nCompile', 'Assert/\nAbort', 'Segfault/\nSignal']
p1_errs = [218, 28, 51, 52, 177, 41]
p2_errs = [166, 108, 98, 57, 114, 24]
xe = np.arange(len(err_cats))

e1 = ax2.bar(xe - wr / 2, p1_errs, wr, label='Phase 1 IR', color='#0f766e', alpha=0.9)
e2 = ax2.bar(xe + wr / 2, p2_errs, wr, label='Phase 2 Output', color='#dc2626', alpha=0.85)
ax2.set_xticks(xe)
ax2.set_xticklabels(err_cats, fontsize=9.5, fontweight='bold')
ax2.set_ylabel('Số mẫu (tổng 567)', fontsize=11, fontweight='bold')
ax2.set_title('Dịch chuyển lỗi Phase 1 → Phase 2 (HumanEval-C)\n[Broken Compile: 142 | Broken Exec: 56]', fontsize=11.5, fontweight='bold')
ax2.set_ylim(0, 245)
ax2.legend(fontsize=9.5)
ax2.grid(axis='y', linestyle='--', alpha=0.5)

for i in range(len(err_cats)):
    ax2.annotate(f'{p1_errs[i]}', xy=(xe[i] - wr / 2, p1_errs[i]), xytext=(0, 3), textcoords="offset points", ha='center', fontsize=8.5, fontweight='bold')
    ax2.annotate(f'{p2_errs[i]}', xy=(xe[i] + wr / 2, p2_errs[i]), xytext=(0, 3), textcoords="offset points", ha='center', fontsize=8.5, fontweight='bold')

plt.tight_layout()
plt.savefig('eda_runs_progression_and_ablation.png', dpi=300)
print("Đã lưu biểu đồ 3: eda_runs_progression_and_ablation.png")
plt.close()
