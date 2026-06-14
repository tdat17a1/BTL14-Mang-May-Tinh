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
# Cấu trúc bắt buộc theo đề bài:
#   record_id,timestamp,ip_address,url,status_code,response_time_ms,
#   error_rate,request_frequency,send_time,receive_time,delay_ms
# ============================================================
def create_application_data(parsed_log_path, output_path):
    """
    Tạo Application_Data.csv từ dữ liệu đã parse của access.log.
    Cấu trúc đúng theo yêu cầu đề bài BTL14.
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

    # Định nghĩa cột CSV theo đúng đề bài
    fieldnames = [
        "record_id",
        "timestamp",
        "ip_address",
        "url",
        "status_code",
        "response_time_ms",
        "error_rate",
        "request_frequency",
        "send_time",
        "receive_time",
        "delay_ms",
    ]

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Tính error_rate tích lũy và request_frequency
    total_count = len(entries)
    error_count_cumulative = 0

    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for idx, entry in enumerate(entries, 1):
            status = entry.get("status", 0)
            response_time = entry.get("response_time", 0)
            timestamp_iso = entry.get("timestamp_iso", "")
            
            # Tính error_rate tích lũy tại thời điểm hiện tại
            if status >= 400:
                error_count_cumulative += 1
            current_error_rate = round(error_count_cumulative / idx, 2)

            # Tính request_frequency (số request trong cửa sổ 60 giây gần nhất)
            current_epoch = entry.get("timestamp_epoch", 0)
            freq_count = 0
            for e in entries[:idx]:
                e_epoch = e.get("timestamp_epoch", 0)
                if current_epoch - e_epoch <= 60:
                    freq_count += 1

            # Tính send_time và receive_time
            # send_time = timestamp (thời điểm gửi request)
            # receive_time = send_time + response_time_ms
            try:
                dt = datetime.fromisoformat(timestamp_iso)
                send_time_str = dt.strftime("%H:%M:%S") + f".{int(dt.microsecond/1000):03d}" if dt.microsecond else dt.strftime("%H:%M:%S") + ".000"
                
                # Tạo receive_time bằng cách cộng thêm response_time (ms)
                from datetime import timedelta
                receive_dt = dt + timedelta(milliseconds=response_time)
                receive_time_str = receive_dt.strftime("%H:%M:%S") + f".{int(receive_dt.microsecond/1000):03d}" if receive_dt.microsecond else receive_dt.strftime("%H:%M:%S") + ".000"
            except Exception:
                send_time_str = ""
                receive_time_str = ""

            # delay_ms = response_time_ms (chênh lệch giữa send và receive)
            delay_ms = response_time

            row = {
                "record_id": idx,
                "timestamp": timestamp_iso.replace("T", " ") if "T" in timestamp_iso else timestamp_iso,
                "ip_address": entry.get("ip", ""),
                "url": entry.get("url", ""),
                "status_code": status,
                "response_time_ms": response_time,
                "error_rate": current_error_rate,
                "request_frequency": freq_count,
                "send_time": send_time_str,
                "receive_time": receive_time_str,
                "delay_ms": delay_ms,
            }
            writer.writerow(row)

    print(f"[✓] Đã tạo {output_path}")
    print(f"    → {len(entries)} dòng dữ liệu, {len(fieldnames)} cột")
    return True


# ============================================================
# TẠO PACKET_NETWORK_DATA.CSV
# Cấu trúc bắt buộc theo đề bài:
#   frame.time_epoch,ip.src,ip.dst,tcp.srcport,tcp.dstport,tcp.len,frame.len
# ============================================================
def create_network_data(capture_json_path, output_path):
    """
    Tạo Packet_Network_Data.csv từ dữ liệu TShark capture.
    Cấu trúc đúng theo yêu cầu đề bài BTL14.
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

    # Định nghĩa cột CSV theo đúng đề bài
    fieldnames = [
        "frame.time_epoch",
        "ip.src",
        "ip.dst",
        "tcp.srcport",
        "tcp.dstport",
        "tcp.len",
        "frame.len",
    ]

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for pkt in packets:
            row = {
                "frame.time_epoch": pkt.get("frame.time_epoch", ""),
                "ip.src": pkt.get("ip.src", ""),
                "ip.dst": pkt.get("ip.dst", ""),
                "tcp.srcport": pkt.get("tcp.srcport", ""),
                "tcp.dstport": pkt.get("tcp.dstport", ""),
                "tcp.len": pkt.get("tcp.len", 0),
                "frame.len": pkt.get("frame.len", 0),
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
