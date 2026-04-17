#!/usr/bin/env python3
"""
╔══════════════════════════════════════════╗
║           D-SCAN  Port Scanner           ║
║        github.com/dorukcodes            ║
╚══════════════════════════════════════════╝
"""

import socket
import sys
import argparse
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# ─── ANSI Colors ────────────────────────────────────────────
RED     = "\033[91m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
CYAN    = "\033[96m"
WHITE   = "\033[97m"
GRAY    = "\033[90m"
RESET   = "\033[0m"
BOLD    = "\033[1m"

# ─── Common ports & service names ───────────────────────────
COMMON_PORTS = {
    21:   "FTP",
    22:   "SSH",
    23:   "Telnet",
    25:   "SMTP",
    53:   "DNS",
    80:   "HTTP",
    110:  "POP3",
    135:  "RPC",
    139:  "NetBIOS",
    143:  "IMAP",
    443:  "HTTPS",
    445:  "SMB",
    3306: "MySQL",
    3389: "RDP",
    5432: "PostgreSQL",
    5900: "VNC",
    6379: "Redis",
    8080: "HTTP-Alt",
    8443: "HTTPS-Alt",
    27017:"MongoDB",
}

open_ports   = []
lock         = threading.Lock()

# ─── Banner ──────────────────────────────────────────────────
def print_banner():
    print(f"""
{CYAN}{BOLD}
  ██████╗       ███████╗ ██████╗ █████╗ ███╗   ██╗
  ██╔══██╗      ██╔════╝██╔════╝██╔══██╗████╗  ██║
  ██║  ██║█████╗███████╗██║     ███████║██╔██╗ ██║
  ██║  ██║╚════╝╚════██║██║     ██╔══██║██║╚██╗██║
  ██████╔╝      ███████║╚██████╗██║  ██║██║ ╚████║
  ╚═════╝       ╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═══╝
{RESET}{GRAY}              by dorukcodes — port scanner v1.0{RESET}
""")

# ─── Scan a single port ──────────────────────────────────────
def scan_port(host: str, port: int, timeout: float) -> tuple[int, bool]:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            result = s.connect_ex((host, port))
            return port, result == 0
    except (socket.error, OSError):
        return port, False

# ─── Grab banner from open port ─────────────────────────────
def grab_banner(host: str, port: int, timeout: float = 2.0) -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect((host, port))
            s.send(b"HEAD / HTTP/1.0\r\n\r\n")
            banner = s.recv(1024).decode(errors="ignore").strip()
            first_line = banner.split("\n")[0][:60]
            return first_line if first_line else ""
    except Exception:
        return ""

# ─── Resolve hostname ────────────────────────────────────────
def resolve_host(host: str) -> str:
    try:
        return socket.gethostbyname(host)
    except socket.gaierror:
        print(f"\n{RED}[!] Host çözümlenemedi: {host}{RESET}\n")
        sys.exit(1)

# ─── Main scan function ──────────────────────────────────────
def run_scan(host: str, ports: list[int], timeout: float, threads: int, banner: bool):
    ip = resolve_host(host)

    print(f"  {WHITE}Hedef   : {CYAN}{host}{RESET}  {GRAY}({ip}){RESET}")
    print(f"  {WHITE}Portlar : {YELLOW}{ports[0]} → {ports[-1]}{RESET}  {GRAY}({len(ports)} port){RESET}")
    print(f"  {WHITE}Thread  : {YELLOW}{threads}{RESET}")
    print(f"  {WHITE}Başlangıç: {GRAY}{datetime.now().strftime('%H:%M:%S')}{RESET}")
    print(f"\n  {GRAY}{'─'*46}{RESET}")
    print(f"  {GRAY}{'PORT':<8}{'DURUM':<12}{'SERVİS':<14}{'BANNER'}{RESET}")
    print(f"  {GRAY}{'─'*46}{RESET}")

    found = []

    with ThreadPoolExecutor(max_workers=threads) as ex:
        futures = {ex.submit(scan_port, ip, p, timeout): p for p in ports}
        for future in as_completed(futures):
            port, is_open = future.result()
            if is_open:
                service = COMMON_PORTS.get(port, "unknown")
                info = ""
                if banner:
                    info = grab_banner(ip, port)
                found.append((port, service, info))

    found.sort(key=lambda x: x[0])

    for port, service, info in found:
        tag    = f"{GREEN}●  AÇIK{RESET}"
        s_col  = f"{CYAN}{service:<14}{RESET}"
        b_col  = f"{GRAY}{info}{RESET}" if info else ""
        print(f"  {YELLOW}{port:<8}{RESET}{tag:<20}{s_col}{b_col}")

    return found

# ─── Summary ─────────────────────────────────────────────────
def print_summary(found: list, total: int, elapsed: float):
    print(f"\n  {GRAY}{'─'*46}{RESET}")
    closed = total - len(found)
    print(f"\n  {GREEN}●  Açık    : {len(found)}{RESET}")
    print(f"  {GRAY}○  Kapalı  : {closed}{RESET}")
    print(f"  {WHITE}⏱  Süre    : {elapsed:.2f}s{RESET}")

    if found:
        print(f"\n  {YELLOW}⚠  Dikkat:{RESET}")
        for port, service, _ in found:
            tip = risk_tip(port)
            if tip:
                print(f"  {GRAY}  [{port}/{service}] {tip}{RESET}")

    print()

# ─── Risk tips per port ──────────────────────────────────────
def risk_tip(port: int) -> str:
    tips = {
        21:   "FTP şifresiz veri aktarır, mümkünse SFTP kullan.",
        22:   "SSH açık — brute-force'a karşı fail2ban kur.",
        23:   "Telnet tamamen şifresiz! Kapat.",
        25:   "SMTP açık — spam relay kontrolü yap.",
        3389: "RDP açık — VPN arkasına al veya kapat.",
        5900: "VNC açık — şifre koruması var mı kontrol et.",
        445:  "SMB açık — EternalBlue gibi exploitlere dikkat!",
        6379: "Redis açık — auth olmadan erişilebilir olabilir.",
        27017:"MongoDB açık — auth zorunlu yap.",
    }
    return tips.get(port, "")

# ─── Port range parser ───────────────────────────────────────
def parse_ports(port_arg: str) -> list[int]:
    ports = []
    for part in port_arg.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-")
            ports.extend(range(int(start), int(end) + 1))
        else:
            ports.append(int(part))
    return sorted(set(ports))

# ─── CLI ─────────────────────────────────────────────────────
def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="D-SCAN — Python Port Scanner by dorukcodes",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("host",
        help="Hedef IP veya hostname  (örn: 192.168.1.1 / scanme.nmap.org)")
    parser.add_argument("-p", "--ports",
        default="1-1024",
        help="Port aralığı veya liste\n"
             "  Örnekler: -p 80\n"
             "            -p 1-1024\n"
             "            -p 22,80,443,3306\n"
             "  Varsayılan: 1-1024")
    parser.add_argument("-t", "--threads",
        type=int, default=200,
        help="Eş zamanlı thread sayısı (varsayılan: 200)")
    parser.add_argument("--timeout",
        type=float, default=0.5,
        help="Bağlantı timeout süresi saniye (varsayılan: 0.5)")
    parser.add_argument("-b", "--banner",
        action="store_true",
        help="Açık portlardan banner çekmeye çalış")
    parser.add_argument("--top",
        action="store_true",
        help="Sadece yaygın 20 portu tara")

    args = parser.parse_args()

    if args.top:
        ports = sorted(COMMON_PORTS.keys())
    else:
        try:
            ports = parse_ports(args.ports)
        except ValueError:
            print(f"{RED}[!] Geçersiz port formatı. Örnek: -p 1-1024 veya -p 22,80,443{RESET}")
            sys.exit(1)

    if not ports or min(ports) < 1 or max(ports) > 65535:
        print(f"{RED}[!] Port aralığı 1-65535 arasında olmalı.{RESET}")
        sys.exit(1)

    start_time = datetime.now()

    try:
        found = run_scan(
            host    = args.host,
            ports   = ports,
            timeout = args.timeout,
            threads = args.threads,
            banner  = args.banner,
        )
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[!] Tarama iptal edildi.{RESET}\n")
        sys.exit(0)

    elapsed = (datetime.now() - start_time).total_seconds()
    print_summary(found, len(ports), elapsed)


if __name__ == "__main__":
    main()
