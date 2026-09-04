# -*- coding: utf-8 -*-
"""
天素罗对话气泡组件 (SpeechBubble)
特点：
- 原生圆角漫画气泡风格，带有指向天素罗的小尖角
- 移除导致 Windows Qt5 崩溃的 QGraphicsOpacityEffect，改用稳定高效的绘制与打字机动画
- 随宠物窗口平滑移动，并在指定时间后自动关闭
"""

from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QApplication
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QPainter, QBrush, QPen, QColor, QFont, QPainterPath, QPolygon


class SpeechBubble(QWidget):
    def __init__(self, parent_pet):
        super().__init__()
        self.parent_pet = parent_pet
        
        # 窗口属性：无边框、置顶、透明、工具窗口
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        
        # 文本标签
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self.label.setStyleSheet("color: #4A3525; padding: 10px 14px 18px 14px;")
        
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.setContentsMargins(6, 6, 6, 14)
        
        # 自动隐藏计时器
        self.dismiss_timer = QTimer(self)
        self.dismiss_timer.setSingleShot(True)
        self.dismiss_timer.timeout.connect(self.hide)
        
        # 打字机渐显计时器
        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self._type_step)
        self.full_text = ""
        self.cur_len = 0

    def show_message(self, text: str, duration_ms: int = 5000):
        """显示一段台词气泡"""
        self.full_text = text
        self.cur_len = 0
        
        # 先以完整文本计算合理气泡尺寸与位置
        self.label.setText(text)
        self.adjust_size_and_position()
        self.label.setText("")
        
        # 显示气泡并开启打字机
        self.show()
        self.type_timer.stop()
        self.type_timer.start(35)
        
        # 设置自动消失时间
        total_time = max(duration_ms, len(text) * 40 + 2500)
        self.dismiss_timer.stop()
        self.dismiss_timer.start(total_time)

    def _type_step(self):
        """打字机动画步进"""
        if self.cur_len <= len(self.full_text):
            self.label.setText(self.full_text[:self.cur_len])
            self.cur_len += 1
        else:
            self.type_timer.stop()

    def adjust_size_and_position(self):
        """动态计算气泡大小并贴合在天素罗头顶上方"""
        text_len = len(self.full_text)
        max_w = min(260, max(150, text_len * 16 + 40))
        self.setFixedWidth(max_w)
        self.adjustSize()
        
        if self.parent_pet:
            pet_geo = self.parent_pet.geometry()
            bubble_x = pet_geo.x() + (pet_geo.width() - self.width()) // 2
            bubble_y = pet_geo.y() - self.height() + 8
            
            screen = QApplication.primaryScreen()
            if screen:
                s_geo = screen.availableGeometry()
                bubble_x = max(s_geo.left() + 10, min(s_geo.right() - self.width() - 10, bubble_x))
                bubble_y = max(s_geo.top() + 10, min(s_geo.bottom() - self.height(), bubble_y))
            self.move(bubble_x, bubble_y)

    def paintEvent(self, event):
        """绘制可爱的圆角漫画气泡和小尖角"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height() - 10  # 底部留给小尖角
        
        path = QPainterPath()
        path.addRoundedRect(2, 2, w - 4, h - 4, 14, 14)
        
        # 底部中心朝下的三角形尖角
        arrow_w = 14
        arrow_h = 10
        arrow_cx = w // 2
        arrow_poly = QPolygon([
            QPoint(arrow_cx - arrow_w // 2, h - 2),
            QPoint(arrow_cx + arrow_w // 2, h - 2),
            QPoint(arrow_cx, h + arrow_h - 2)
        ])
        path.addPolygon(arrow_poly)
        
        # 填充暖白背景与金色边框
        painter.fillPath(path, QBrush(QColor(255, 253, 245, 245)))
        painter.strokePath(path, QPen(QColor(255, 185, 45), 2.5))
