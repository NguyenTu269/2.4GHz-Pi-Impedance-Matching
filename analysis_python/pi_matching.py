import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import skrf as rf


def load_usimmics_smith_csv(csv_path: str, z0: float = 50.0) -> rf.Network:
    """Đọc file CSV xuất từ đồ thị Smith của uSimmics 5.9 và tạo đối tượng scikit-rf Network."""
    with open(csv_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    header = lines[0]
    sep = ";" if ";" in header else ","

    freqs_hz = []
    s11_vals = []

    for line in lines[1:]:
        parts = [p.strip() for p in line.split(sep)]
        freqs_hz.append(float(parts[0]))
        if len(parts) >= 3:
            # Định dạng 3 cột: frequency ; Re(S[1,1]) ; Im(S[1,1])
            s_complex = float(parts[1]) + 1j * float(parts[2])
        else:
            # Định dạng 2 cột: frequency ; a+bj
            c_str = parts[1].replace(" ", "").replace("i", "j")
            s_complex = complex(c_str)
        s11_vals.append(s_complex)

    freq_obj = rf.Frequency.from_f(np.array(freqs_hz), unit="hz")
    s_matrix = np.array(s11_vals, dtype=complex).reshape(-1, 1, 1)
    return rf.Network(frequency=freq_obj, s=s_matrix, z0=z0)


# ==============================================================================
# 1. NẠP DỮ LIỆU TỪ uSIMMICS 5.9 VÀ XUẤT FILE TOUCHSTONE (.s1p)
# ==============================================================================
ntw = load_usimmics_smith_csv("s11_smith.csv", z0=50.0)
ntw.frequency.unit = "ghz"

# Tự động lưu thành file Touchstone .s1p chuẩn quốc tế để lưu trữ / chia sẻ
ntw.write_touchstone("pi_matching_2v4GHz")  # Tạo file pi_matching_2v4GHz.s1p

freq_ghz = ntw.frequency.f_scaled
s11_complex = ntw.s[:, 0, 0]
s11_db = ntw.s_db[:, 0, 0]
vswr = ntw.s_vswr[:, 0, 0]
z_in = ntw.z[:, 0, 0]

# ==============================================================================
# 2. TÍNH TOÁN CÁC THÔNG SỐ KỸ THUẬT CHÍNH
# ==============================================================================
idx_min = int(np.argmin(s11_db))
f0 = freq_ghz[idx_min]
s11_min = s11_db[idx_min]
vswr_min = vswr[idx_min]
zin_f0 = z_in[idx_min]

# Nội suy tuyến tính tìm tần số cắt dưới fL và cắt trên fH tại ngưỡng -10 dB
threshold_db = -10.0
below_indices = np.where(s11_db <= threshold_db)[0]

if len(below_indices) > 1:
    i_left = below_indices[0]
    i_right = below_indices[-1]
    fL = np.interp(
        threshold_db,
        [s11_db[i_left], s11_db[i_left - 1]],
        [freq_ghz[i_left], freq_ghz[i_left - 1]],
    )
    fH = np.interp(
        threshold_db,
        [s11_db[i_right], s11_db[i_right + 1]],
        [freq_ghz[i_right], freq_ghz[i_right + 1]],
    )
    bw_mhz = (fH - fL) * 1000.0
    fbw_pct = (bw_mhz / (f0 * 1000.0)) * 100.0
else:
    fL = fH = bw_mhz = fbw_pct = np.nan

# Đánh giá riêng trong băng tần ISM 2.4 GHz (2.400 - 2.4835 GHz)
ism_low, ism_high = 2.400, 2.4835
ism_mask = (freq_ghz >= ism_low) & (freq_ghz <= ism_high)
s11_ism_worst = np.max(s11_db[ism_mask])
vswr_ism_worst = np.max(vswr[ism_mask])
s11_at_240 = np.interp(2.400, freq_ghz, s11_db)
s11_at_248 = np.interp(2.4835, freq_ghz, s11_db)

print("=" * 62)
print("BÁO CÁO PHÂN TÍCH MẠCH PHỐI HỢP TRỞ KHÁNG PI 2.4 GHz")
print("=" * 62)
print(f"Tần số cộng hưởng (f0)       : {f0:.4f} GHz")
print(f"Suy hao phản xạ cực tiểu     : {s11_min:.2f} dB")
print(f"VSWR cực tiểu tại f0         : {vswr_min:.3f}")
print(f"Trở kháng vào Zin tại f0     : {zin_f0.real:.2f} + j({zin_f0.imag:.2f}) Ohm")
print("-" * 62)
print(f"Dải tần đạt chuẩn <= -10 dB  : {fL:.4f} GHz -> {fH:.4f} GHz")
print(f"Băng thông tuyệt đối (-10dB) : {bw_mhz:.1f} MHz")
print(f"Băng thông tương đối (FBW)   : {fbw_pct:.2f} %")
print("-" * 62)
print(f"|S11| tại biên 2.4000 GHz    : {s11_at_240:.2f} dB")
print(f"|S11| tại biên 2.4835 GHz    : {s11_at_248:.2f} dB")
print(f"|S11| xấu nhất băng ISM      : {s11_ism_worst:.2f} dB (VSWR = {vswr_ism_worst:.3f})")
print("=" * 62)

# ==============================================================================
# 3. VẼ BỘ 3 ĐỒ THỊ BÁO CÁO CHẤT LƯỢNG CAO (300 DPI)
# ==============================================================================
plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.linestyle": "--",
    "grid.alpha": 0.45,
})

fig = plt.figure(figsize=(14, 7.5), constrained_layout=True)
gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1.0])

ax_s11 = fig.add_subplot(gs[0, 0])
ax_vswr = fig.add_subplot(gs[1, 0], sharex=ax_s11)
ax_smith = fig.add_subplot(gs[:, 1])

# --- Đồ thị 1: Return Loss |S11| (dB) ---
ax_s11.plot(freq_ghz, s11_db, color="#0B5394", linewidth=2.0, label=r"$|S_{1,1}|$ (dB)")
ax_s11.axhline(threshold_db, color="#CC0000", linestyle="--", linewidth=1.3, label="Ngưỡng chuẩn -10 dB")
ax_s11.axvspan(ism_low, ism_high, color="#38761D", alpha=0.14, label="Băng ISM (2.40–2.4835 GHz)")

if not np.isnan(bw_mhz):
    band_mask = (freq_ghz >= fL) & (freq_ghz <= fH)
    ax_s11.fill_between(
        freq_ghz[band_mask], s11_db[band_mask], threshold_db,
        color="#3D85C6", alpha=0.20, label=f"Băng thông -10 dB ({bw_mhz:.0f} MHz)"
    )
    ax_s11.plot([fL, fH], [threshold_db, threshold_db], "ro", markersize=5)

ax_s11.plot(f0, s11_min, "ko", markersize=6)
ax_s11.annotate(
    f"$f_0$ = {f0:.2f} GHz\n$|S_{{1,1}}|$ = {s11_min:.1f} dB",
    xy=(f0, s11_min),
    xytext=(f0 + 0.25, s11_min + 2.5),
    arrowprops=dict(arrowstyle="->", color="black", lw=1.0),
    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#666666", lw=0.8),
)
ax_s11.set_title("Đáp ứng suy hao phản xạ $|S_{1,1}|$ theo tần số")
ax_s11.set_ylabel("Magnitude (dB)")
ax_s11.set_ylim(-30, 2)
ax_s11.set_xlim(1.0, 3.5)
ax_s11.legend(loc="lower right", fontsize=8.5, framealpha=0.92)

# --- Đồ thị 2: VSWR ---
vswr_limit = (1 + 10 ** (-10 / 20)) / (1 - 10 ** (-10 / 20))
ax_vswr.plot(freq_ghz, vswr, color="#B45F06", linewidth=2.0, label="VSWR")
ax_vswr.axhline(vswr_limit, color="#CC0000", linestyle="--", linewidth=1.3, label="Ngưỡng VSWR = 1.925 (-10 dB)")
ax_vswr.axvspan(ism_low, ism_high, color="#38761D", alpha=0.14)
ax_vswr.plot(f0, vswr_min, "ko", markersize=6)
ax_vswr.annotate(
    f"VSWR min = {vswr_min:.2f}\ntại {f0:.2f} GHz",
    xy=(f0, vswr_min),
    xytext=(f0 + 0.25, vswr_min + 1.4),
    arrowprops=dict(arrowstyle="->", color="black", lw=1.0),
    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#666666", lw=0.8),
)
ax_vswr.set_title("Tỷ số sóng đứng điện áp (VSWR)")
ax_vswr.set_xlabel("Tần số (GHz)")
ax_vswr.set_ylabel("VSWR")
ax_vswr.set_ylim(1.0, 6.0)
ax_vswr.legend(loc="upper right", fontsize=8.5, framealpha=0.92)

# --- Đồ thị 3: Đồ thị Smith (Smith Chart) ---
ntw.plot_s_smith(
    m=0, n=0, ax=ax_smith,
    draw_labels=True, show_legend=False,
    color="#0B5394", linewidth=1.8, label="Quỹ đạo $S_{1,1}$ (1.0–3.5 GHz)"
)

vswr2_circle = Circle(
    (0, 0), radius=1.0 / 3.0,
    fill=False, edgecolor="#CC0000", linestyle="--", linewidth=1.3,
    label="Vòng tròn VSWR = 2.0"
)
ax_smith.add_patch(vswr2_circle)

for f_mark, color_m, label_m in [
    (2.400, "#38761D", "2.40 GHz"),
    (f0, "#CC0000", f"$f_0$ ({f0:.2f} GHz)"),
    (2.4835, "#E69138", "2.4835 GHz"),
]:
    idx_m = int(np.argmin(np.abs(freq_ghz - f_mark)))
    g_pt = s11_complex[idx_m]
    ax_smith.plot(g_pt.real, g_pt.imag, "o", color=color_m, markersize=7, label=label_m)

ax_smith.set_title("Quỹ đạo trở kháng trên đồ thị Smith ($Z_0 = 50\\,\\Omega$)")
ax_smith.legend(loc="lower left", fontsize=8.5, framealpha=0.92)

fig.suptitle(
    "Phân tích hiệu năng mạng phối hợp Pi 2.4 GHz (Linh kiện E24 trên FR4 1.6 mm)",
    fontsize=13, fontweight="bold"
)
fig.savefig("pi_matching_2v4GHz_report.png", dpi=300)
plt.show()