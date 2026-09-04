# -*- coding: utf-8 -*-
"""
Windows 开机自启动管理模块
通过读写注册表 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run 实现安全开机自启
"""

import sys
import os
import winreg

REG_RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "TianSuLuoDesktopPet"


def get_launch_command() -> str:
    """获取启动当前程序的完整命令"""
    if getattr(sys, 'frozen', False):
        # 打包成 exe 的情况
        exe_path = sys.executable
        return f'"{exe_path}"'
    else:
        # Python 脚本模式运行的情况
        script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'main.py'))
        python_exe = sys.executable
        # 如果有 pythonw 则优先使用无黑框的 pythonw
        pythonw = os.path.join(os.path.dirname(python_exe), 'pythonw.exe')
        if os.path.exists(pythonw):
            python_exe = pythonw
        return f'"{python_exe}" "{script_path}"'


def is_auto_start_enabled() -> bool:
    """检查是否已经开启开机自启"""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_PATH, 0, winreg.KEY_READ)
        try:
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return bool(val)
        except WindowsError:
            winreg.CloseKey(key)
            return False
    except Exception as e:
        print(f"检查自启注册表失败: {e}")
        return False


def set_auto_start(enable: bool) -> bool:
    """设置或取消开机自启动"""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_PATH, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
        if enable:
            cmd = get_launch_command()
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            print(f"[天素罗] 成功设置开机自启: {cmd}")
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
                print("[天素罗] 成功关闭开机自启")
            except WindowsError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"[天素罗] 设置开机自启失败: {e}")
        return False
