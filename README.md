# BTL14 - Phân tích nhật ký truy cập Web để đánh giá chất lượng dịch vụ và phát hiện hành vi bất thường
### Bài tập lớn môn Mạng máy tính và Truyền số liệu

**GV hướng dẫn:** Cao Diệp Thắng  
**Nhóm:** 14 — Lớp DHKL17A1HN

---

### 📂 Cấu trúc thư mục nộp bài
```
BTL14/
├── flask_app.py               # Flask Web API server (6 endpoint, ghi access.log)
├── capture.py                 # Bắt gói tin TCP/HTTP bằng TShark
├── analyze_accesslog.py       # Phân tích access.log bằng biểu thức chính quy (Regex)
├── collector.py               # Tổng hợp dữ liệu → Application_Data.csv & Packet_Network_Data.csv
├── analysis.ipynb             # Jupyter Notebook — 5 biểu đồ + bảng thống kê QoS
├── Application_Data.csv       # Dataset tầng ứng dụng (105 bản ghi, 11 cột)
├── Packet_Network_Data.csv    # Dataset tầng mạng (1.472 gói tin, 7 cột)
└── baocao_nhom_14.pdf         # Báo cáo hoàn chỉnh
```

---

### 👥 Phân công nhiệm vụ

| Thành viên | Vai trò | Nhiệm vụ chi tiết |
|------------|---------|-------------------|
| **Đỗ Tuấn Đạt** (Nhóm trưởng) | Thiết kế hệ thống, Phân tích dữ liệu, Báo cáo | Thiết kế kiến trúc tổng thể hệ thống giám sát. Lập trình `flask_app.py` (6 endpoint API, cơ chế ghi log Apache Combined Format). Viết `simulate_requests.sh` (giả lập 105 request đa dạng). Xây dựng toàn bộ `analysis.ipynb` (5 biểu đồ Matplotlib, bảng Web & Network Analytics). Phân tích kết quả, nhận xét đánh giá hệ thống, đề xuất 6 biện pháp cải thiện. Viết báo cáo `baocao_nhom_14.pdf`. Quản lý mã nguồn GitHub. Điều phối tiến độ nhóm. |
| **Nguyễn Mạnh Cường** | Triển khai Server, Thu thập dữ liệu | Cài đặt và cấu hình Ubuntu VM (UTM trên macOS). Cài đặt TShark, Flask, SSH Server trên Ubuntu. Triển khai Flask Web API lên Ubuntu VM. Thực thi `capture.py` để bắt 1.472 gói tin TCP/HTTP trên port 5000. Chạy `simulate_requests.sh` để sinh 105 HTTP request. Xuất `access.log` và `capture.json` cho bước xử lý tiếp theo. |
| **Nguyễn Văn Vũ** | Xử lý dữ liệu, Tạo Dataset | Lập trình `analyze_accesslog.py` — xây dựng biểu thức chính quy phân tích 9 trường dữ liệu từ `access.log` (IP, timestamp, method, URL, status, size, referer, user-agent, response time). Lập trình `collector.py` — tổng hợp dữ liệu, tính toán các trường dẫn xuất (`error_rate`, `request_frequency`, `send_time`, `receive_time`, `delay_ms`). Xuất hai file `Application_Data.csv` (11 cột) và `Packet_Network_Data.csv` (7 cột) theo đúng cấu trúc đề bài. |

---

### 📊 Kết quả chính

| Chỉ số | Giá trị |
|--------|---------|
| Tổng HTTP Request | 105 |
| Tổng gói tin TCP bắt được | 1.472 |
| Error Rate | 24,8% |
| Avg Response Time | 85,98 ms |
| Delay trung bình | 85,98 ms |
| Jitter trung bình | 50,99 ms |
| Throughput | 1,62 req/s — 2.292,50 B/s |
| Số biểu đồ | 5 (Top URL, Top IP, Request Frequency, Status Code, Delay) |

---

### 📅 Deadline: 17/06/2026
