#!/bin/bash
# ============================================================
# BTL14 - Script giả lập 100+ HTTP Request
# Người phụ trách: CƯỜNG
# Mô tả: Bắn nhiều request đa dạng vào Flask Server để tạo
#         dữ liệu access.log phong phú cho phân tích
#
# Cách chạy:
#   bash simulate_requests.sh                    # Mặc định: localhost
#   bash simulate_requests.sh 192.168.1.100      # Chỉ định IP server
# ============================================================

SERVER_IP="${1:-127.0.0.1}"
SERVER_PORT=5000
BASE_URL="http://${SERVER_IP}:${SERVER_PORT}"

echo "============================================"
echo " BTL14 - Giả lập HTTP Request"
echo " Server: ${BASE_URL}"
echo "============================================"

# Danh sách User-Agent giả lập (để tạo log đa dạng)
USER_AGENTS=(
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/17.0"
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0"
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15"
    "PostmanRuntime/7.36.0"
    "python-requests/2.31.0"
    "curl/8.4.0"
)

# Bộ đếm
SUCCESS=0
ERRORS=0
TOTAL=0

# Hàm gửi request
send_request() {
    local method=$1
    local url=$2
    local ua_index=$((RANDOM % ${#USER_AGENTS[@]}))
    local ua="${USER_AGENTS[$ua_index]}"
    
    TOTAL=$((TOTAL + 1))
    
    response=$(curl -s -o /dev/null -w "%{http_code}" \
        -X "$method" \
        -A "$ua" \
        --max-time 10 \
        "$url" 2>/dev/null)
    
    if [ "$response" -ge 200 ] && [ "$response" -lt 400 ]; then
        SUCCESS=$((SUCCESS + 1))
        echo "  [${TOTAL}] ${method} ${url} → ${response} ✓"
    else
        ERRORS=$((ERRORS + 1))
        echo "  [${TOTAL}] ${method} ${url} → ${response} ✗"
    fi
    
    # Delay ngẫu nhiên giữa các request (0.1s - 1s)
    sleep $(echo "scale=2; $((RANDOM % 90 + 10)) / 100" | bc)
}

echo ""
echo "[1/5] Gửi request đến trang chủ (20 request)..."
for i in $(seq 1 20); do
    send_request "GET" "${BASE_URL}/"
done

echo ""
echo "[2/5] Gửi request đến API data (30 request - có thể phát sinh 500)..."
for i in $(seq 1 30); do
    send_request "GET" "${BASE_URL}/api/data"
done

echo ""
echo "[3/5] Gửi request đến API users (20 request)..."
for i in $(seq 1 10); do
    send_request "GET" "${BASE_URL}/api/users"
done
for i in $(seq 1 10); do
    # Random user id 1-7 (id > 4 sẽ trả 404)
    user_id=$((RANDOM % 7 + 1))
    send_request "GET" "${BASE_URL}/api/users/${user_id}"
done

echo ""
echo "[4/5] Gửi request tìm kiếm (15 request)..."
SEARCH_TERMS=("python" "flask" "network" "analysis" "web" "tcp" "http" "data" "server" "log" "wireshark" "packet" "btl14" "ubuntu" "csv")
for term in "${SEARCH_TERMS[@]}"; do
    send_request "GET" "${BASE_URL}/search?q=${term}"
done

echo ""
echo "[5/5] Gửi request đến URL không tồn tại - tạo lỗi 404 (15 request)..."
INVALID_URLS=("/admin" "/login" "/wp-admin" "/config" "/secret" "/api/v2" "/test" "/debug" "/env" "/.env" "/robots.txt" "/sitemap.xml" "/favicon.ico" "/api/delete" "/dashboard")
for url in "${INVALID_URLS[@]}"; do
    send_request "GET" "${BASE_URL}${url}"
done

# Gửi thêm vài request lỗi 400 (missing query param)
echo ""
echo "[+] Gửi thêm request lỗi 400 (5 request)..."
for i in $(seq 1 5); do
    send_request "GET" "${BASE_URL}/search"
done

echo ""
echo "============================================"
echo " KẾT QUẢ"
echo "============================================"
echo " Tổng request:  ${TOTAL}"
echo " Thành công:    ${SUCCESS}"
echo " Lỗi:          ${ERRORS}"
echo " Tỷ lệ lỗi:   $(echo "scale=1; ${ERRORS} * 100 / ${TOTAL}" | bc)%"
echo "============================================"
echo " ✓ Hoàn tất! Kiểm tra file access.log."
