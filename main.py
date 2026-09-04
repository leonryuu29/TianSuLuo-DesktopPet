# -*- coding: utf-8 -*-
"""
天素罗 (Tempura Soyo) 桌面宠物入口程序
内置全局异常捕获与诊断日志系统
"""

import os
import sys
import traceback

def log_crash(msg):
    try:
        exe_dir = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
        log_file = os.path.join(exe_dir, "crash_error.log")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass

def global_excepthook(exc_type, exc_value, exc_tb):
    err_str = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    log_crash(f"=== UNHANDLED EXCEPTION ===\n{err_str}")
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = global_excepthook


def main():
    try:
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui import QIcon

        # 启用高分屏支持
        if hasattr(Qt, 'ApplicationAttribute'):
            if hasattr(Qt.ApplicationAttribute, 'AA_EnableHighDpiScaling'):
                QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
            if hasattr(Qt.ApplicationAttribute, 'AA_UseHighDpiPixmaps'):
                QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

        app = QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)  # 保持托盘常驻
        app.setApplicationName("天素罗桌面宠物")
        app.setApplicationDisplayName("天素罗桌面宠物")

        from pet import TianSuLuoPet, get_resource_path

        # 设置程序图标
        icon_path = get_resource_path(os.path.join('assets', 'icon.ico'))
        if os.path.exists(icon_path):
            app.setWindowIcon(QIcon(icon_path))

        # 启动天素罗
        pet = TianSuLuoPet()
        pet.show()

        sys.exit(app.exec_())

    except Exception as e:
        err = traceback.format_exc()
        log_crash(f"=== CRASH IN MAIN ===\n{err}")
        raise


if __name__ == '__main__':
    main()
