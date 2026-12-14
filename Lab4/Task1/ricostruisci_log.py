import re
from scapy.all import rdpcap
from scapy.layers.bluetooth import ATT_Handle_Value_Notification
from scapy.layers.bluetooth4LE import BTLE

ACCESS_ADDRESS = 0xE95FA455
HANDLE_LOG = 0x0030

pieces = {}

for pkt in rdpcap("capture-8.pcap"):
    if BTLE in pkt and pkt[BTLE].access_addr == ACCESS_ADDRESS and ATT_Handle_Value_Notification in pkt:
        notif = pkt[ATT_Handle_Value_Notification]
        if notif.gatt_handle == HANDLE_LOG:
            val = bytes(notif.value)
            seq = int.from_bytes(val[:2], "little")
            pieces[seq] = val[2:]

missing = [s for s in range(max(pieces) + 1) if s not in pieces]
if missing:
    print("Missing seq:", missing)

log = b"".join(pieces[s] for s in sorted(pieces)).decode("ascii")
match = re.search(r"\w+\{[^}]*\}", log)
print(match.group() if match else "Flag not found")
