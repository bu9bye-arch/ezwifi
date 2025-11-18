#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI界面模块
功能：提供用户友好的图形界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import logging
import re
from typing import List, Dict
from wifi_scanner import WiFiScanner
from wifi_connector import WiFiConnector

class WiFiCrackerGUI:
    """WiFi密码破解器GUI类"""
    
    def __init__(self, scanner: WiFiScanner, connector: WiFiConnector):
        """
        初始化GUI界面
        
        参数:
            scanner (WiFiScanner): WiFi扫描器实例
            connector (WiFiConnector): WiFi连接器实例
        """
        self.scanner = scanner
        self.connector = connector
        self.logger = logging.getLogger(__name__)
        
        # GUI状态变量
        self.is_scanning = False
        self.is_cracking = False
        self.current_attempt = 0
        self.max_attempts = 10000
        self.selected_ssid = ""
        self.last_four_digits = ""
        
        # 创建主窗口
        self.create_main_window()
        
        self.logger.info("GUI界面初始化完成")
    
    def create_main_window(self):
        """创建主窗口和界面元素"""
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("WiFi密码破解器")
        
        # 设置窗口大小
        self.root.geometry("700x550")
        self.root.resizable(True, True)
        
        # 创建界面框架
        self.create_wifi_selection_frame()
        self.create_password_input_frame()
        self.create_control_frame()
        self.create_progress_frame()
        self.create_log_frame()
        
        # 初始扫描WiFi网络
        self.scan_wifi_networks()
    
    def create_wifi_selection_frame(self):
        """创建WiFi选择框架"""
        frame = ttk.LabelFrame(self.root, text="第1步：选择WiFi网络", padding=10)
        frame.pack(fill="x", padx=10, pady=5)
        
        # WiFi网络下拉选择
        ttk.Label(frame, text="选择网络:").grid(row=0, column=0, sticky="w")
        
        # 下拉选择框
        self.wifi_combobox = ttk.Combobox(frame, width=35, state="readonly")
        self.wifi_combobox.grid(row=0, column=1, sticky="ew", padx=5)
        
        # 绑定选择事件
        self.wifi_combobox.bind('<<ComboboxSelected>>', self.on_wifi_selected)
        
        # 刷新按钮
        self.refresh_btn = ttk.Button(frame, text="刷新", command=self.scan_wifi_networks)
        self.refresh_btn.grid(row=0, column=2, padx=5)
        
        # 选中的网络显示
        self.selected_ssid_label = ttk.Label(frame, text="尚未选择", foreground="gray")
        self.selected_ssid_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=5)
        
        # 设置列权重
        frame.columnconfigure(1, weight=1)
    
    def create_password_input_frame(self):
        """创建密码输入框架"""
        frame = ttk.LabelFrame(self.root, text="第2步：输入后4位密码", padding=10)
        frame.pack(fill="x", padx=10, pady=5)
        
        # 密码输入说明
        explanation = "请输入您记得的WiFi密码后4位数字（例如：1234）"
        ttk.Label(frame, text=explanation, wraplength=600, foreground="blue").pack(anchor="w", pady=5)
        
        # 密码输入框
        input_frame = ttk.Frame(frame)
        input_frame.pack(fill="x", pady=5)
        
        ttk.Label(input_frame, text="后4位密码:", font=("Arial", 10, "bold")).pack(side="left")
        
        self.password_entry = ttk.Entry(input_frame, width=12, font=("Arial", 14))
        self.password_entry.pack(side="left", padx=5)
        self.password_entry.bind('<KeyRelease>', self.validate_password_input)
        
        # 密码验证状态
        self.password_status_label = ttk.Label(input_frame, text="", font=("Arial", 9))
        self.password_status_label.pack(side="left", padx=10)
    
    def create_control_frame(self):
        """创建控制按钮框架"""
        frame = ttk.LabelFrame(self.root, text="第3步：开始破解", padding=10)
        frame.pack(fill="x", padx=10, pady=5)
        
        # 按钮容器
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x")
        
        # 开始/停止按钮 - 加大尺寸
        self.start_btn = ttk.Button(
            btn_frame, 
            text="开始破解", 
            command=self.start_cracking,
            width=15
        )
        self.start_btn.pack(side="left", padx=5)
        
        # 停止按钮
        self.stop_btn = ttk.Button(
            btn_frame,
            text="停止",
            command=self.stop_cracking,
            state="disabled",
            width=15
        )
        self.stop_btn.pack(side="left", padx=5)
    
    def create_progress_frame(self):
        """创建进度显示框架"""
        frame = ttk.LabelFrame(self.root, text="破解进度", padding=10)
        frame.pack(fill="x", padx=10, pady=5)
        
        # 当前尝试的密码显示
        self.current_password_label = ttk.Label(
            frame, 
            text="等待开始...", 
            font=("Arial", 12, "bold"), 
            foreground="navy"
        )
        self.current_password_label.pack(pady=5)
        
        # 进度条
        self.progress_bar = ttk.Progressbar(frame, orient="horizontal", length=600, mode="determinate")
        self.progress_bar.pack(fill="x", pady=5)
        
        # 进度标签
        progress_frame = ttk.Frame(frame)
        progress_frame.pack(fill="x")
        
        self.progress_label = ttk.Label(progress_frame, text="进度: 0%")
        self.progress_label.pack(side="left")
        
        self.attempt_label = ttk.Label(progress_frame, text="")
        self.attempt_label.pack(side="right")
    
    def create_log_frame(self):
        """创建日志显示框架"""
        frame = ttk.LabelFrame(self.root, text="运行日志", padding=10)
        frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(frame, height=8, wrap=tk.WORD)
        self.log_text.pack(fill="both", expand=True)
        self.log_text.config(state=tk.DISABLED)
    
    def log_message(self, message: str):
        """在日志框中添加消息"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # 同时记录到文件日志
        self.logger.info(message)
    
    def validate_password_input(self, event=None):
        """验证密码输入"""
        password = self.password_entry.get()
        
        if not password:
            self.password_status_label.config(text="", foreground="black")
            return
        
        if not password.isdigit():
            self.password_status_label.config(text="✗ 只能输入数字", foreground="red")
            return
        
        if len(password) != 4:
            self.password_status_label.config(text="✗ 必须是4位", foreground="red")
            return
        
        self.password_status_label.config(text="✓ 输入有效", foreground="green")
        self.last_four_digits = password
    
    def on_wifi_selected(self, event):
        """WiFi网络选择事件处理"""
        selected_text = self.wifi_combobox.get()
        if selected_text:
            # 从显示文本中提取SSID
            ssid_match = re.search(r'^(.+?)\s*\(', selected_text)
            if ssid_match:
                self.selected_ssid = ssid_match.group(1).strip()
            else:
                self.selected_ssid = selected_text
            
            self.selected_ssid_label.config(
                text=f"✓ 已选择: {self.selected_ssid}", 
                foreground="green"
            )
            self.log_message(f"选择WiFi: {self.selected_ssid}")
    
    def scan_wifi_networks(self):
        """扫描WiFi网络"""
        if self.is_scanning:
            return
        
        self.is_scanning = True
        self.refresh_btn.config(state="disabled")
        self.log_message("正在扫描WiFi网络...")
        
        def scan_thread():
            try:
                networks = self.scanner.scan_wifi_networks()
                self.root.after(0, self.update_wifi_list, networks)
            except Exception as e:
                self.root.after(0, lambda: self.log_message(f"扫描失败: {str(e)}"))
            finally:
                self.root.after(0, lambda: setattr(self, 'is_scanning', False))
                self.root.after(0, lambda: self.refresh_btn.config(state="normal"))
        
        threading.Thread(target=scan_thread, daemon=True).start()
    
    def update_wifi_list(self, networks: List[Dict[str, str]]):
        """更新WiFi网络列表"""
        display_values = []
        
        for network in networks:
            ssid = network.get('ssid', '未知')
            signal = network.get('signal_strength', '未知')
            display_text = f"{ssid} (信号: {signal})"
            display_values.append(display_text)
        
        # 更新下拉框
        self.wifi_combobox['values'] = display_values
        
        if display_values:
            self.wifi_combobox.set('')
        
        self.log_message(f"发现 {len(networks)} 个WiFi网络")
    
    def start_cracking(self):
        """开始密码破解过程"""
        # 验证输入
        if not self.selected_ssid:
            messagebox.showerror("错误", "请先选择一个WiFi网络")
            return
        
        if not self.last_four_digits or len(self.last_four_digits) != 4:
            messagebox.showerror("错误", "请输入有效的4位数字密码")
            return
        
        if self.is_cracking:
            return
        
        # 开始破解
        self.is_cracking = True
        self.current_attempt = 0
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress_bar['value'] = 0
        
        self.log_message(f"开始破解: {self.selected_ssid}")
        self.log_message(f"已知后4位: {self.last_four_digits}")
        self.log_message("提示: 每次尝试间隔约2秒，请耐心等待...")
        
        # 在后台线程中执行破解
        threading.Thread(target=self.crack_password, daemon=True).start()
    
    def stop_cracking(self):
        """停止密码破解"""
        self.is_cracking = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.log_message("用户停止了破解过程")
    
    def crack_password(self):
        """密码破解逻辑"""
        password_success = False
        try:
            delay_between_attempts = 2  # 每次尝试间隔2秒
            
            for i in range(10000):  # 0000 到 9999
                if not self.is_cracking:
                    break
                
                # 生成完整密码
                first_four = f"{i:04d}"
                full_password = first_four + self.last_four_digits
                
                # 更新进度
                self.current_attempt = i + 1
                progress = (self.current_attempt / self.max_attempts) * 100
                
                # 更新UI
                self.root.after(0, self.update_progress, progress, full_password)
                
                # 尝试连接
                success, message = self.connector.connect_to_wifi(self.selected_ssid, full_password)
                
                if success:
                    # 连接成功
                    password_success = True
                    self.root.after(0, lambda p=full_password: self.log_message(f"✓ 密码正确: {p}"))
                    self.root.after(0, self.on_crack_success, full_password)
                    break
                else:
                    # 连接失败
                    self.connector.disconnect_wifi()
                    if self.is_cracking:
                        time.sleep(delay_between_attempts)
            
            # 检查结果
            if not self.is_cracking:
                self.root.after(0, lambda: self.log_message("破解已停止"))
            elif not password_success:
                self.root.after(0, self.on_crack_failure)
                
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.log_message(f"异常: {err}"))
        finally:
            self.root.after(0, self.reset_ui)
    
    def update_progress(self, progress: float, current_password: str):
        """更新进度显示"""
        self.progress_bar['value'] = progress
        self.progress_label.config(text=f"进度: {progress:.1f}%")
        self.attempt_label.config(text=f"尝试: {self.current_attempt}/{self.max_attempts}")
        
        # 显示当前尝试的密码
        password_display = f"正在尝试密码: {current_password[:4]}-{current_password[4:]}"
        self.current_password_label.config(text=password_display)
    
    def on_crack_success(self, password: str):
        """破解成功处理"""
        self.log_message(f"✓ 破解成功！密码: {password}")
        
        # 显示成功对话框
        result = messagebox.askyesno(
            "连接成功！", 
            f"成功连接到WiFi网络！\n\nWiFi密码为：{password}\n\n是否复制密码到剪贴板？",
            icon='info'
        )
        
        if result:
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(password)
                self.log_message("✓ 密码已复制到剪贴板")
                messagebox.showinfo("提示", "密码已复制到剪贴板，您可以直接粘贴使用")
            except:
                self.log_message("✗ 复制失败")
    
    def on_crack_failure(self):
        """破解失败处理"""
        self.log_message("✗ 所有组合尝试失败")
        
        messagebox.showwarning(
            "所有组合尝试失败",
            "遗憾！所有可能的密码组合都已尝试，但未能成功连接。\n\n"
            "请检查：\n"
            "1. 后四位密码是否正确\n"
            "2. 目标WiFi信号是否稳定"
        )
    
    def reset_ui(self):
        """重置UI状态"""
        self.is_cracking = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
    
    def run(self):
        """运行GUI应用程序"""
        self.logger.info("启动GUI应用程序")
        
        # 设置窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 启动主循环
        self.root.mainloop()
    
    def on_closing(self):
        """窗口关闭事件处理"""
        if self.is_cracking:
            if messagebox.askokcancel("退出", "破解正在进行中，确定要退出吗？"):
                self.is_cracking = False
                self.root.destroy()
        else:
            self.root.destroy()
