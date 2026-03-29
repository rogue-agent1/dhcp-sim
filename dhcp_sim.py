#!/usr/bin/env python3
"""DHCP server simulator with lease management."""
import sys, time

class Lease:
    def __init__(self, ip, mac, duration=3600):
        self.ip, self.mac, self.duration = ip, mac, duration
        self.start = time.time(); self.renewed = self.start
    def expired(self): return (time.time() - self.renewed) > self.duration
    def renew(self): self.renewed = time.time()

class DHCPServer:
    def __init__(self, subnet, start, end, gateway, dns, lease_time=3600):
        self.subnet, self.gateway, self.dns = subnet, gateway, dns
        self.lease_time = lease_time
        prefix = ".".join(start.split(".")[:3]) + "."
        s, e = int(start.split(".")[-1]), int(end.split(".")[-1])
        self.pool = [f"{prefix}{i}" for i in range(s, e + 1)]
        self.leases = {}  # mac -> Lease
        self.ip_to_mac = {}  # ip -> mac
    def discover(self, mac):
        if mac in self.leases and not self.leases[mac].expired():
            return {"type": "OFFER", "ip": self.leases[mac].ip}
        for ip in self.pool:
            if ip not in self.ip_to_mac:
                return {"type": "OFFER", "ip": ip, "gateway": self.gateway, "dns": self.dns}
        return None
    def request(self, mac, ip):
        if ip not in self.pool: return {"type": "NAK"}
        if ip in self.ip_to_mac and self.ip_to_mac[ip] != mac:
            if not self.leases[self.ip_to_mac[ip]].expired():
                return {"type": "NAK"}
            self._release_ip(ip)
        lease = Lease(ip, mac, self.lease_time)
        self.leases[mac] = lease; self.ip_to_mac[ip] = mac
        return {"type": "ACK", "ip": ip, "gateway": self.gateway, "dns": self.dns, "lease": self.lease_time}
    def release(self, mac):
        if mac in self.leases:
            self._release_ip(self.leases[mac].ip)
            del self.leases[mac]; return True
        return False
    def _release_ip(self, ip): self.ip_to_mac.pop(ip, None)
    def renew(self, mac):
        if mac in self.leases: self.leases[mac].renew(); return True
        return False
    def active_leases(self): return [(l.mac, l.ip) for l in self.leases.values() if not l.expired()]

def main():
    if len(sys.argv) < 2: print("Usage: dhcp_sim.py <demo|test>"); return
    if sys.argv[1] == "test":
        srv = DHCPServer("192.168.1.0/24", "192.168.1.100", "192.168.1.110", "192.168.1.1", "8.8.8.8")
        offer = srv.discover("aa:bb:cc:00:00:01")
        assert offer["type"] == "OFFER"; assert offer["ip"] == "192.168.1.100"
        ack = srv.request("aa:bb:cc:00:00:01", "192.168.1.100")
        assert ack["type"] == "ACK"
        # Second client gets next IP
        offer2 = srv.discover("aa:bb:cc:00:00:02")
        assert offer2["ip"] == "192.168.1.101"
        srv.request("aa:bb:cc:00:00:02", "192.168.1.101")
        assert len(srv.active_leases()) == 2
        # Release
        srv.release("aa:bb:cc:00:00:01")
        assert len(srv.active_leases()) == 1
        # Re-discover gets released IP
        offer3 = srv.discover("aa:bb:cc:00:00:03")
        assert offer3["ip"] == "192.168.1.100"
        # NAK for taken IP
        nak = srv.request("aa:bb:cc:00:00:03", "192.168.1.101")
        assert nak["type"] == "NAK"
        print("All tests passed!")
    else:
        srv = DHCPServer("10.0.0.0/24", "10.0.0.50", "10.0.0.60", "10.0.0.1", "8.8.8.8")
        for mac in ["aa:00:01", "aa:00:02", "aa:00:03"]:
            o = srv.discover(mac); srv.request(mac, o["ip"])
            print(f"  {mac} -> {o['ip']}")

if __name__ == "__main__": main()
