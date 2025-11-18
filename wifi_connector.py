#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WiFi连接器模块
功能：连接WiFi网络并返回连接状态
"""

import subprocess
import time
import re
import logging
import os
from typing import Tuple
import ctypes
import locale

class WiFiConnector:
    """WiFi连接器类，负责连接WiFi网络和管理连接状态"""
    
    def __init__(self):
        """初始化WiFi连接器"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("WiFi连接器初始化完成")
        self.is_connected = False
        self.current_ssid = ""
        self.default_encoding = 'utf-8'

    def _get_console_codepage(self) -> int:
        try:
            return ctypes.windll.kernel32.GetConsoleOutputCP()
        except Exception:
            try:
                return ctypes.windll.kernel32.GetACP()
            except Exception:
                return 65001

    def _decode_output(self, data: bytes) -> Tuple[str, str]:
        cp = self._get_console_codepage()
        preferred = 'utf-8' if cp == 65001 else ('gbk' if cp in (936, 20936) else locale.getpreferredencoding(False) or 'utf-8')
        for enc in [preferred, 'utf-8', 'gbk', 'gb2312']:
            try:
                text = data.decode(enc, errors='strict')
                return text, enc
            except Exception:
                continue
        return data.decode('utf-8', errors='replace'), 'utf-8'

    def _run_cmd_decode(self, cmd: list, timeout: int | None = None) -> Tuple[int, str, str]:
        try:
            result = subprocess.run(cmd, capture_output=True, text=False, timeout=timeout)
            stdout_text, used_enc = self._decode_output(result.stdout or b'')
            return result.returncode, stdout_text.strip(), used_enc
        except Exception as e:
            self.logger.error(f"命令执行异常: {str(e)}")
            return -1, "", self.default_encoding
    
    def connect_to_wifi(self, ssid: str, password: str) -> Tuple[bool, str]:
        """
        连接到指定的WiFi网络
        
        参数:
            ssid (str): WiFi网络名称
            password (str): WiFi密码
            
        返回值:
            Tuple[bool, str]: (连接是否成功, 状态消息)
        """
        self.logger.info(f"尝试连接WiFi: {ssid}")
        
        if not ssid or not password:
            error_msg = "SSID和密码不能为空"
            self.logger.error(error_msg)
            return False, error_msg
        
        profile_name = ""
        try:
            # 创建WiFi配置文件
            profile_content = self._create_wifi_profile(ssid, password)
            profile_name = f"{ssid}_temp.xml"
            
            # 保存配置文件
            with open(profile_name, 'w', encoding='utf-8') as f:
                f.write(profile_content)
            
            self.logger.info(f"WiFi配置文件已创建: {profile_name}")
            
            # 添加配置文件到系统
            code, out, enc = self._run_cmd_decode(['netsh', 'wlan', 'add', 'profile', f'filename={profile_name}'])
            self.logger.info(f"添加配置文件返回码: {code}")
            self.logger.debug(f"添加配置使用编码: {enc}")
            if out:
                self.logger.info(f"添加配置输出: {out}")
            if code != 0:
                error_msg = f"添加配置失败: {out}"
                self.logger.error(error_msg)
                return False, error_msg
            
            self.logger.info("配置文件添加成功")
            
            # 连接前先确保完全断开
            self.logger.info("连接前先断开现有连接...")
            subprocess.run(['netsh', 'wlan', 'disconnect'], capture_output=True, timeout=5)
            time.sleep(1)  # 等待1秒确保断开完成
            
            # 连接WiFi网络
            # 使用profile name连接，而不是SSID，避免中文编码问题
            code, out, enc = self._run_cmd_decode(['netsh', 'wlan', 'connect', f'name={ssid}'], timeout=30)
            self.logger.info(f"连接命令返回码: {code}")
            self.logger.debug(f"连接命令使用编码: {enc}")
            if out:
                self.logger.info(f"连接输出: {out}")
            
            # 等待连接并检查状态
            max_wait_time = 20  # 增加到20秒，给WiFi更多时间完成验证
            check_interval = 2
            waited_time = 0
            consecutive_connected = 0  # 连续检测到连接的次数
            required_consecutive = 2   # 需要连续2次检测到连接才认为成功
            
            self.logger.info(f"开始轮询检查连接状态，最长等待{max_wait_time}秒")
            
            while waited_time < max_wait_time:
                time.sleep(check_interval)
                waited_time += check_interval
                
                is_connected, status_msg = self.check_connection_status()
                self.logger.info(f"第{waited_time//check_interval}次检查 ({waited_time}秒): {status_msg}")
                
                # 检测到连接，增加计数
                if is_connected:
                    consecutive_connected += 1
                    self.logger.debug(f"连续连接次数: {consecutive_connected}/{required_consecutive}")
                    
                    # 连续多次检测到连接，认为成功
                    if consecutive_connected >= required_consecutive:
                        self.is_connected = True
                        self.current_ssid = ssid
                        success_msg = f"成功连接到: {ssid}"
                        self.logger.info(success_msg)
                        return True, success_msg
                else:
                    # 断开了，重置计数
                    if consecutive_connected > 0:
                        self.logger.debug(f"连接中断，重置计数")
                    consecutive_connected = 0
            
            # 超时后最后检查一次
            is_connected, status_msg = self.check_connection_status()
            self.logger.info(f"最终检查: is_connected={is_connected}, status_msg={status_msg}")
            
            # 如果最终检测到"正在验证"状态，再等待一段时间
            if "正在验证" in status_msg or "authenticating" in status_msg.lower():
                self.logger.info("检测到正在验证状态，再等待10秒...")
                time.sleep(10)
                is_connected_verify, status_msg_verify = self.check_connection_status()
                self.logger.info(f"验证结果: {status_msg_verify}")
                
                if is_connected_verify:
                    reachable, reach_msg = self._verify_network_reachability()
                    if not reachable:
                        self.logger.warning(f"驱动层连接成功但网络不可达: {reach_msg}")
                    self.is_connected = True
                    self.current_ssid = ssid
                    success_msg = f"成功连接到: {ssid}"
                    self.logger.info(success_msg)
                    return True, success_msg
                else:
                    # 如果仍然是验证状态，认为密码错误
                    error_msg = f"密码错误，连接超时: {status_msg_verify}"
                    self.logger.error(error_msg)
                    return False, error_msg
            elif is_connected:
                self.logger.info("最终检测到连接，2秒后再次验证...")
                time.sleep(2)
                is_connected_verify, status_msg_verify = self.check_connection_status()
                self.logger.info(f"验证结果: {status_msg_verify}")
                
                if is_connected_verify:
                    self.is_connected = True
                    self.current_ssid = ssid
                    success_msg = f"成功连接到: {ssid}"
                    self.logger.info(success_msg)
                    return True, success_msg
                else:
                    error_msg = f"连接验证失败: {status_msg_verify}"
                    self.logger.error(error_msg)
                    return False, error_msg
            else:
                error_msg = f"连接超时或失败: {status_msg}"
                self.logger.error(error_msg)
                return False, error_msg
                
        except Exception as e:
            error_msg = f"连接异常: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
        finally:
            # 清理临时文件
            try:
                if profile_name and os.path.exists(profile_name):
                    os.remove(profile_name)
                    self.logger.info(f"临时文件已清理: {profile_name}")
            except:
                pass
    
    def _create_wifi_profile(self, ssid: str, password: str) -> str:
        """
        创建WiFi配置文件XML内容
        
        参数:
            ssid (str): WiFi网络名称
            password (str): WiFi密码
            
        返回值:
            str: WiFi配置文件的XML内容
        """
        # 将SSID转换为十六进制编码（Windows使用UTF-8编码）
        ssid_bytes = ssid.encode('utf-8')
        ssid_hex = ''.join([f'{b:02X}' for b in ssid_bytes])
        
        self.logger.info(f"SSID十六进制编码(UTF-8): {ssid_hex}")
        profile_xml = f'''<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
    <name>{ssid}</name>
    <SSIDConfig>
        <SSID>
            <hex>{ssid_hex}</hex>
            <name>{ssid}</name>
        </SSID>
    </SSIDConfig>
    <connectionType>ESS</connectionType>
    <connectionMode>manual</connectionMode>
    <MSM>
        <security>
            <authEncryption>
                <authentication>WPA2PSK</authentication>
                <encryption>AES</encryption>
                <useOneX>false</useOneX>
            </authEncryption>
            <sharedKey>
                <keyType>passPhrase</keyType>
                <protected>false</protected>
                <keyMaterial>{password}</keyMaterial>
            </sharedKey>
        </security>
    </MSM>
</WLANProfile>'''
        
        return profile_xml
    
    def check_connection_status(self) -> Tuple[bool, str]:
        """
        检查当前WiFi连接状态
        
        返回值:
            Tuple[bool, str]: (是否已连接, 状态消息)
        """
        try:
            code, output, used_encoding = self._run_cmd_decode(['netsh', 'wlan', 'show', 'interfaces'])
            if code != 0 or not output:
                self.logger.warning("无法获取连接状态")
                return False, "无法获取连接状态"
            self.logger.debug(f"使用编码: {used_encoding}")
            self.logger.debug(f"netsh输出显示内容:\n{output}")

            if ('SSID' not in output) and ('状态' not in output) and ('State' not in output):
                self.logger.debug("检测到可能的编码异常，尝试UTF-8代码页重试")
                retry_cmd = ['cmd', '/c', 'chcp', '65001', '>', 'NUL', '&&', 'netsh', 'wlan', 'show', 'interfaces']
                code, output, used_encoding = self._run_cmd_decode(retry_cmd)
                self.logger.debug(f"重试使用编码: {used_encoding}")
                self.logger.debug(f"重试输出:\n{output}")
            
            # 优先依据状态字段判断
            
            # 提取SSID
            ssid_match = re.search(r'SSID\s*[：:]\s*(.+)', output)
            if not ssid_match:
                self.logger.debug("SSID匹配失败")
                return False, "未找到SSID信息"
            
            connected_ssid = ssid_match.group(1).strip()
            self.logger.debug(f"提取到SSID: {connected_ssid}")
            
            # 提取状态 - 查找包含状态的行
            state = "未知状态"
            lines = output.split('\n')
            for line in lines:
                # 查找状态行
                if ('状态' in line or '鐘態' in line or '鐘舵' in line) and ':' in line:
                    parts = line.split(':', 1)
                    if len(parts) > 1:
                        state = parts[1].strip()
                        self.logger.debug(f"提取到状态: {state}")
                        break
                elif ('State' in line or 'Status' in line) and ':' in line:
                    parts = line.split(':', 1)
                    if len(parts) > 1:
                        state = parts[1].strip()
                        self.logger.debug(f"提取到英文状态: {state}")
                        break
            
            # 检查状态
            if "已连接" in state or "connected" in state.lower():
                return True, f"已连接到: {connected_ssid}"
            elif "正在验证" in state or "正在驗證" in state or "楠岃瘉" in state or "姝ｅ湪楠岃瘉" in state or "authenticating" in state.lower():
                return False, f"状态: {state}"
            else:
                return False, f"状态: {state}"
                
        except Exception as e:
            self.logger.error(f"检查状态异常: {str(e)}")
            return False, f"检查状态异常: {str(e)}"
    
    def _verify_network_reachability(self) -> Tuple[bool, str]:
        code, out, enc = self._run_cmd_decode(['ping', '-n', '2', '8.8.8.8'], timeout=10)
        if code == 0 and ('TTL=' in out or 'ms' in out or '往返' in out):
            return True, "网络可达"
        return False, "网络不可达"
    
    def disconnect_wifi(self) -> Tuple[bool, str]:
        """
        断开当前WiFi连接
        
        返回值:
            Tuple[bool, str]: (断开是否成功, 状态消息)
        """
        self.logger.info("断开WiFi连接")
        
        try:
            code, out, enc = self._run_cmd_decode(['netsh', 'wlan', 'disconnect'])
            if code == 0:
                self.is_connected = False
                self.current_ssid = ""
                success_msg = "已断开连接"
                self.logger.info(success_msg)
                return True, success_msg
            else:
                error_msg = "断开失败"
                self.logger.error(error_msg)
                return False, error_msg
                
        except Exception as e:
            error_msg = f"断开异常: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg
