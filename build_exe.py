# -*- coding: utf-8 -*-
"""
天素罗 (TianSuLuo) 单文件 EXE 打包脚本
运行本脚本将自动通过 PyInstaller 将所有代码与图片资源打包为单个独立可执行程序 TianSuLuo.exe
"""

import os
import sys
import shutil
import subprocess

def build():
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(cur_dir)
    print(f"[天素罗] 开始打包工作目录: {cur_dir}")

    # 检查必要资源
    assert os.path.exists('assets/icon.ico'), "缺少 assets/icon.ico"
    assert os.path.exists('assets/idle.png'), "缺少 assets/idle.png"
    assert os.path.exists('assets/crying.png'), "缺少 assets/crying.png"

    # PyInstaller 命令参数
    # --noconsole: 无黑框控制台
    # --onefile: 打包为独立单文件 EXE
    # --add-data: 打包资源目录 (Windows 使用分号 ;)
    # --icon: 程序图标
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconsole",
        "--onefile",
        "--name", "TianSuLuo",
        "--icon", "assets/icon.ico",
        "--add-data", "assets;assets",
        "--clean",
        "-y",
        "main.py"
    ]

    print("[天素罗] 正在执行打包命令:", " ".join(cmd))
    ret = subprocess.run(cmd)
    if ret.returncode != 0:
        print("[天素罗] 打包失败！")
        return False

    # 将生成的 TianSuLuo.exe 从 dist 移动到当前根目录
    dist_exe = os.path.join(cur_dir, 'dist', 'TianSuLuo.exe')
    target_exe = os.path.join(cur_dir, 'TianSuLuo.exe')
    if os.path.exists(dist_exe):
        shutil.copy2(dist_exe, target_exe)
        print(f"\n[天素罗] 打包成功！独立可执行文件已生成在: {target_exe}")
        print("[天素罗] 双击即可直接启动天素罗桌面宠物！")
        return True
    else:
        print(f"[天素罗] 未找到生成的 {dist_exe}")
        return False

if __name__ == '__main__':
    build()
