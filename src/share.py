# -*- coding: utf-8 -*-
"""把生成的网站通过局域网共享，手机/平板连同一个 Wi-Fi 即可访问。"""
import os
import socket
import socketserver
from http.server import SimpleHTTPRequestHandler

from . import util


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith(("127.", "169.254.")):
                ips.append(ip)
    except OSError:
        pass
    # 家用 Wi-Fi 的 192.168.x.x 排前面，更容易认
    ips.sort(key=lambda x: (not x.startswith("192.168."), not x.startswith("10.")))
    return ips


class _Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # 安静一点，不刷屏
        pass


def serve(port=8000):
    util.ensure_dirs()
    if not (util.SITE_DIR / "index.html").exists():
        print("还没有生成网站，请先运行 run.bat")
        return
    os.chdir(util.SITE_DIR)
    ips = lan_ips() or ["<没有找到局域网 IP，检查是否连了 Wi-Fi>"]
    line = "=" * 62
    print(line)
    print("  手机打开下列网址（电脑和手机要在同一个 Wi-Fi）:")
    print()
    for ip in ips:
        print(f"      http://{ip}:{port}")
    print()
    print("  提示:")
    print("   · 第一次运行如果 Windows 弹出防火墙提示，请点“允许访问”")
    print("   · 打不开就先确认手机没开流量、连的是同一个 Wi-Fi")
    print("   · 电脑上重新跑一次 run.bat，手机刷新页面就是最新数据")
    print("   · 按 Ctrl+C 或直接关掉窗口即可停止共享")
    print(line)
    socketserver.TCPServer.allow_reuse_address = True
    for candidate in range(port, port + 10):
        try:
            httpd = socketserver.TCPServer(("", candidate), _Handler)
        except OSError:
            continue
        if candidate != port:
            print(f"\n  端口 {port} 被占用，改用 {candidate}，"
                  f"网址里把 {port} 换成 {candidate}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n已停止共享")
        finally:
            httpd.server_close()
        return
    print(f"\n端口 {port}-{port + 9} 都被占用，无法启动。")
