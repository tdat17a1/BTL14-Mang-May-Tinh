#!/usr/bin/env python3
"""
BTL14 - Phân tích Access Log bằng Regex
Người phụ trách: VŨ
Mô tả: Đọc file access.log từ Flask Server, dùng biểu thức chính quy (Regex)
        để trích xuất các trường dữ liệu và xuất ra JSON.

Format log (Apache Combined + response_time):
    IP - - [timestamp] "METHOD URL PROTOCOL" STATUS SIZE "Referer" "User-Agent" response_time_ms
"""

import re
import os
import json
import sys
from datetime import datetime
from collections import Counter

# ============================================================
# CẤU HÌNH
# ============================================================
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
LOG_FILE = os.path.join(DATA_DIR, "access.log")
OUTPUT_FILE = os.path.join(DATA_DIR, "parsed_access_log.json")

# ============================================================
# REGEX PATTERN
# Giải thích từng group:
#   (?P<ip>...)         - Địa chỉ IP client
#   (?P<datetime>...)   - Timestamp [dd/Mon/yyyy:HH:MM:SS +zzzz]
#   (?P<method>...)     - HTTP Method (GET, POST, ...)
#   (?P<url>...)        - URL path
#   (?P<protocol>...)   - HTTP/1.0 hoặc HTTP/1.1
#   (?P<status>...)     - HTTP Status Code (200, 404, 500, ...)
#   (?P<size>...)       - Response size (bytes)
#   (?P<referer>...)    - Referer header
#   (?P<user_agent>...) - User-Agent header
#   (?P<response_time>...) - Response time (ms)
# ============================================================
LOG_PATTERN = re.compile(
    r'(?P<ip>\d{1,3}(?:\.\d{1,3}){3})\s'       # IP address
    r'- - \['                                     # literal " - - ["
    r'(?P<datetime>[^\]]+)'                       # timestamp
    r'\]\s"'                                      # ] "
    r'(?P<method>\w+)\s'                          # HTTP method
    r'(?P<url>\S+)\s'                             # URL
    r'(?P<protocol>HTTP/[\d.]+)"\s'               # protocol"
    r'(?P<status>\d{3})\s'                        # status code
    r'(?P<size>\d+)\s'                            # response size
    r'"(?P<referer>[^"]*)"\s'                     # referer
    r'"(?P<user_agent>[^"]*)"\s*'                 # user agent
    r'(?P<response_time>[\d.]+)?'                 # response time (ms) - optional
)


def parse_log_file(log_path):
    """
    Đọc và parse file access.log.
    
    Returns:
        list[dict]: Danh sách các log entry đã parse
    """
    entries = []
    errors = 0

    if not os.path.exists(log_path):
        print(f"[✗] Không tìm thấy file log: {log_path}")
        sys.exit(1)

    with open(log_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            match = LOG_PATTERN.match(line)
            if match:
                entry = match.groupdict()
                
                # Chuyển đổi kiểu dữ liệu
                entry["status"] = int(entry["status"])
                entry["size"] = int(entry["size"])
                entry["response_time"] = float(entry["response_time"]) if entry.get("response_time") else 0.0
                entry["line_number"] = line_num

                # Parse timestamp thành ISO format
                try:
                    dt = datetime.strptime(
                        entry["datetime"].split(" ")[0],  # Bỏ timezone string
                        "%d/%b/%Y:%H:%M:%S"
                    )
                    entry["timestamp_iso"] = dt.isoformat()
                    entry["timestamp_epoch"] = dt.timestamp()
                except ValueError:
                    entry["timestamp_iso"] = entry["datetime"]
                    entry["timestamp_epoch"] = 0

                entries.append(entry)
            else:
                errors += 1
                if errors <= 5:
                    print(f"  [!] Dòng {line_num} không parse được: {line[:80]}...")

    return entries, errors


def print_summary(entries):
    """In bảng tóm tắt thống kê từ dữ liệu đã parse."""
    if not entries:
        print("[!] Không có dữ liệu để thống kê.")
        return

    total = len(entries)
    
    # Đếm status code
    status_counter = Counter(e["status"] for e in entries)
    
    # Đếm URL
    url_counter = Counter(e["url"] for e in entries)
    
    # Đếm IP
    ip_counter = Counter(e["ip"] for e in entries)

    # Response time stats
    response_times = [e["response_time"] for e in entries if e["response_time"] > 0]
    avg_rt = sum(response_times) / len(response_times) if response_times else 0
    max_rt = max(response_times) if response_times else 0
    min_rt = min(response_times) if response_times else 0

    print("\n" + "=" * 60)
    print(" THỐNG KÊ TỪ ACCESS LOG")
    print("=" * 60)
    
    print(f"\n📊 Tổng số request: {total}")
    
    print(f"\n📋 Phân bố Status Code:")
    for code, count in sorted(status_counter.items()):
        pct = count / total * 100
        bar = "█" * int(pct / 2)
        print(f"   {code}: {count:>4} ({pct:5.1f}%) {bar}")

    print(f"\n🔗 Top 5 URL được truy cập nhiều nhất:")
    for url, count in url_counter.most_common(5):
        print(f"   {url:<30} → {count} lần")

    print(f"\n🌐 Top 5 IP truy cập nhiều nhất:")
    for ip, count in ip_counter.most_common(5):
        print(f"   {ip:<20} → {count} lần")

    print(f"\n⏱  Response Time (ms):")
    print(f"   Trung bình: {avg_rt:.2f} ms")
    print(f"   Nhanh nhất: {min_rt:.2f} ms")
    print(f"   Chậm nhất:  {max_rt:.2f} ms")

    # Tính error rate
    error_count = sum(1 for e in entries if e["status"] >= 400)
    error_rate = error_count / total * 100
    print(f"\n⚠️  Error Rate: {error_rate:.1f}% ({error_count}/{total})")

    print("\n" + "=" * 60)


def save_output(entries, output_path):
    """Lưu dữ liệu đã parse ra file JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "total_entries": len(entries),
            "parsed_at": datetime.now().isoformat(),
            "entries": entries
        }, f, indent=2, ensure_ascii=False)
    print(f"\n[✓] Kết quả đã lưu vào: {output_path}")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    log_path = sys.argv[1] if len(sys.argv) > 1 else LOG_FILE

    print(f"[*] Đang phân tích file: {log_path}")
    
    entries, errors = parse_log_file(log_path)
    
    print(f"[✓] Đã parse thành công {len(entries)} dòng log")
    if errors > 0:
        print(f"[!] Có {errors} dòng không parse được")

    print_summary(entries)
    save_output(entries, OUTPUT_FILE)
