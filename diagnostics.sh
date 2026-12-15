#!/usr/bin/env bash 

#linux shell commands to diagnose incidents

#checks for listening TCP sockets on port 8000 and identifies
#the processes associated with them
echo "=== Listening socket on port 8000 ==="
ss -ltnp 'sport = :8000'

#displays the network interfaces, their operational states, and assigned IP addresses
echo "=== Network interfaces ==="
ip -brief address

#displays the IPv4 routing table to identify configured
#network paths and default gateways 
echo "=== IPv4 routes ==="
ip route 

