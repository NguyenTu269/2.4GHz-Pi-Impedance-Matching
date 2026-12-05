# Thiết kế, Mô phỏng Ký sinh và Hiện thực hóa PCB Mạng Phối hợp Trở kháng Pi (2.4 GHz)

Dự án thiết kế hoàn chỉnh một mạng phối hợp trở kháng cấu trúc **Pi thông thấp ($C_2 - L_2 - C_1$)** hoạt động tại tần số trung tâm **$f_0 = 2.4\text{ GHz}$** (băng tần công nghiệp ISM $2.400\text{ – }2.4835\text{ GHz}$). Mạch thực hiện chuyển đổi trở kháng tải phức $Z_L = 100 + j80\,\Omega$ về trở kháng nguồn chuẩn $Z_0 = 50\,\Omega$ với hệ số phẩm chất thiết kế $Q_2 = 5$.

* **Sinh viên thực hiện:** Nguyễn Tuấn Tú (MSSV: 2413859) — Trường Đại học Bách Khoa, ĐHQG TP.HCM
* **Công cụ sử dụng:** uSimmics 5.9, KiCad 8.0, Python (`scikit-rf`, `numpy`, `matplotlib`), LaTeX

---

## 1. Cấu trúc Thư mục Dự án

```text
2.4GHz-Pi-Impedance-Matching/
├── README.md                          # Tài liệu tổng quan dự án
├── .gitignore                         # Bộ lọc tệp tạm KiCad, Python, LaTeX
├── docs/                              # Báo cáo PDF, mã nguồn LaTeX và hình ảnh kết quả
│   ├── Pi_matching_report.pdf         # Báo cáo kỹ thuật hoàn chỉnh
│   ├── main.tex                       # Mã nguồn LaTeX (biên dịch bằng LuaLaTeX)
│   ├── kicad_schematic.png            # Ảnh sơ đồ nguyên lý KiCad
│   ├── kicad_pcb_2d.png               # Ảnh bố trí mạch in 2 lớp KiCad
│   ├── kicad_pcb_3d.png               # Ảnh dựng hình 3D bo mạch
│   └── pi_matching_2v4GHz_report.png  # Đồ thị S11, VSWR và Smith Chart (300 DPI)
├── hardware_kicad/                    # Hồ sơ thiết kế phần cứng KiCad 8.0
│   ├── pi_matching_2v4GHz.kicad_pro
│   ├── pi_matching_2v4GHz.kicad_sch
│   └── pi_matching_2v4GHz.kicad_pcb
├── simulation_usimmics/               # Tệp mô phỏng cao tần & dữ liệu S-parameter
│   ├── Project_04_L_Match_2_4GHz.sch
│   ├── s11_smith.csv
│   └── pi_matching_2v4GHz.s1p
└── analysis_python/                   # Mã nguồn hậu xử lý dữ liệu bằng scikit-rf
    ├── pi_matching.py
    └── requirements.txt
```

---

## 2. Tóm tắt Chỉ tiêu & Giá trị Linh kiện

| Phần tử | Giải tích lý tưởng | Bù ký sinh FR4 | Chuẩn E24 chọn | Mã linh kiện đề xuất |
| :--- | :---: | :---: | :---: | :--- |
| **$C_2$** (nhánh nguồn) | $3.49\text{ pF}$ | $2.25\text{ pF}$ | **$2.2\text{ pF}$** | Murata GJM1555C1H2R2BB01 (0402) |
| **$L_2$** (nối tiếp) | $3.19\text{ nH}$ | $2.05\text{ nH}$ | **$2.0\text{ nH}$** | Murata LQW15AN2N0C00D (0402) |
| **$C_1$** (nhánh tải) | $2.35\text{ pF}$ | $1.52\text{ pF}$ | **$1.5\text{ pF}$** | Murata GJM1555C1H1R5BB01 (0402) |
| **$R_1$** (tải giả lập) | $100\,\Omega$ | $100\,\Omega$ | **$100\,\Omega$** | Vishay CRCW0402100RFKED (1%) |
| **$L_1$** (tải giả lập) | $5.31\text{ nH}$ | $5.31\text{ nH}$ | **$5.1\text{ nH}$** | Murata LQW15AN5N1C00D (0402) |

---

## 3. Thiết kế Mạch in 2 Lớp (KiCad)

* **Vật liệu nền:** FR4 2 lớp, độ dày điện môi $h = 1.6\text{ mm}$, $\varepsilon_r = 4.5$, $\tan\delta = 0.02$, đồng $1\text{ oz}$ ($35\,\mu\text{m}$), kích thước bo mạch $35\text{ mm} \times 25\text{ mm}$.
* **Đường truyền CPWG $50\,\Omega$:** Bề rộng đường tín hiệu $W = 1.08\text{ mm}$, khe hở cách điện tới mặt phẳng mass lớp trên $S = 0.20\text{ mm}$ ($\varepsilon_{\text{eff}} = 2.468$).
* **Tối ưu bố trí cao tần:** Khoét vùng cấm đồng (*Keepout*) lớp `F.Cu` quanh cụm linh kiện 0402 để triệt tiêu điện dung ký sinh ngang; kéo lệch pad via nối đất $0.40\text{ mm}$ chống hiệu ứng dựng đứng linh kiện (*tombstoning*); bố trí hàng rào *via stitching* bước $1.5\text{ mm}$.

![Sơ đồ nguyên lý KiCad](docs/kicad_schematic.png)
![Layout PCB 2 lớp KiCad](docs/kicad_pcb_2d.png)
![Mô hình 3D PCB](docs/kicad_pcb_3d.png)

---

## 4. Kết quả Mô phỏng & Phân tích bằng Python (`scikit-rf`)

Chạy mã nguồn phân tích tự động từ thư mục gốc dự án:

```bash
pip install -r analysis_python/requirements.txt
python analysis_python/pi_matching.py
```

* **Tần số cộng hưởng thực tế ($f_0$):** $2.42\text{ GHz}$
* **Suy hao phản xạ cực tiểu ($|S_{1,1}|_{\min}$):** $-23.2\text{ dB}$ (hiệu suất truyền công suất đạt $99.52\%$)
* **Tỷ số sóng đứng cực tiểu ($\text{VSWR}_{\min}$):** $1.15$
* **Băng thông $-10\text{ dB}$ ($\text{VSWR} \le 1.925$):** $237\text{ MHz}$ ($2.29\text{ GHz} \rightarrow 2.53\text{ GHz}$), bao phủ trọn vẹn băng ISM $2.400\text{ – }2.4835\text{ GHz}$.

![Kết quả phân tích Python](docs/pi_matching_2v4GHz_report.png)
