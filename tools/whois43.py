import socket, sys

def query(domain, server, port=43, prefix=""):
    s = socket.create_connection((server, port), timeout=20)
    s.sendall((prefix + domain + "\r\n").encode())
    data = b""
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
    s.close()
    return data.decode("utf-8", "replace")

TARGETS = {
    ".kr": ("whois.kr", ""),
    ".co.kr": ("whois.kr", ""),
    ".com": ("whois.verisign-grs.com", "="),
}

if __name__ == "__main__":
    for d in sys.argv[1:]:
        suffix = ".co.kr" if d.endswith(".co.kr") else (".kr" if d.endswith(".kr") else ".com")
        server, prefix = TARGETS[suffix]
        print("=" * 70)
        print(f"QUERY: {d}  (server={server})")
        try:
            out = query(d, server, prefix=prefix)
        except Exception as e:
            print("ERROR:", e)
            continue
        print(out.strip()[:2500])
