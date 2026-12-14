echo "=== Listening socket on port 8000 ==="
ss -ltnp 'sport = :8000'

echo "=== Network interfaces ==="
ip -brief address

echo "=== IPv4 routes ==="
ip route 

