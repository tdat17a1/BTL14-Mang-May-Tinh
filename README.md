# BTL14 - Phân tích nhật ký truy cập Web
## Mạng máy tính và Truyền số liệu

### 📂 Cấu trúc thư mục
```
BTL14/
├── server/                  # [Cường] Flask Server + Packet Capture
│   ├── flask_app.py         # Web API server
│   ├── capture.py           # TShark packet capture script
│   └── simulate_requests.sh # Script giả lập 100+ request
├── data_processing/         # [Vũ] Xử lý dữ liệu
│   ├── analyze_accesslog.py # Phân tích access.log bằng Regex
│   └── collector.py         # Tổng hợp → CSV
├── analysis/                # [Đạt] Phân tích & Trực quan hóa
│   └── analysis.ipynb       # Jupyter Notebook - 5 biểu đồ
├── data/                    # Thư mục chứa dữ liệu output
│   ├── access.log           # (sinh ra bởi flask_app.py)
│   ├── Application_Data.csv # (sinh ra bởi collector.py)
│   └── Packet_Network_Data.csv
├── captures/                # Thư mục chứa file bắt gói tin
├── requirements.txt         # Thư viện Python
└── README.md                # File này
```

---

### 👥 Phân công nhiệm vụ

| Thành viên | Vai trò | File phụ trách |
|------------|---------|----------------|
| **Cường** | Host Server (Ubuntu VM) | `flask_app.py`, `capture.py`, `simulate_requests.sh` |
| **Vũ** | Xử lý dữ liệu | `analyze_accesslog.py`, `collector.py` |
| **Đạt** (Nhóm trưởng) | Phân tích & Báo cáo | `analysis.ipynb`, `baocao_nhom_14.pdf` |

---

### 🚀 Hướng dẫn Setup

#### Bước 1: Cường - Setup Ubuntu VM
```bash
# Cài đặt các gói cần thiết
sudo apt update && sudo apt install -y python3 python3-pip tshark openssh-server

# Cài thư viện Python
pip3 install flask

# Chạy Flask Server
cd server/
python3 flask_app.py

# Mở terminal khác, chạy bắt gói tin
sudo python3 capture.py

# Mở terminal khác nữa, giả lập request
bash simulate_requests.sh
```

#### Bước 2: Vũ - Xử lý dữ liệu
```bash
# SSH vào máy Cường hoặc copy file access.log + captures/ về
scp cuong@<IP>:~/BTL14/data/access.log ./data/
scp -r cuong@<IP>:~/BTL14/captures/ ./captures/

# Chạy phân tích log
python3 data_processing/analyze_accesslog.py

# Chạy tổng hợp CSV
python3 data_processing/collector.py
```

#### Bước 3: Đạt - Phân tích
```bash
# Cài Jupyter
pip3 install jupyter pandas matplotlib

# Mở notebook
jupyter notebook analysis/analysis.ipynb
```

---

### 📅 Deadline: 17/06/2026
