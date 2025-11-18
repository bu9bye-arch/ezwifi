#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WiFi扫描器模块
功能：扫描可用的WiFi网络并返回网络列表
"""

import subprocess
import re
import logging
from typing import List, Dict
import ctypes
import locale

class WiFiScanner:
    """WiFi扫描器类，负责扫描和获取可用WiFi网络"""
    
    def __init__(self):
        """初始化WiFi扫描器"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("WiFi扫描器初始化完成")
        self.default_encoding = 'utf-8'

    def _get_console_codepage(self) -> int:
        try:
            return ctypes.windll.kernel32.GetConsoleOutputCP()
        except Exception:
            try:
                return ctypes.windll.kernel32.GetACP()
            except Exception:
                return 65001

    def _decode_output(self, data: bytes) -> str:
        cp = self._get_console_codepage()
        preferred = 'utf-8' if cp == 65001 else ('gbk' if cp in (936, 20936) else locale.getpreferredencoding(False) or 'utf-8')
        for enc in [preferred, 'utf-8', 'gbk', 'gb2312']:
            try:
                return data.decode(enc, errors='strict')
            except Exception:
                continue
        return data.decode('utf-8', errors='replace')
    
    def scan_wifi_networks(self) -> List[Dict[str, str]]:
        """
        扫描可用的WiFi网络
        
        返回值:
            List[Dict[str, str]]: WiFi网络列表，每个网络包含SSID和信号强度等信息
        """
        self.logger.info("开始扫描WiFi网络...")
        
        try:
            # 使用netsh命令扫描WiFi网络
            result = subprocess.run(
                ['netsh', 'wlan', 'show', 'networks', 'mode=bssid'],
                capture_output=True,
                text=False,
                timeout=30
            )
            
            if result.returncode != 0:
                self.logger.warning("WiFi扫描命令执行失败")
                return []
            
            # 解析扫描结果
            networks = self._parse_netsh_output(self._decode_output(result.stdout or b''))
            self.logger.info(f"扫描完成，发现 {len(networks)} 个WiFi网络")
            return networks
            
        except subprocess.TimeoutExpired:
            self.logger.error("WiFi扫描超时")
            return []
        except Exception as e:
            self.logger.error(f"WiFi扫描异常：{str(e)}")
            return []
    
    def _parse_netsh_output(self, output: str) -> List[Dict[str, str]]:
        """
        解析netsh命令的输出，提取WiFi网络信息
        
        参数:
            output (str): netsh命令的输出文本
            
        返回值:
            List[Dict[str, str]]: 解析后的WiFi网络列表
        """
        networks = []
        current_network = {}
        
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # 匹配SSID（网络名称）
            if line.startswith('SSID'):
                # 如果已经有一个网络信息，先保存
                if current_network and 'ssid' in current_network:
                    networks.append(current_network)
                    current_network = {}
                
                # 提取SSID名称
                ssid_match = re.search(r'SSID \d+ : (.+)', line)
                if ssid_match:
                    ssid = ssid_match.group(1).strip()
                    if ssid:  # 跳过空SSID
                        current_network['ssid'] = ssid
            
            # 匹配信号强度
            elif '信号' in line or 'Signal' in line:
                signal_match = re.search(r'([\d]+)%', line)
                if signal_match:
                    current_network['signal_strength'] = signal_match.group(1) + '%'
        
        # 添加最后一个网络
        if current_network and 'ssid' in current_network:
            networks.append(current_network)
        
        return networks
