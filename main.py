#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WiFi密码破解器 - 主程序文件
功能：WiFi扫描、连接、密码破解
版本：1.0
"""

import os
import sys
import logging
import ctypes
from datetime import datetime
from wifi_scanner import WiFiScanner
from wifi_connector import WiFiConnector
from gui_interface import WiFiCrackerGUI

def is_admin():
    """检查当前是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def setup_logging():
    """设置日志记录配置"""
    # 创建logs目录
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # 生成日志文件名
    log_filename = f"logs/wifi_cracker_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    # 统一控制台编码为UTF-8，避免中文输出乱码
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,  # 使用INFO级别
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("=== WiFi密码破解器启动 ===")
    logger.info(f"日志文件：{log_filename}")
    return logger

def main():
    """主函数"""
    try:
        # 设置日志
        logger = setup_logging()
        
        # 检查管理员权限
        if not is_admin():
            logger.warning("当前未以管理员权限运行")
            print("⚠️  警告：当前未以管理员权限运行，WiFi操作可能受限")
            print("💡 建议：右键点击程序，选择'以管理员身份运行'")
            print("")
        
        # 创建WiFi扫描器和连接器
        scanner = WiFiScanner()
        connector = WiFiConnector()
        
        # 启动GUI界面
        logger.info("启动GUI界面")
        app = WiFiCrackerGUI(scanner, connector)
        app.run()
        
        logger.info("=== WiFi密码破解器正常退出 ===")
        
    except Exception as e:
        error_msg = f"程序异常退出：{str(e)}"
        print(f"错误：{error_msg}")
        
        try:
            logging.error(error_msg, exc_info=True)
        except:
            pass
            
        input("按回车键退出...")

if __name__ == "__main__":
    main()
