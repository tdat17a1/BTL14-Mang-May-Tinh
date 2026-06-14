#!/usr/bin/env python3
"""
BTL14 - Bắt gói tin mạng bằng TShark
Người phụ trách: CƯỜNG
Mô tả: Sử dụng TShark (CLI Wireshark) để capture gói tin HTTP/TCP
        trên port 5000 (Flask server) và lưu kết quả ra file JSON.

Yêu cầu: Cài đặt tshark trước khi chạy
    sudo apt install tshark

Cách chạy:
    sudo python3 capture.py                    # Capture 120 giây (mặc định)
    sudo python3 capture.py --duration 300     # Capture 300 giây
    sudo python3 capture.py --interface eth0   # Chỉ định interface
"""

import subprocess
import json
import os
import sys
import argparse
import signal
from datetime import datetime

# ============================================================
# CẤU HÌNH
# ============================================================
CAPTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "captures")
SERVER_PORT = 5000

# Các trường TShark cần trích xuất
TSHARK_FIELDS = [
    "frame.number",        # Số thứ tự gói tin
    "frame.time_epoch",    # Timestamp (epoch)
    "frame.len",           # Kích thước gói tin (bytes)
    "ip.src",              # IP nguồn
    "ip.dst",              # IP đích
    "ip.proto",            # Protocol number
    "tcp.srcport",         # Port nguồn
    "tcp.dstport",         # Port đích
    "tcp.flags",           # TCP flags
    "tcp.len",             # TCP payload length
    "http.request.method", # HTTP method (GET, POST, ...)
    "http.request.uri",    # HTTP URI
    "http.response.code",  # HTTP response code
    "http.content_length", # HTTP content length
]


def check_tshark():
    """Kiểm tra TShark đã được cài đặt chưa."""
    try:
        result = subprocess.run(["tshark", "--version"], capture_output=True, text=True)
        version_line = result.stdout.split("\n")[0] if result.stdout else "unknown"
        print(f"[✓] TShark đã cài đặt: {version_line}")
        return True
    except FileNotFoundError:
        print("[✗] TShark chưa được cài đặt!")
        print("    Cài đặt bằng lệnh: sudo apt install tshark")
        return False


def get_default_interface():
    """Lấy network interface mặc định."""
    try:
        result = subprocess.run(
            ["ip", "route", "show", "default"],
            capture_output=True, text=True
        )
        # Output: "default via 192.168.1.1 dev eth0 ..."
        parts = result.stdout.strip().split()
        if "dev" in parts:
            return parts[parts.index("dev") + 1]
    except Exception:
        pass
    return "any"  # Fallback: capture trên tất cả interfaces


def run_capture(interface, duration, output_file):
    """
    Chạy TShark để bắt gói tin.
    
    Args:
        interface: Network interface (eth0, wlan0, any, ...)
        duration: Thời gian capture (giây)
        output_file: File JSON output
    """
    # Tạo filter bắt traffic trên port Flask
    capture_filter = f"tcp port {SERVER_PORT}"

    # Build lệnh tshark
    # -e: chỉ định field cần trích xuất
    # -T ek: output dạng Elasticsearch JSON (dễ parse)
    # -l: flush output ngay (line-buffered)
    field_args = []
    for field in TSHARK_FIELDS:
        field_args.extend(["-e", field])

    cmd = [
        "tshark",
        "-i", interface,
        "-f", capture_filter,
        "-a", f"duration:{duration}",
        "-T", "fields",
        "-E", "header=y",
        "-E", "separator=|",
        "-E", "quote=d",
        "-E", "occurrence=f",
    ] + field_args

    print(f"[*] Bắt đầu capture trên interface '{interface}' trong {duration} giây...")
    print(f"[*] Filter: {capture_filter}")
    print(f"[*] Output: {output_file}")
    print(f"[*] Nhấn Ctrl+C để dừng sớm.\n")

    packets = []
    try:
        process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )

        header = None
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            
            if header is None:
                header = line.split("|")
                print(f"[*] Header fields: {header}")
                continue

            values = line.split("|")
            # Loại bỏ dấu ngoặc kép bao quanh
            values = [v.strip('"') for v in values]

            packet = {}
            for i, field_name in enumerate(header):
                if i < len(values):
                    packet[field_name] = values[i] if values[i] else None

            packets.append(packet)

            # In tiến trình
            if len(packets) % 10 == 0:
                print(f"  → Đã bắt {len(packets)} gói tin...")

        process.wait()

    except KeyboardInterrupt:
        print("\n[!] Capture bị dừng bởi người dùng.")
        process.terminate()
    except Exception as e:
        print(f"[✗] Lỗi khi capture: {e}")

    # Lưu kết quả ra JSON
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "capture_info": {
                "interface": interface,
                "duration_seconds": duration,
                "filter": capture_filter,
                "total_packets": len(packets),
                "capture_time": datetime.now().isoformat(),
            },
            "packets": packets
        }, f, indent=2, ensure_ascii=False)

    print(f"\n[✓] Capture hoàn tất! Tổng cộng {len(packets)} gói tin.")
    print(f"[✓] Kết quả đã lưu vào: {output_file}")
    return packets


def save_pcap(interface, duration, pcap_file):
    """Lưu thêm file .pcap để mở bằng Wireshark (chụp hình cho báo cáo)."""
    capture_filter = f"tcp port {SERVER_PORT}"
    cmd = [
        "tshark",
        "-i", interface,
        "-f", capture_filter,
        "-a", f"duration:{duration}",
        "-w", pcap_file,
    ]

    print(f"\n[*] Đồng thời lưu file .pcap để mở bằng Wireshark GUI...")
    try:
        subprocess.run(cmd, timeout=duration + 10)
        print(f"[✓] File pcap đã lưu: {pcap_file}")
    except subprocess.TimeoutExpired:
        print(f"[✓] File pcap đã lưu (timeout): {pcap_file}")
    except Exception as e:
        print(f"[!] Không thể lưu pcap: {e}")


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BTL14 - Bắt gói tin mạng bằng TShark")
    parser.add_argument("--interface", "-i", default=None,
                        help="Network interface (mặc định: auto-detect)")
    parser.add_argument("--duration", "-d", type=int, default=120,
                        help="Thời gian capture tính bằng giây (mặc định: 120)")
    parser.add_argument("--pcap", action="store_true",
                        help="Lưu thêm file .pcap để mở bằng Wireshark")

    args = parser.parse_args()

    # Kiểm tra quyền root
    if os.geteuid() != 0:
        print("[✗] Script cần chạy với quyền root (sudo)!")
        print("    Chạy: sudo python3 capture.py")
        sys.exit(1)

    # Kiểm tra TShark
    if not check_tshark():
        sys.exit(1)

    # Auto-detect interface nếu không chỉ định
    interface = args.interface or get_default_interface()

    # Tạo tên file output với timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_json = os.path.join(CAPTURES_DIR, f"capture_{timestamp}.json")

    # Chạy capture
    run_capture(interface, args.duration, output_json)

    # Lưu thêm pcap nếu được yêu cầu
    if args.pcap:
        pcap_file = os.path.join(CAPTURES_DIR, f"capture_{timestamp}.pcap")
        save_pcap(interface, args.duration, pcap_file)
