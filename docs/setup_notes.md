# Lab Setup Notes

## Overview
Two Ubuntu Server 24.04 VMs in VirtualBox, connected by an isolated
Internal Network (`labnet`). The attacker VM generates normal and
malicious traffic; the target VM runs services and captures packets.

| VM       | Role                          | labnet IP         | Host SSH port |
|----------|-------------------------------|-------------------|---------------|
| attacker | traffic generation, attacks   | 192.168.50.10/24  | 2210          |
| target   | SSH + web server, capture     | 192.168.50.20/24  | 2220          |

## VirtualBox network settings (both VMs)
- Adapter 1: NAT (internet access for apt; SSH from host via port forwarding
  127.0.0.1:<host port> -> guest port 22)
- Adapter 2: Internal Network, name `labnet` (the lab traffic)

## Static IP (netplan)
File: `/etc/netplan/50-cloud-init.yaml`

```yaml
network:
  version: 2
  ethernets:
    enp0s3:
      dhcp4: true
    enp0s8:
      dhcp4: false
      addresses:
        - 192.168.50.20/24   # 192.168.50.10/24 on attacker
```

Apply with: `sudo netplan try`

## Packages
target:
```
sudo apt install -y nginx tshark net-tools dnsutils
```
attacker:
```
sudo apt install -y openssh-server nmap hydra hping3 curl dnsutils net-tools tshark
```

## Verification
- `ping -c 4 192.168.50.20` from attacker: OK
- `ping -c 4 192.168.50.10` from target: OK
- `curl -I http://192.168.50.20` from attacker (nginx check)

## Capture rule
Capture only on the labnet interface so management SSH traffic
(through the NAT adapter) does not pollute the dataset:
```
sudo tshark -i enp0s8 -w capture.pcap
```

## Safety
All attack tools are run only between the two lab VMs on the isolated
internal network, never against any external host.