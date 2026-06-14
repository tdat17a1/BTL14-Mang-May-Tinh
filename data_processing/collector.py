#!/usr/bin/env python3
"""
BTL14 - Tổng hợp dữ liệu → CSV
Người phụ trách: VŨ
Mô tả: Gộp dữ liệu từ parsed_access_log.json (output của analyze_accesslog.py)
        và capture JSON (output của capture.py) để tạo ra 2 file CSV chuẩn:
        
        1. Application_Data.csv  - Dữ liệu tầng ứng dụng (từ access.log)
        2. Packet_Network_Data.csv - Dữ liệu tầng mạng (từ TShark capture)

Cách chạy:
    python3 collector.py
    python3 collector.py --log parsed_access_log.json --capture capture_xxx.json
"""

import os
import sys
import csv
import json
import glob
import argparse
from datetime import datetime

# ============================================================
# CẤU HÌNH
# ============================================================
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
CAPTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "captures")

# Output files
APP_DATA_CSV = os.path.join(DATA_DIR, "Application_Data.csv")
NETWORK_DATA_CSV = os.path.join(DATA_DIR, "Packet_Network_Data.csv")


# ============================================================
# TẠO APPLICATION_DATA.CSV
# Cấu trúc cột:
#   request_id, timestamp, ip_address, method, url, status_code,
#   response_size_bytes, response_time_ms, user_agent, referer,
#   is_error, error_type
# ============================================================
def create_application_data(parsed_log_path, output_path):
    """
    Tạo Application_Data.csv từ dữ liệu đã parse của access.log.
    """
    print(f"\n[*] Đang tạo Application_Data.csv...")
    
    if not os.path.exists(parsed_log_path):
        print(f"[✗] Không tìm thấy file: {parsed_log_path}")
        print(f"    Chạy analyze_accesslog.py trước!")
        return False

    with open(parsed_log_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    entries = data.get("entries", [])
    if not entries:
        print("[✗] File JSON không có dữ liệu entries!")
        return False

    # Định nghĩa cột CSV
    fieldnames = [
        "request_id",
        "timestamp",
        "timestamp_epoch",
        "ip_address",
        "http_method",
        "url",
        "status_code",
        "response_size_bytes",
        "response_time_ms",
        "user_agent",
        "referer",
        "is_error",
        "error_type",
    ]

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for idx, entry in enumerate(entries, 1):
            status = entry.get("status", 0)
            is_error = 1 if status >= 400 else 0
            
            # Phân loại lỗi
            if status < 400:
                error_type = "none"
            elif 400 <= status < 500:
                error_type = "client_error"
            else:
                error_type = "server_error"

            row = {
                "request_id": idx,
                "timestamp": entry.get("timestamp_iso", ""),
                "timestamp_epoch": entry.get("timestamp_epoch", 0),
                "ip_address": entry.get("ip", ""),
                "http_method": entry.get("method", ""),
                "url": entry.get("url", ""),
                "status_code": status,
                "response_size_bytes": entry.get("size", 0),
                "response_time_ms": entry.get("response_time", 0),
                "user_agent": entry.get("user_agent", ""),
                "referer": entry.get("referer", "-"),
                "is_error": is_error,
                "error_type": error_type,
            }
            writer.writerow(row)

    print(f"[✓] Đã tạo {output_path}")
    print(f"    → {len(entries)} dòng dữ liệu, {len(fieldnames)} cột")
    return True


# ============================================================
# TẠO PACKET_NETWORK_DATA.CSV
# Cấu trúc cột:
#   packet_id, timestamp_epoch, src_ip, dst_ip, src_port, dst_port,
#   protocol, packet_size_bytes, tcp_flags, tcp_payload_length,
#   http_method, http_uri, http_response_code, delay_ms
# ============================================================
def create_network_data(capture_json_path, output_path):
    """
    Tạo Packet_Network_Data.csv từ dữ liệu TShark capture.
    """
    print(f"\n[*] Đang tạo Packet_Network_Data.csv...")

    if not os.path.exists(capture_json_path):
        print(f"[✗] Không tìm thấy file capture: {capture_json_path}")
        print(f"    Chạy capture.py trước!")
        return False

    with open(capture_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    packets = data.get("packets", [])
    if not packets:
        print("[✗] File capture không có dữ liệu packets!")
        return False

    # Định nghĩa cột CSV
    fieldnames = [
        "packet_id",
        "timestamp_epoch",
        "src_ip",
        "dst_ip",
        "src_port",
        "dst_port",
        "protocol",
        "packet_size_bytes",
        "tcp_flags",
        "tcp_payload_length",
        "http_method",
        "http_uri",
        "http_response_code",
        "delay_ms",
    ]

    # Tính delay giữa các packet (chênh lệch timestamp)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        prev_time = None
        for idx, pkt in enumerate(packets, 1):
            current_time = float(pkt.get("frame.time_epoch", 0) or 0)
            
            # Tính delay (ms) giữa packet hiện tại và packet trước
            if prev_time and current_time > 0:
                delay = round((current_time - prev_time) * 1000, 3)
            else:
                delay = 0.0
            prev_time = current_time if current_time > 0 else prev_time

            # Map protocol number sang tên
            proto_num = pkt.get("ip.proto", "")
            protocol_map = {"6": "TCP", "17": "UDP", "1": "ICMP"}
            protocol = protocol_map.get(str(proto_num), proto_num or "unknown")

            row = {
                "packet_id": idx,
                "timestamp_epoch": current_time,
                "src_ip": pkt.get("ip.src", ""),
                "dst_ip": pkt.get("ip.dst", ""),
                "src_port": pkt.get("tcp.srcport", ""),
                "dst_port": pkt.get("tcp.dstport", ""),
                "protocol": protocol,
                "packet_size_bytes": pkt.get("frame.len", 0),
                "tcp_flags": pkt.get("tcp.flags", ""),
                "tcp_payload_length": pkt.get("tcp.len", 0),
                "http_method": pkt.get("http.request.method", ""),
                "http_uri": pkt.get("http.request.uri", ""),
                "http_response_code": pkt.get("http.response.code", ""),
                "delay_ms": delay,
            }
            writer.writerow(row)

    print(f"[✓] Đã tạo {output_path}")
    print(f"    → {len(packets)} gói tin, {len(fieldnames)} cột")
    return True


def find_latest_capture():
    """Tìm file capture JSON mới nhất trong thư mục captures/."""
    pattern = os.path.join(CAPTURES_DIR, "capture_*.json")
    files = glob.glob(pattern)
    if not files:
        return None
    return max(files, key=os.path.getmtime)


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BTL14 - Tổng hợp dữ liệu CSV")
    parser.add_argument("--log", default=os.path.join(DATA_DIR, "parsed_access_log.json"),
                        help="Đường dẫn file parsed_access_log.json")
    parser.add_argument("--capture", default=None,
                        help="Đường dẫn file capture JSON (mặc định: file mới nhất)")

    args = parser.parse_args()

    print("=" * 60)
    print(" BTL14 - COLLECTOR: Tổng hợp dữ liệu → CSV")
    print("=" * 60)

    # Tạo Application_Data.csv
    app_ok = create_application_data(args.log, APP_DATA_CSV)

    # Tạo Packet_Network_Data.csv
    capture_path = args.capture or find_latest_capture()
    if capture_path:
        net_ok = create_network_data(capture_path, NETWORK_DATA_CSV)
    else:
        print(f"\n[!] Không tìm thấy file capture JSON trong {CAPTURES_DIR}/")
        print(f"    Bạn có thể chỉ định đường dẫn: python3 collector.py --capture <path>")
        net_ok = False

    # Tổng kết
    print("\n" + "=" * 60)
    print(" KẾT QUẢ")
    print("=" * 60)
    print(f"  Application_Data.csv:      {'✓ OK' if app_ok else '✗ FAIL'}")
    print(f"  Packet_Network_Data.csv:   {'✓ OK' if net_ok else '✗ FAIL'}")
    print("=" * 60)
