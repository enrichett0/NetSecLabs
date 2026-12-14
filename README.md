# Network Security – Laboratory Code

**Student:** Enrico Fantini (71/11/00023)  
**Course:** Network Security – University of Cagliari (DIEE)

## Repository Structure

- `Lab1/` – Network Architectures (TCP, HTTP/1.1, HTTPS/mTLS, HTTP/3 over QUIC, Tor v3)
  - `Task1/server_protocol.py` – Concurrent line-based TCP server
  - `Task2/serverHTTP.py` – HTTP/1.1 REST API
  - `Task3/genera_cert.py`, `Task3/serverHTTPS.py` – Self-signed SAN certificate, HTTPS sessions, and mTLS server
  - `Task4/serverQUIC.py` – ASGI HTTP/1.1, HTTP/2, and HTTP/3 (QUIC) server with streaming SHA-256
  - `Task5/my_torrc`, `Task5/serverONION.py` – Tor v3 Onion Service configuration and dual-port claim server
- `Lab2/` – Network Fingerprinting (TCP Timestamps & TLS JA4)
  - `Task1/filters.txt` – Wireshark display filters for NAT host identification
  - `Task2/commands.txt` – `tshark` commands for JA4 malware fingerprinting
- `Lab3/` – Wi-Fi Security (WPA2-Personal & KRACK)
  - `Task1/generate_wordlist.py`, `Task1/commands.txt`, `Task1/craccare.pcap` – Targeted wordlist generator, filtered handshake capture, and `aircrack-ng` / Wireshark steps
  - `Task2/filters.txt`, `Task2/xor.py` – Wireshark filters for PN collision detection and known-plaintext CCMP keystream recovery
- `Lab4/` – Bluetooth Low Energy Security (GATT & Smart Lock)
  - `Task1/ricostruisci_log.py` – BLE GATT log deduplication and reassembly
  - `Task2/analyze_pcap.py`, `Task2/server.py` – Smart lock key recovery and live unlock server
