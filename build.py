#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import base64
import subprocess

PNG_BASE64 = (
    # 1x1 PNG (transparent)
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="
)

def ensure_icon(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    png_data = base64.b64decode(PNG_BASE64)
    # Build minimal ICO container wrapping PNG
    # ICONDIR (6 bytes) + ICONDIRENTRY (16 bytes) + PNG data
    width = 1
    height = 1
    reserved = b"\x00\x00"
    ico_type = b"\x01\x00"
    count = b"\x01\x00"
    header = reserved + ico_type + count
    # ICONDIRENTRY
    b_width = (width & 0xFF).to_bytes(1, 'little')
    b_height = (height & 0xFF).to_bytes(1, 'little')
    color_count = b"\x00"  # no palette
    b_reserved = b"\x00"
    planes = (1).to_bytes(2, 'little')
    bitcount = (32).to_bytes(2, 'little')
    bytes_in_res = len(png_data).to_bytes(4, 'little')
    offset = (6 + 16).to_bytes(4, 'little')
    entry = b_width + b_height + color_count + b_reserved + planes + bitcount + bytes_in_res + offset
    ico = header + entry + png_data
    with open(path, 'wb') as f:
        f.write(ico)

def ensure_pyinstaller():
    try:
        import PyInstaller  # noqa: F401
        return True
    except Exception:
        print("Installing PyInstaller...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pyinstaller'])
        return True

def build():
    icon_path = os.path.join('assets', 'app.ico')
    ensure_icon(icon_path)
    ensure_pyinstaller()
    name = 'WiFiCracker'
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--noconfirm', '--clean', '--onefile',
        '--name', name,
        '--icon', icon_path,
        'main.py'
    ]
    print('Running:', ' '.join(cmd))
    subprocess.check_call(cmd)
    exe_path = os.path.join('dist', f'{name}.exe')
    if os.path.exists(exe_path):
        print('Build success:', exe_path)
    else:
        print('Build failed')

if __name__ == '__main__':
    build()
