# -*- coding: utf-8 -*-
"""
天素罗 (Tempura Soyo) 桌面宠物核心系统
全新升级：
- 🤖 【大模型 AI 智能对话与自定义人设】：
    * 异步一键获取模型列表 (GET /v1/models)，支持下拉快速选择与自定义输入；
    * 支持自定义网络代理端口 (http / https / socks5 科学上网)；
    * 异步流式 SSE 请求，60 FPS 满帧物理打字机输出，主界面丝滑 0 卡顿；
    * 现代化配置面板，内置纯正炸虾天素罗 Prompt，支持用户自由编辑与一键恢复默认；
    * 多行换行输入框（Enter 自然换行，专属【🍟 发送】按钮，支持 Ctrl+Enter）；
    * 离线与报错优雅降级，无 Key / 断网自动走内置台词库。
- 🍟 【持续投喂开关模式】：开启后成为持续开关，鼠标在屏幕任意处点一下就掉落一片薯片，天素罗跑来捡吃，右键或Esc轻松关闭！
- 🌸 【温情退出仪式感】：挥动小脚脚泛起爱心与真挚告别台词。
- 📊 【独立系统硬件/CPU监控联动】：随电脑高负载加速摇晃与冒汗。
- 🏃 【自定义散步速度】：多档调节。
- 🥚 【卵卵(50%)超微尺寸】：文字清晰防截断防遮挡。
- 🎬 【60 FPS 柔顺重力物理】
"""

import os
import sys
import math
import json
import random
import time
import psutil

from PyQt5.QtWidgets import (
    QWidget, QMenu, QAction, QActionGroup, QSystemTrayIcon,
    QApplication
)
from PyQt5.QtCore import (
    Qt, QTimer, QPoint, QPointF, QRect, QRectF
)
from PyQt5.QtGui import (
    QPainter, QPixmap, QIcon, QCursor, QColor, QFont, QFontMetrics,
    QPen, QBrush, QPainterPath, QPolygonF
)

from dialogues import (
    get_click_quote, get_eat_quote, get_drag_quote,
    get_drop_quote, get_idle_quote, get_sleep_quote,
    get_spin_quote, get_jump_quote, get_walk_quote,
    get_discover_chip_quote, get_fetch_eat_quote,
    get_farewell_quote, get_cpu_high_quote, get_cpu_normal_quote,
    get_wall_start_quote, get_wall_quote, get_random_duo_interaction,
    POMODORO_WORK_START, POMODORO_WORK_END,
    HEALTH_WATER_REMINDER, HEALTH_REST_REMINDER
)
from ai_dialogue import (
    AIWorkerThread, AISettingsDialog, ChatInputWidget,
    DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT
)
import sound
import startup
from mischief import MischiefMixin


def get_resource_path(relative_path: str) -> str:
    """优先查找外部 assets/，若无则使用打包内置资源"""
    exe_dir = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
    external_path = os.path.join(exe_dir, relative_path)
    if os.path.exists(external_path):
        return external_path
    
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    
    return external_path


class Particle:
    """轻量级动态粒子（包含品客/乐事马鞍弧形薯片与超频汗滴）"""
    def __init__(self, x, y, p_type="heart"):
        self.x = float(x)
        self.y = float(y)
        self.p_type = p_type  # "heart", "crumb", "zzz", "star", "tear", "sweat"
        self.life = 1.0
        self.decay = random.uniform(0.012, 0.024)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-4.0, 4.0)
        
        if p_type == "heart":
            self.vx = random.uniform(-0.5, 0.5)
            self.vy = random.uniform(-1.2, -0.6)
            self.size = random.uniform(8, 14)
        elif p_type == "crumb":
            self.vx = random.uniform(-2.2, 2.2)
            self.vy = random.uniform(-2.5, -0.6)
            self.size = random.uniform(5.5, 9.5)
        elif p_type == "star":
            angle = random.uniform(0, math.pi * 2)
            spd = random.uniform(1.0, 2.5)
            self.vx = math.cos(angle) * spd
            self.vy = math.sin(angle) * spd
            self.size = random.uniform(6, 11)
        elif p_type == "zzz":
            self.vx = random.uniform(0.15, 0.4)
            self.vy = random.uniform(-0.5, -0.2)
            self.size = random.uniform(10, 16)
        elif p_type in ["tear", "sweat"]:
            self.vx = random.uniform(-1.0, 1.0)
            self.vy = random.uniform(0.4, 1.8)
            self.size = random.uniform(4, 7)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rotation += self.rot_speed
        if self.p_type in ["crumb", "tear", "sweat"]:
            self.vy += 0.08  # 60FPS 重力微步
        self.life -= self.decay
        return self.life > 0


class DroppedChipWidget(QWidget):
    """桌面上掉落的独立可捡起马鞍形乐事/品客大薯片 (带物理重力加速自由落体与地面弹跳)"""
    active_chips = []

    def __init__(self, x: int, y: int):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(75, 75)
        
        self.chip_pixmap = QPixmap(get_resource_path(os.path.join('assets', 'chip.png')))
        
        # 获取所在屏幕的地面底部坐标
        screen = QApplication.screenAt(QPoint(x, y)) or QApplication.primaryScreen()
        screen_geo = screen.availableGeometry() if screen else QApplication.primaryScreen().availableGeometry()
        floor_y = screen_geo.bottom() - 62
        
        self.cur_x = float(x - 37)
        self.cur_y = float(y - 20)
        self.target_y = float(floor_y)
        
        # 物理重力加速度：若在空中点击则真实下落至地面，若在地面附近则轻微弹跳
        if self.cur_y >= self.target_y - 15:
            self.cur_y = self.target_y
            self.vy = -3.2
        else:
            self.vy = 2.0  # 初始向下重力加速
            
        self.gravity = 0.58
        self.is_grounded = False
        self.bounce_count = 0
        self.consumed = False
        self.targeted_by_pet = False
        
        self.move(int(self.cur_x), int(self.cur_y))
        self.show()
        
        DroppedChipWidget.active_chips.append(self)
        
        self.fall_timer = QTimer(self)
        self.fall_timer.timeout.connect(self._update_physics)
        self.fall_timer.start(16)  # 60 FPS
        
        # 18秒无宠物捡起自动淡出，防止桌面永久残留
        QTimer.singleShot(18000, self._auto_fade)

    def _update_physics(self):
        if not self.is_grounded:
            self.vy += self.gravity
            self.cur_y += self.vy
            if self.cur_y >= self.target_y:
                self.cur_y = self.target_y
                self.bounce_count += 1
                if self.bounce_count < 3:
                    self.vy = -self.vy * 0.42
                else:
                    self.vy = 0
                    self.is_grounded = True
                    self.fall_timer.stop()
            self.move(int(self.cur_x), int(self.cur_y))
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        if not self.chip_pixmap.isNull():
            painter.drawPixmap(0, 0, 75, 75, self.chip_pixmap)
        else:
            painter.translate(37, 37)
            cw, ch = 55, 32
            chip_path = QPainterPath()
            chip_path.moveTo(-cw/2, -ch/3)
            chip_path.quadTo(0, -ch*0.9, cw/2, -ch/3)
            chip_path.quadTo(cw*0.4, ch*0.8, -cw/2, ch*0.4)
            chip_path.closeSubpath()
            painter.setPen(QPen(QColor(218, 140, 15), 1.5))
            painter.setBrush(QColor(255, 205, 50))
            painter.drawPath(chip_path)

    def consume(self):
        if self.consumed:
            return
        self.consumed = True
        if self in DroppedChipWidget.active_chips:
            DroppedChipWidget.active_chips.remove(self)
        self.close()

    def _auto_fade(self):
        if not self.consumed:
            self.consume()


class ChipDropOverlay(QWidget):
    """
    全屏幕半透明持续投喂拾取层：
    - 填充 1/255 微透遮罩（人眼完全不可见），确保 Windows DWM 强制捕获全屏任意像素的鼠标点击！
    - 支持跨越多显示器的完整虚拟屏幕区域
    - 鼠标指针跟随半透明金黄大薯片预览 + 顶部操作提示条
    - 处于开启状态时，鼠标在屏幕任意处点左键都会在该处落下一片薯片！
    - 点右键或按 Esc 键随时退出投喂模式。
    """
    current_instance = None

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        
        # 跨越全部多显示器的完整虚拟屏幕区域
        geo = QRect()
        for screen in QApplication.screens():
            geo = geo.united(screen.geometry())
        self.setGeometry(geo)
        
        self.chip_pixmap = QPixmap(get_resource_path(os.path.join('assets', 'chip.png')))
        self.cur_mouse_pos = None
        
        ChipDropOverlay.current_instance = self
        self.show()
        self.raise_()
        self.activateWindow()

    def mouseMoveEvent(self, event):
        self.cur_mouse_pos = event.pos()
        self.update()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            click_pos = event.globalPos()
            PetManager.drop_chip_at_pos(click_pos.x(), click_pos.y())
            self.cur_mouse_pos = event.pos()
            self.update()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            PetManager.set_continuous_drop_mode(False)
            event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            PetManager.set_continuous_drop_mode(False)
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        # 1. 核心修复：填充 1/255 微透遮罩（alpha=1），人眼 100% 无法察觉，但强制 Windows DWM 捕获全屏所有鼠标点击！
        painter.fillRect(self.rect(), QColor(0, 0, 0, 1))
        
        # 2. 顶部温馨半透明操作提示胶囊
        screen_top = self.rect().top()
        center_x = self.rect().center().x()
        banner_w = 420
        banner_h = 36
        banner_rect = QRectF(center_x - banner_w / 2, screen_top + 16, banner_w, banner_h)
        
        painter.setPen(QPen(QColor(255, 185, 45, 220), 2))
        painter.setBrush(QColor(255, 253, 246, 235))
        painter.drawRoundedRect(banner_rect, 18, 18)
        
        painter.setPen(QColor(120, 65, 20))
        painter.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        painter.drawText(banner_rect, int(Qt.AlignmentFlag.AlignCenter), "🍟 投喂模式进行中：点击任意处丢薯片 | 右键/Esc 退出")
        
        # 3. 鼠标指针跟随的半透明金黄小薯片光标预览
        if self.cur_mouse_pos:
            mx = self.cur_mouse_pos.x()
            my = self.cur_mouse_pos.y()
            if not self.chip_pixmap.isNull():
                painter.setOpacity(0.85)
                painter.drawPixmap(mx + 10, my + 10, 48, 48, self.chip_pixmap)
                painter.setOpacity(1.0)
            else:
                painter.setPen(QPen(QColor(218, 140, 15, 200), 1.5))
                painter.setBrush(QColor(255, 205, 50, 200))
                painter.drawEllipse(mx + 10, my + 10, 32, 20)

    def closeEvent(self, event):
        ChipDropOverlay.current_instance = None
        super().closeEvent(event)


class PetManager:
    """多宠物与桌面掉落物中央调度器"""
    pets = []
    last_interaction_time = 0.0
    shared_proximity_timer = None
    continuous_drop_active = False

    @classmethod
    def register(cls, pet):
        if pet not in cls.pets:
            cls.pets.append(pet)
        if cls.shared_proximity_timer is None:
            cls.shared_proximity_timer = QTimer()
            cls.shared_proximity_timer.timeout.connect(cls.check_proximity_interactions)
            cls.shared_proximity_timer.start(300)

    @classmethod
    def unregister(cls, pet):
        if pet in cls.pets:
            cls.pets.remove(pet)

    @classmethod
    def save_primary(cls):
        """共用设置只由主天素罗写入配置"""
        for p in cls.pets:
            if p.is_primary:
                p._save_config()

    @classmethod
    def set_all_skin(cls, skin_name: str):
        """同步切换所有在场天素罗的玩偶皮肤材质"""
        for p in cls.pets:
            p.skin_theme = skin_name
            p._load_sprites()
            p.update()
            if hasattr(p, 'skin_actions'):
                for s_name, act in p.skin_actions.items():
                    act.setChecked(s_name == skin_name)

    @classmethod
    def spawn_new_pet(cls, source_pet=None):
        new_pet = TianSuLuoPet(is_primary=False)
        screen = new_pet._get_screen_geometry()
        
        if source_pet:
            new_x = max(screen.left() + 50, min(screen.right() - new_pet.width() - 50, source_pet.x() + random.choice([-220, 220])))
            new_y = source_pet.y()
        else:
            new_x = random.randint(screen.left() + 100, screen.right() - new_pet.width() - 100)
            new_y = screen.bottom() - new_pet.height()
            
        new_pet.move(int(new_x), int(new_y))
        new_pet.show()
        new_pet.spin_cheer()
        new_pet.show_message("哦耶！又有一只圆滚滚的天素罗来陪好人类啦！")
        return new_pet

    @classmethod
    def set_continuous_drop_mode(cls, enable: bool):
        """设置持续投喂开关状态"""
        cls.continuous_drop_active = enable
        
        if enable:
            if ChipDropOverlay.current_instance is None:
                ChipDropOverlay()
            for p in cls.pets:
                p.show_message("🍟 连续投喂模式开启！点击屏幕任意处丢薯片，右键或按Esc关闭哦！", duration_ms=4000)
                if hasattr(p, 'drop_chip_action'):
                    p.drop_chip_action.setChecked(True)
        else:
            if ChipDropOverlay.current_instance is not None:
                try:
                    ChipDropOverlay.current_instance.close()
                except:
                    pass
                ChipDropOverlay.current_instance = None
            for p in cls.pets:
                p.show_message("投喂模式已关闭，天素罗吃得好饱饱！", duration_ms=3000)
                if hasattr(p, 'drop_chip_action'):
                    p.drop_chip_action.setChecked(False)

    @classmethod
    def drop_chip_at_pos(cls, drop_x: int, drop_y: int):
        chip = DroppedChipWidget(drop_x, drop_y)
        
        # 智能匹配离薯片最近且处于闲置状态的天素罗去捡
        best_pet = None
        min_d = 999999
        for p in cls.pets:
            if p.is_drag_active or p.is_quitting:
                continue
            d = abs(p.x() + p.width() // 2 - drop_x)
            if p.state in [p.STATE_IDLE, p.STATE_WALK, p.STATE_HAPPY]:
                d -= 1000  # 空闲天素罗最高优先级
            if d < min_d:
                min_d = d
                best_pet = p
                
        if best_pet:
            best_pet.fetch_chip(chip)

    @classmethod
    def spin_all(cls):
        for p in cls.pets:
            p.spin_cheer()

    @classmethod
    def set_all_infinite_spin(cls, enable: bool):
        for p in cls.pets:
            p.toggle_infinite_spin(enable)

    @classmethod
    def feed_all(cls):
        for p in cls.pets:
            p.feed_chips()

    @classmethod
    def gather_all(cls):
        screen = QApplication.primaryScreen().availableGeometry()
        base_x = screen.right() - 260
        for idx, p in enumerate(cls.pets):
            p.state = p.STATE_IDLE
            p.is_falling = False
            p.is_wall_climbing = False
            p.base_rotation = 0.0
            target_x = max(screen.left(), base_x - idx * int(220 * p.scale_factor))
            target_y = screen.bottom() - p.height()
            p.move(target_x, target_y)
            p.show_message("哦耶！天素罗全员集合完毕！")

    @classmethod
    def check_proximity_interactions(cls):
        now = time.time()
        if now - cls.last_interaction_time < 12.0:
            return
        if len(cls.pets) < 2:
            return
            
        for i in range(len(cls.pets)):
            for j in range(i + 1, len(cls.pets)):
                p1 = cls.pets[i]
                p2 = cls.pets[j]
                
                if p1.is_drag_active or p2.is_drag_active:
                    continue
                if p1.state not in [p1.STATE_IDLE, p1.STATE_WALK]:
                    continue
                if p2.state not in [p2.STATE_IDLE, p2.STATE_WALK]:
                    continue
                if p1.is_wall_climbing or p2.is_wall_climbing:
                    continue
                    
                dist = math.hypot(p1.x() - p2.x(), p1.y() - p2.y())
                if dist < 230:
                    cls.last_interaction_time = now
                    cls._trigger_duo_story(p1, p2)
                    return

    @classmethod
    def _trigger_duo_story(cls, p1, p2):
        if p1.x() < p2.x():
            p1.walk_direction = 1
            p2.walk_direction = -1
        else:
            p1.walk_direction = -1
            p2.walk_direction = 1
            
        p1.state = p1.STATE_HAPPY
        p2.state = p2.STATE_HAPPY
        
        duo_data = get_random_duo_interaction()
        i_type = duo_data["type"]
        
        p1.show_message(duo_data["a_msg"], duration_ms=4500)
        
        def p2_reply():
            if p2 in cls.pets:
                p2.show_message(duo_data["b_msg"], duration_ms=4500)
                if i_type == "share_chips":
                    p1.feed_chips()
                    p2.feed_chips()
                elif i_type == "spin_together":
                    p1.spin_cheer()
                    p2.spin_cheer()
                elif i_type == "cuddle":
                    p1.state = p1.STATE_HAPPY
                    p2.state = p2.STATE_HAPPY
                    
        QTimer.singleShot(2600, p2_reply)


class TianSuLuoPet(MischiefMixin, QWidget):
    STATE_IDLE = "idle"
    STATE_WALK = "walk"
    STATE_FETCH_CHIP = "fetch_chip"
    STATE_DRAG = "drag"
    STATE_EAT = "eat"
    STATE_HAPPY = "happy"
    STATE_SLEEP = "sleep"
    STATE_SPIN = "spin"
    STATE_JUMP = "jump"
    STATE_WALL_CLIMB = "wall_climb"
    STATE_FAREWELL = "farewell"

    def __init__(self, is_primary: bool = True):
        super().__init__()
        self.is_primary = is_primary
        self.is_quitting = False
        
        # 1. 窗口属性
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        # 2. 基础尺寸体系（高宽自适应画布，为顶部对话气泡提供充裕呼吸空间）
        self.canvas_base_w = 280
        self.canvas_base_h = 320
        self.pet_base_size = 190
        self.scale_factor = 1.0
        self.speed_factor = 1.0  # 散步速度倍率
        self.skin_theme = "classic"  # "classic" (经典毛绒炸虾) | "clay" (光滑橡皮泥粘土版)
        self.skin_actions = {}
        self.is_infinite_spin = False  # 持续旋转风火轮模式开关
        self.always_on_top = True
        
        # 3. 大模型 AI 对话与人设配置（支持自定义网络代理与动态模型列表）
        self.ai_config = {
            "enabled": False,
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "",
            "proxy": "",
            "model": "deepseek-chat",
            "system_prompt": DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT
        }
        self.ai_history = []
        self.chat_input_widget = None
        self.active_ai_thread = None
        self.is_ai_streaming = False
        self.current_ai_stream_text = ""
        
        # 4. 独立系统硬件监控模式
        self.cpu_monitor_enabled = False
        self.current_cpu_percent = 0.0
        self.cpu_wobble_boost = 1.0
        
        # 5. 配置文件路径
        exe_dir = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
        self.config_path = os.path.join(exe_dir, 'config.json')
        
        # 6. 加载图片素材
        self.pixmaps = {}
        if self.is_primary:
            self._load_config()
        self._load_sprites()
        
        # 7. 动画、物理与粒子 (60 FPS 丝滑微步)
        self.state = self.STATE_IDLE
        self.anim_tick = 0
        self.wobble_angle = 0.0
        self.base_rotation = 0.0
        self.scale_y_mod = 1.0
        self.jump_offset_y = 0.0
        self.walk_direction = 1
        self.base_walk_speed = 1.6
        self.walk_steps_left = 0
        self.spin_angle = 0.0
        self.particles = []
        self.target_chip = None
        
        # 飞檐走壁蜘蛛侠模式
        self.is_wall_climbing = False
        self.wall_edge = "bottom"
        self.base_climb_speed = 2.0
        
        # 鼠标与拖拽
        self.is_mouse_pressed = False
        self.is_drag_active = False
        self.press_global_pos = QPoint()
        self.drag_offset = QPoint()
        
        # 60 FPS 柔顺重力物理
        self.velocity_y = 0.0
        self.gravity = 0.58
        self.is_falling = False
        
        # 闲置对话气泡
        self.idle_time = 0
        self.bubble_text = ""
        self.bubble_cur_text = ""
        self.bubble_visible = False
        
        self.type_timer = QTimer(self)
        self.type_timer.timeout.connect(self._type_step)
        
        self.dismiss_timer = QTimer(self)
        self.dismiss_timer.setSingleShot(True)
        self.dismiss_timer.timeout.connect(self._hide_bubble)
        
        # 番茄钟与健康提醒
        self.pomodoro_active = False
        self.pomodoro_seconds_left = 25 * 60
        self.water_reminder_enabled = True
        self.water_timer_count = 0
        
        # 欠打模式
        self._init_mischief()
        
        # 8. 窗口尺寸设置
        self._update_window_size()
        
        # 9. 注册管理器
        PetManager.register(self)
        
        # 10. 托盘与菜单
        self._init_tray()
        
        # 11. 核心定时器 (60 FPS 丝滑物理，16ms 周期)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._update_animation)
        self.anim_timer.start(16)
        
        # 12. 行为决策定时器 (每 1 秒)
        self.behavior_timer = QTimer(self)
        self.behavior_timer.timeout.connect(self._update_behavior)
        self.behavior_timer.start(1000)
        
        # 13. 独立硬件监控定时器 (每 1.5 秒)
        self.cpu_timer = QTimer(self)
        self.cpu_timer.timeout.connect(self._check_hardware_stats)
        if self.cpu_monitor_enabled:
            self.cpu_timer.start(1500)
        
        if self.is_primary:
            QTimer.singleShot(500, lambda: self.show_message("哦耶！天素罗来陪好人类啦！今天也要一起吃乐事品客大薯片片哦！"))

    def _load_sprites(self):
        """根据当前皮肤材质动态加载精灵素材"""
        prefix = "clay_" if self.skin_theme == "clay" else ""
        sprite_names = ['idle', 'crying', 'eating', 'sleeping', 'happy', 'chip']
        for name in sprite_names:
            if name == 'chip':
                path = get_resource_path(os.path.join('assets', 'chip.png'))
            else:
                skin_path = get_resource_path(os.path.join('assets', f'{prefix}{name}.png'))
                if not os.path.exists(skin_path):
                    skin_path = get_resource_path(os.path.join('assets', f'{name}.png'))
                path = skin_path
                
            if os.path.exists(path):
                self.pixmaps[name] = QPixmap(path)
            else:
                self.pixmaps[name] = QPixmap(200, 200)
                self.pixmaps[name].fill(Qt.transparent)

    def set_skin(self, skin_name: str):
        """切换天素罗的玩偶材质外观"""
        self.skin_theme = skin_name
        PetManager.set_all_skin(skin_name)
        if skin_name == "clay":
            self.show_message("🎨 变身！光滑Q弹橡皮泥粘土天素罗登场！滑溜溜、糯叽叽，摸起来超治愈哦！")
        else:
            self.show_message("🍤 变身！经典毛绒天妇罗炸虾玩偶登场！香酥酥、软乎乎最可爱啦！")
        self.spin_cheer()
        if self.is_primary:
            self._save_config()

    def _get_screen_geometry(self) -> QRect:
        pos = QCursor.pos()
        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        if screen:
            return screen.availableGeometry()
        return QRect(0, 0, 1920, 1080)

    def _update_window_size(self):
        cw = int(self.canvas_base_w * self.scale_factor)
        ch = int(self.canvas_base_h * self.scale_factor)
        self.resize(cw, ch)

    def _init_tray(self):
        icon_path = get_resource_path(os.path.join('assets', 'icon.ico'))
        self.tray_icon = QSystemTrayIcon(self)
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
            self.setWindowIcon(QIcon(icon_path))
        else:
            self.tray_icon.setIcon(QIcon(self.pixmaps.get('idle', QPixmap())))
            
        self.tray_icon.setToolTip("天素罗 (Tempura Soyo) 桌面宠物")
        
        self.menu = QMenu()
        self.menu.setStyleSheet("""
            QMenu {
                background-color: #FFFDF7;
                border: 2px solid #FFC247;
                border-radius: 10px;
                padding: 6px;
                font-family: "Microsoft YaHei";
                font-size: 13px;
                color: #4A3525;
            }
            QMenu::item {
                padding: 6px 24px 6px 12px;
                border-radius: 6px;
            }
            QMenu::item:selected {
                background-color: #FFE6A3;
                color: #A34E00;
                font-weight: bold;
            }
            QMenu::separator {
                height: 1px;
                background-color: #F0E3CC;
                margin: 4px 8px;
            }
        """)
        
        # 1. 投喂与基础互动（升级为持续开关模式）
        self.drop_chip_action = QAction("🍟 投喂模式：点击屏幕丢薯片 (持续开/关)", self, checkable=True)
        self.drop_chip_action.setChecked(PetManager.continuous_drop_active)
        self.drop_chip_action.triggered.connect(PetManager.set_continuous_drop_mode)
        self.menu.addAction(self.drop_chip_action)

        feed_action = QAction("😋 喂天素罗吃乐事/品客薯片", self)
        feed_action.triggered.connect(self.feed_chips)
        self.menu.addAction(feed_action)
        
        # 声音与欠打模式
        self.mischief_action = QAction("😈 欠打模式 (碰瓷/躲鼠标/乱爬墙)", self, checkable=True)
        self.mischief_action.triggered.connect(self.toggle_mischief)
        self.menu.addAction(self.mischief_action)

        sound_menu = self.menu.addMenu("🔊 声音")
        self.sound_action = QAction("🔊 开启音效", self, checkable=True)
        self.sound_action.triggered.connect(self.toggle_sound)
        sound_menu.addAction(self.sound_action)
        shout_action = QAction("📢 喊一声欧耶", self)
        shout_action.triggered.connect(self.shout)
        sound_menu.addAction(shout_action)
        cry_action = QAction("😭 嗯哼嗯哼哭一个", self)
        cry_action.triggered.connect(lambda: self.cry_on_demand())
        sound_menu.addAction(cry_action)
        sound_menu.addSeparator()
        volume_group = QActionGroup(self)
        self.volume_actions = {}
        for label, val in [("🔈 小声", 0.3), ("🔉 正常", 0.6), ("📣 吵死人", 1.0)]:
            act = QAction(label, self, checkable=True)
            act.triggered.connect(lambda checked, v=val: self.set_volume(v))
            volume_group.addAction(act)
            sound_menu.addAction(act)
            self.volume_actions[val] = act
        self.menu.aboutToShow.connect(self._sync_shared_actions)
        self._sync_shared_actions()

        # 2. 大模型 AI 智能对话模块
        ai_menu = self.menu.addMenu("🤖 大模型 AI 智能对话")
        chat_now_action = QAction("💬 呼叫天素罗聊天 (打开输入框)", self)
        chat_now_action.triggered.connect(self.open_chat_input)
        ai_menu.addAction(chat_now_action)

        self.ai_enable_action = QAction("✨ 启用 AI 智能对话", self, checkable=True)
        self.ai_enable_action.setChecked(self.ai_config.get("enabled", False))
        self.ai_enable_action.triggered.connect(self.toggle_ai_enabled)
        ai_menu.addAction(self.ai_enable_action)

        ai_settings_action = QAction("⚙️ AI 大模型与人设配置...", self)
        ai_settings_action.triggered.connect(self.open_ai_settings)
        ai_menu.addAction(ai_settings_action)

        clear_memory_action = QAction("🧹 清空对话记忆 (开启新话题)", self)
        clear_memory_action.triggered.connect(self.clear_ai_memory)
        ai_menu.addAction(clear_memory_action)
        
        spin_action = QAction("🌀 转圈圈欢呼！", self)
        spin_action.triggered.connect(self.spin_cheer)
        self.menu.addAction(spin_action)

        self.infinite_spin_action = QAction("🌪️ 持续旋转风火轮模式 (一直转不停)", self, checkable=True)
        self.infinite_spin_action.setChecked(self.is_infinite_spin)
        self.infinite_spin_action.triggered.connect(self.toggle_infinite_spin)
        self.menu.addAction(self.infinite_spin_action)

        pet_action = QAction("✨ 摸摸头头贴贴", self)
        pet_action.triggered.connect(self.pet_head)
        self.menu.addAction(pet_action)

        jump_action = QAction("🦘 开心跳一跳", self)
        jump_action.triggered.connect(self.jump_cheer)
        self.menu.addAction(jump_action)

        self.wall_action = QAction("🧗 蜘蛛侠飞檐走壁模式", self, checkable=True)
        self.wall_action.setChecked(self.is_wall_climbing)
        self.wall_action.triggered.connect(self.toggle_wall_climb)
        self.menu.addAction(self.wall_action)

        walk_action = QAction("🚶 桌面散散步", self)
        walk_action.triggered.connect(self.start_walk)
        self.menu.addAction(walk_action)
        
        chat_action = QAction("💬 听天素罗说说话", self)
        chat_action.triggered.connect(self.say_random_quote)
        self.menu.addAction(chat_action)
        
        self.sleep_action = QAction("💤 让天素罗去睡大觉", self)
        self.sleep_action.triggered.connect(self.toggle_sleep)
        self.menu.addAction(self.sleep_action)
        
        self.menu.addSeparator()
        
        # 3. 散步与巡逻速度自定义（天素罗最神速的脚脚！）
        speed_menu = self.menu.addMenu("🏃 散步/巡逻速度调节")
        speed_group = QActionGroup(self)
        speed_options = [
            ("🐢 慢吞吞 (0.6x)", 0.6),
            ("🚶 悠闲散步 (1.0x 默认)", 1.0),
            ("🏃 飞快的跑跑 (1.6x)", 1.6),
            ("⚡ 神速的脚脚 (2.5x 最高档)", 2.5),
        ]
        for label, val in speed_options:
            act = QAction(label, self, checkable=True)
            if abs(self.speed_factor - val) < 0.08:
                act.setChecked(True)
            act.triggered.connect(lambda checked, v=val: self.set_speed(v))
            speed_group.addAction(act)
            speed_menu.addAction(act)
            
        # 4. 多天素罗同屏与派对
        multi_menu = self.menu.addMenu("👥 多天素罗同屏与派对")
        spawn_action = QAction("➕ 召唤一只新天素罗伙伴", self)
        spawn_action.triggered.connect(lambda: PetManager.spawn_new_pet(self))
        multi_menu.addAction(spawn_action)
        
        spin_all_action = QAction("🌀 全体天素罗转圈圈派对！", self)
        spin_all_action.triggered.connect(PetManager.spin_all)
        multi_menu.addAction(spin_all_action)

        infinite_spin_all_action = QAction("🌪️ 全体持续旋转风火轮 (开/关)", self)
        infinite_spin_all_action.triggered.connect(lambda: PetManager.set_all_infinite_spin(not self.is_infinite_spin))
        multi_menu.addAction(infinite_spin_all_action)
        
        feed_all_action = QAction("🍟 全体天素罗吃薯片派对！", self)
        feed_all_action.triggered.connect(PetManager.feed_all)
        multi_menu.addAction(feed_all_action)

        gather_action = QAction("👥 全员集合到右下角", self)
        gather_action.triggered.connect(PetManager.gather_all)
        multi_menu.addAction(gather_action)

        if not self.is_primary:
            despawn_action = QAction("➖ 遣返当前这只天素罗", self)
            despawn_action.triggered.connect(self.despawn)
            multi_menu.addAction(despawn_action)
        
        self.menu.addSeparator()
        
        # 5. 独立托盘专区：系统性能与硬件监控联动模式 (完全独立)
        hw_menu = self.menu.addMenu("📊 硬件与 CPU 负载监控联动 (独立工具)")
        self.cpu_monitor_action = QAction("☑️ 启用 CPU 负载动态响应 (负载越高摇晃越欢)", self, checkable=True)
        self.cpu_monitor_action.setChecked(self.cpu_monitor_enabled)
        self.cpu_monitor_action.triggered.connect(self.toggle_cpu_monitor)
        hw_menu.addAction(self.cpu_monitor_action)
        
        cpu_status_action = QAction("💡 播报当前电脑 CPU 状态", self)
        cpu_status_action.triggered.connect(self.say_cpu_status)
        hw_menu.addAction(cpu_status_action)

        self.menu.addSeparator()
        
        self.pomodoro_action = QAction("⏰ 开启25分钟专注番茄钟", self)
        self.pomodoro_action.triggered.connect(self.toggle_pomodoro)
        self.menu.addAction(self.pomodoro_action)
        
        # 6. 玩偶材质与皮肤外观切换 (经典毛绒炸虾 / 光滑橡皮泥粘土版)
        skin_menu = self.menu.addMenu("🎨 玩偶材质/皮肤切换")
        skin_group = QActionGroup(self)
        self.skin_actions = {}
        
        classic_act = QAction("🍤 经典天妇罗毛绒炸虾 (默认)", self, checkable=True)
        classic_act.setChecked(self.skin_theme == "classic")
        classic_act.triggered.connect(lambda: self.set_skin("classic"))
        skin_group.addAction(classic_act)
        skin_menu.addAction(classic_act)
        self.skin_actions["classic"] = classic_act
        
        clay_act = QAction("🎨 光滑Q弹橡皮泥粘土版 (社区特制)", self, checkable=True)
        clay_act.setChecked(self.skin_theme == "clay")
        clay_act.triggered.connect(lambda: self.set_skin("clay"))
        skin_group.addAction(clay_act)
        skin_menu.addAction(clay_act)
        self.skin_actions["clay"] = clay_act

        # 7. 尺寸档位：卵卵 (50%), 小小 (75%), 饱饱 (100% 默认), 肥肥 (125%), 巨无霸 (160%)
        scale_menu = self.menu.addMenu("📏 调整天素罗大小")
        scale_group = QActionGroup(self)
        size_options = [
            ("🥚 卵卵 (50%)", 0.5),
            ("🐣 小小 (75%)", 0.75),
            ("🍤 饱饱 (100% 默认)", 1.0),
            ("🍔 肥肥 (125%)", 1.25),
            ("🦖 巨无霸 (160%)", 1.6),
        ]
        for label, val in size_options:
            act = QAction(label, self, checkable=True)
            if abs(self.scale_factor - val) < 0.06:
                act.setChecked(True)
            act.triggered.connect(lambda checked, v=val: self.set_scale(v))
            scale_group.addAction(act)
            scale_menu.addAction(act)
            
        reset_pos_action = QAction("📍 找回天素罗 (回到右下角)", self)
        reset_pos_action.triggered.connect(self.reset_position)
        self.menu.addAction(reset_pos_action)

        self.menu.addSeparator()
        
        self.top_action = QAction("📌 总是置顶显示", self, checkable=True)
        self.top_action.setChecked(self.always_on_top)
        self.top_action.triggered.connect(self.toggle_always_on_top)
        self.menu.addAction(self.top_action)
        
        if self.is_primary:
            self.startup_action = QAction("🚀 开机自启动", self, checkable=True)
            self.startup_action.setChecked(startup.is_auto_start_enabled())
            self.startup_action.triggered.connect(self.toggle_auto_start)
            self.menu.addAction(self.startup_action)
        
        self.water_action = QAction("💧 喝水与健康提醒", self, checkable=True)
        self.water_action.setChecked(self.water_reminder_enabled)
        self.water_action.triggered.connect(self.toggle_water_reminder)
        self.menu.addAction(self.water_action)
        
        self.menu.addSeparator()
        
        exit_action = QAction("❌ 拜拜天素罗 (退出全部)", self)
        exit_action.triggered.connect(self.quit_app)
        self.menu.addAction(exit_action)
        
        if self.is_primary:
            self.tray_icon.setContextMenu(self.menu)
            self.tray_icon.show()
            self.tray_icon.activated.connect(self._on_tray_activated)

    def _sync_shared_actions(self):
        """声音和欠打开关由所有天素罗共用，打开菜单时同步勾选状态"""
        self.mischief_action.setChecked(MischiefMixin.mischief_enabled)
        self.sound_action.setChecked(sound.box.enabled)
        for val, act in self.volume_actions.items():
            act.setChecked(abs(val - sound.box.volume) < 0.05)

    def toggle_mischief(self, checked: bool):
        MischiefMixin.mischief_enabled = checked
        if checked:
            self.taunt()
        else:
            self.show_message("哼，天素罗会乖乖的。大概。", duration_ms=3000)
        PetManager.save_primary()

    def toggle_sound(self, checked: bool):
        sound.box.enabled = checked
        if checked:
            sound.box.play("ouye")
        else:
            sound.box.stop_all()
        PetManager.save_primary()

    def set_volume(self, value: float):
        sound.box.volume = value
        sound.box.play("ouye")
        PetManager.save_primary()

    def _spawn_particle(self, p_type: str):
        pet_size = self.pet_base_size * self.scale_factor
        cx = self.width() // 2 + random.uniform(-0.2, 0.2) * pet_size
        cy = self.height() - 10 * self.scale_factor - pet_size * 0.5
        self.particles.append(Particle(cx, cy, p_type))

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.pet_head()

    # ==================== 大模型 AI 对话与人设交互系统 ====================
    def open_chat_input(self):
        """呼出多行悬浮输入框"""
        if self.is_quitting:
            return
        if self.chat_input_widget is None:
            self.chat_input_widget = ChatInputWidget()
            self.chat_input_widget.message_sent.connect(self.send_user_message_to_ai)
            
        self.chat_input_widget.popup_beside(self)

    def toggle_ai_enabled(self, checked: bool):
        self.ai_config["enabled"] = checked
        if checked:
            if not self.ai_config.get("api_key"):
                self.show_message("✨ AI 智能对话已启用！记得在右键菜单【⚙️ AI 与人设配置】中填入 API Key 才能聊天哦！")
            else:
                self.show_message("哦耶！大模型 AI 智能对话已开启！点击天素罗随时跟我聊天吧！")
        else:
            self.show_message("AI 智能对话已关闭，天素罗切换回本地离线台词模式~")
        if self.is_primary:
            self._save_config()

    def open_ai_settings(self):
        """打开 AI、代理与自定义人设配置面板"""
        dialog = AISettingsDialog(self.ai_config, parent=self)
        if dialog.exec_() == AISettingsDialog.Accepted:
            self.ai_config = dialog.get_config()
            self.ai_enable_action.setChecked(self.ai_config.get("enabled", False))
            self.show_message("哦耶！AI 大模型配置、代理与人设提示词已保存生效！")
            if self.is_primary:
                self._save_config()

    def clear_ai_memory(self):
        """清空对话记忆"""
        self.ai_history.clear()
        if self.chat_input_widget:
            self.chat_input_widget._clear_view()
        self.show_message("🧹 对话记忆已清空，天素罗准备好跟好人类聊新话题啦！哦耶！")

    def send_user_message_to_ai(self, user_text: str):
        """向大模型后台发送消息"""
        if not user_text:
            return
            
        if self.chat_input_widget:
            self.chat_input_widget.append_message("user", user_text)
            
        # 未开启或未配置 API Key 时提示并优雅走本地台词
        if not self.ai_config.get("enabled") or not self.ai_config.get("api_key"):
            self.show_message(f"好人类对天素罗说：“{user_text[:20]}...”\n（提示：在右键菜单【⚙️ AI 与人设配置】填入 API Key 即可解锁大模型智能畅聊哦！）", duration_ms=6000)
            return
            
        if self.active_ai_thread and self.active_ai_thread.isRunning():
            self.active_ai_thread.cancel()
            
        self.state = self.STATE_HAPPY
        self.is_ai_streaming = True
        self.current_ai_stream_text = ""
        self.show_message("天素罗正在认真思考好人类的话语中...", duration_ms=15000)
        
        thread = AIWorkerThread(
            base_url=self.ai_config.get("base_url", "https://api.deepseek.com/v1"),
            api_key=self.ai_config.get("api_key", ""),
            model=self.ai_config.get("model", "deepseek-chat"),
            system_prompt=self.ai_config.get("system_prompt", DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT),
            user_prompt=user_text,
            proxy=self.ai_config.get("proxy", ""),
            history=self.ai_history
        )
        thread.chunk_received.connect(self._on_ai_chunk)
        thread.reply_completed.connect(lambda reply: self._on_ai_reply_completed(user_text, reply))
        thread.error_occurred.connect(self._on_ai_error)
        self.active_ai_thread = thread
        thread.start()

    def _on_ai_chunk(self, chunk: str):
        """流式 SSE Token 逐字打字机气泡刷新"""
        self.current_ai_stream_text += chunk
        self.bubble_text = self.current_ai_stream_text
        self.bubble_cur_text = self.current_ai_stream_text
        self.bubble_visible = True
        self.dismiss_timer.stop()
        self.dismiss_timer.start(12000)
        self.update()

    def _on_ai_reply_completed(self, user_msg: str, ai_reply: str):
        """对话完成记录历史并触发欢呼"""
        self.is_ai_streaming = False
        self.ai_history.append({"role": "user", "content": user_msg})
        self.ai_history.append({"role": "assistant", "content": ai_reply})
        if self.chat_input_widget:
            self.chat_input_widget.append_message("assistant", ai_reply)
        
        self.show_message(ai_reply, duration_ms=max(6500, len(ai_reply) * 90))
        if random.random() < 0.4:
            self.spin_cheer()

    def _on_ai_error(self, err_msg: str):
        """大模型接口报错优雅展示"""
        self.is_ai_streaming = False
        if self.chat_input_widget:
            self.chat_input_widget.append_message("assistant", f"⚠️ 接口报错: {err_msg}")
        self.show_message(f"哦漏！{err_msg}", duration_ms=7000)

    # ==================== 硬件 CPU 监控联动系统 (独立托盘专区) ====================
    def toggle_cpu_monitor(self, checked: bool):
        self.cpu_monitor_enabled = checked
        if checked:
            self.cpu_timer.start(1500)
            self.show_message("哦耶！系统 CPU 负载监控联动已开启！天素罗会根据电脑热度摇晃哦！")
        else:
            self.cpu_timer.stop()
            self.cpu_wobble_boost = 1.0
            self.tray_icon.setToolTip("天素罗 (Tempura Soyo) 桌面宠物")
            self.show_message("系统 CPU 监控已关闭，天素罗恢复正常悠闲状态~")
        if self.is_primary:
            self._save_config()

    def _check_hardware_stats(self):
        if not self.cpu_monitor_enabled:
            return
        try:
            cpu_usage = psutil.cpu_percent(interval=None)
            mem_usage = psutil.virtual_memory().percent
            self.current_cpu_percent = cpu_usage
            
            self.tray_icon.setToolTip(f"天素罗 | 💻 CPU: {cpu_usage:.1f}% | 🧠 内存: {mem_usage:.1f}%")
            
            if cpu_usage > 75.0:
                self.cpu_wobble_boost = 1.0 + (cpu_usage - 50.0) / 20.0
                if random.random() < 0.2 and not self.bubble_visible:
                    self.show_message(f"呼哧呼哧！CPU 占用 {cpu_usage:.0f}% 啦！电脑好烫，天素罗拼命散热中！", duration_ms=4500)
                cx = self.width() // 2 + random.randint(-20, 20)
                cy = self.height() // 2 - 10
                self.particles.append(Particle(cx, cy, "sweat"))
            elif cpu_usage > 40.0:
                self.cpu_wobble_boost = 1.0 + (cpu_usage - 40.0) / 60.0
            else:
                self.cpu_wobble_boost = 1.0
        except Exception:
            pass

    def say_cpu_status(self):
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory().percent
            if cpu > 70.0:
                self.show_message(f"报告好人类！当前 CPU 占用 {cpu:.1f}%，内存 {mem:.1f}%！电脑在超频全速运转哦！")
            else:
                self.show_message(f"报告好人类！当前 CPU 占用 {cpu:.1f}%，内存 {mem:.1f}%，系统很凉爽，平稳运行中！哦耶！")
        except:
            self.show_message("天素罗正在检查好人类的电脑硬件呢~")

    # ==================== 对话气泡系统 (支持 50% 卵卵微型尺寸清晰防裁切) ====================
    def show_message(self, text: str, duration_ms: int = 5000):
        self.is_pomodoro_bubble = False
        self.bubble_text = text
        self.bubble_cur_text = ""
        self.bubble_visible = True
        
        self.type_timer.stop()
        self.type_timer.start(25)
        
        total_time = max(duration_ms, len(text) * 35 + 2500)
        self.dismiss_timer.stop()
        self.dismiss_timer.start(total_time)
        self.update()

    def _type_step(self):
        if self.is_ai_streaming or getattr(self, 'is_pomodoro_bubble', False):
            return  # AI 流式或番茄钟倒计时常驻时无需打字机效果
        if len(self.bubble_cur_text) < len(self.bubble_text):
            self.bubble_cur_text = self.bubble_text[:len(self.bubble_cur_text) + 1]
            self.update()
        else:
            self.type_timer.stop()

    def _hide_bubble(self):
        if getattr(self, 'pomodoro_active', False):
            # 番茄钟专注期间临时互动消息结束，自动无缝切回常驻倒计时显示
            mins = self.pomodoro_seconds_left // 60
            secs = self.pomodoro_seconds_left % 60
            self.bubble_text = f"🍅 专注中 {mins:02d}:{secs:02d}"
            self.bubble_cur_text = self.bubble_text
            self.bubble_visible = True
            self.is_pomodoro_bubble = True
            self.type_timer.stop()
            self.dismiss_timer.stop()
            self.update()
            return
            
        self.bubble_visible = False
        self.bubble_cur_text = ""
        self.is_pomodoro_bubble = False
        self.update()

    # ==================== 捡薯片互动系统 ====================
    def fetch_chip(self, chip: DroppedChipWidget):
        if self.is_drag_active or self.is_quitting:
            return
        if self.is_wall_climbing:
            self.toggle_wall_climb(False)
            
        self.target_chip = chip
        self.state = self.STATE_FETCH_CHIP
        self.idle_time = 0
        self.show_message(get_discover_chip_quote(), duration_ms=4000)

    # ==================== 飞檐走壁蜘蛛侠巡逻系统 ====================
    def _get_edge_pos(self, edge: str, offset_coord: int) -> QPoint:
        screen = self._get_screen_geometry()
        w = self.width()
        h = self.height()
        foot_margin = int(14 * self.scale_factor)
        
        if edge == "bottom":
            x = max(screen.left() - foot_margin, min(screen.right() - w + foot_margin, offset_coord))
            y = screen.bottom() - h + foot_margin
            return QPoint(int(x), int(y))
        elif edge == "right":
            x = screen.right() - w + foot_margin
            y = max(screen.top() - foot_margin, min(screen.bottom() - h + foot_margin, offset_coord))
            return QPoint(int(x), int(y))
        elif edge == "top":
            x = max(screen.left() - foot_margin, min(screen.right() - w + foot_margin, offset_coord))
            y = screen.top() - foot_margin
            return QPoint(int(x), int(y))
        elif edge == "left":
            x = screen.left() - foot_margin
            y = max(screen.top() - foot_margin, min(screen.bottom() - h + foot_margin, offset_coord))
            return QPoint(int(x), int(y))
        return QPoint(int(offset_coord), int(screen.bottom() - h))

    def snap_to_closest_edge(self, global_x: int, global_y: int):
        screen = self._get_screen_geometry()
        w = self.width()
        h = self.height()
        
        d_bottom = abs(global_y - (screen.bottom() - h))
        d_right = abs(global_x - (screen.right() - w))
        d_top = abs(global_y - screen.top())
        d_left = abs(global_x - screen.left())
        
        min_d = min(d_bottom, d_right, d_top, d_left)
        self.spin_angle = 0.0
        
        if min_d == d_right:
            self.wall_edge = "right"
            self.base_rotation = -90.0
            pos = self._get_edge_pos("right", global_y)
            self.show_message("哦耶！天素罗吸附到右边墙壁啦！", duration_ms=3500)
        elif min_d == d_top:
            self.wall_edge = "top"
            self.base_rotation = 180.0
            pos = self._get_edge_pos("top", global_x)
            self.show_message("哦耶！天素罗吸附到天花板啦！倒挂金钩！", duration_ms=3500)
        elif min_d == d_left:
            self.wall_edge = "left"
            self.base_rotation = 90.0
            pos = self._get_edge_pos("left", global_y)
            self.show_message("哦耶！天素罗吸附到左边墙壁啦！", duration_ms=3500)
        else:
            self.wall_edge = "bottom"
            self.base_rotation = 0.0
            pos = self._get_edge_pos("bottom", global_x)
            self.show_message("哦耶！天素罗脚脚稳稳踩在地面啦！", duration_ms=3500)
            
        self.move(pos)
        self.is_wall_climbing = True
        self.wall_action.setChecked(True)
        self.state = self.STATE_WALL_CLIMB
        self.is_falling = False

    def toggle_wall_climb(self, checked: bool = None):
        self.idle_time = 0
        if checked is None:
            self.is_wall_climbing = not self.is_wall_climbing
        else:
            self.is_wall_climbing = checked
            
        self.wall_action.setChecked(self.is_wall_climbing)
        
        if self.is_wall_climbing:
            self.snap_to_closest_edge(self.x(), self.y())
        else:
            self.is_falling = True
            self.base_rotation = 0.0
            self.state = self.STATE_IDLE
            self.show_message("哦耶！天素罗从小吸盘降落回地面啦！")

    def _update_wall_climbing(self):
        screen = self._get_screen_geometry()
        w = self.width()
        h = self.height()
        foot_margin = int(14 * self.scale_factor)
        
        t = self.anim_tick * 0.14 * self.cpu_wobble_boost
        self.scale_y_mod = 1.0 + 0.04 * abs(math.sin(t))
        self.wobble_angle = self.base_rotation + 4.0 * math.sin(t)
        
        if self.anim_tick % 12 == 0:
            cx = w // 2 + random.randint(-20, 20)
            cy = h // 2 + random.randint(-20, 20)
            self.particles.append(Particle(cx, cy, "star"))
            
        if self._clumsy_step():
            return
            
        cur_x = self.x()
        cur_y = self.y()
        spd = self._climb_boost * max(1.0, self.base_climb_speed * self.speed_factor * self.scale_factor * (1.0 if not self.cpu_monitor_enabled else min(2.0, self.cpu_wobble_boost)))
        
        if self.wall_edge == "bottom":
            self.base_rotation = 0.0
            new_x = cur_x + spd
            corner_limit = screen.right() - w + foot_margin
            if new_x >= corner_limit:
                new_x = corner_limit
                self.wall_edge = "right"
                self.base_rotation = -90.0
                self.show_message(get_wall_quote("corner"), duration_ms=3000)
            pos = self._get_edge_pos("bottom", int(new_x))
            self.move(int(new_x), pos.y())
            
        elif self.wall_edge == "right":
            self.base_rotation = -90.0
            new_y = cur_y - spd
            corner_limit = screen.top() - foot_margin
            if new_y <= corner_limit:
                new_y = corner_limit
                self.wall_edge = "top"
                self.base_rotation = 180.0
                self.show_message(get_wall_quote("top"), duration_ms=4500)
            pos = self._get_edge_pos("right", int(new_y))
            self.move(pos.x(), int(new_y))
            
        elif self.wall_edge == "top":
            self.base_rotation = 180.0
            new_x = cur_x - spd
            corner_limit = screen.left() - foot_margin
            if new_x <= corner_limit:
                new_x = corner_limit
                self.wall_edge = "left"
                self.base_rotation = 90.0
                self.show_message(get_wall_quote("corner"), duration_ms=3000)
            pos = self._get_edge_pos("top", int(new_x))
            self.move(int(new_x), pos.y())
            
        elif self.wall_edge == "left":
            self.base_rotation = 90.0
            new_y = cur_y + spd
            corner_limit = screen.bottom() - h + foot_margin
            if new_y >= corner_limit:
                new_y = corner_limit
                self.wall_edge = "bottom"
                self.base_rotation = 0.0
                self.show_message(get_wall_quote("bottom"), duration_ms=3000)
            pos = self._get_edge_pos("left", int(new_y))
            self.move(pos.x(), int(new_y))

    # ==================== 60 FPS 柔顺物理与帧动画更新 ====================
    def _update_animation(self):
        self.anim_tick += 1
        self.particles = [p for p in self.particles if p.update()]
        
        if self.state == self.STATE_FAREWELL:
            t = self.anim_tick * 0.15
            self.wobble_angle = 8.0 * math.sin(t)
            self.scale_y_mod = 1.0 + 0.04 * abs(math.sin(t))
            if self.anim_tick % 8 == 0:
                cx = self.width() // 2 + random.randint(-25, 25)
                cy = self.height() // 2 - 35
                self.particles.append(Particle(cx, cy, "heart"))
            self.update()
            return
            
        if self.is_wall_climbing and not self.is_drag_active:
            self._update_wall_climbing()
            self.update()
            return
            
        # 60 FPS 丝滑重力自由落体与 Q 弹缓动
        if self.is_falling and not self.is_drag_active:
            screen = self._get_screen_geometry()
            target_y = screen.bottom() - self.height() + int(14 * self.scale_factor)
            
            self.velocity_y += self.gravity
            new_y = self.y() + self.velocity_y
            
            if new_y >= target_y:
                new_y = target_y
                if self.velocity_y > 2.5:
                    sound.box.play("boing")
                    self.velocity_y = -self.velocity_y * 0.38
                else:
                    self.velocity_y = 0.0
                    self.is_falling = False
                    self.state = self.STATE_IDLE
                    self.base_rotation = 0.0
                    if not self._on_landed():
                        sound.box.play("ouye")
                        self.show_message(get_drop_quote())
            self.move(self.x(), int(new_y))
            
        if self.state in self.MISCHIEF_STATES:
            self._animate_mischief()
            
        elif self.state == self.STATE_IDLE:
            t = self.anim_tick * 0.03 * self.cpu_wobble_boost
            self.scale_y_mod = 1.0 + 0.025 * math.sin(t)
            self.wobble_angle = 1.5 * math.sin(t * 0.5) * self.cpu_wobble_boost
            self.jump_offset_y = 0.0
            
        elif self.state == self.STATE_FETCH_CHIP:
            if not self.target_chip or self.target_chip.consumed:
                self.state = self.STATE_IDLE
                self.target_chip = None
            else:
                t = self.anim_tick * 0.16
                self.scale_y_mod = 1.0 + 0.06 * abs(math.sin(t))
                self.wobble_angle = 9.0 * math.sin(t) * self.walk_direction
                self.jump_offset_y = -abs(math.sin(t)) * 7.0
                
                chip_center_x = self.target_chip.x() + self.target_chip.width() // 2
                pet_center_x = self.x() + self.width() // 2
                
                dist_x = chip_center_x - pet_center_x
                if dist_x > 0:
                    self.walk_direction = 1
                else:
                    self.walk_direction = -1
                    
                run_spd = self.base_walk_speed * 1.8 * self.speed_factor
                
                if abs(dist_x) <= run_spd + 8:
                    self.target_chip.consume()
                    self.target_chip = None
                    self.feed_chips()
                    self.show_message(get_fetch_eat_quote(), duration_ms=5000)
                else:
                    self.move(int(self.x() + run_spd * self.walk_direction), self.y())

        elif self.state == self.STATE_SPIN:
            self.spin_angle += 11.25
            self.wobble_angle = self.spin_angle
            self.jump_offset_y = -14.0 * abs(math.sin(self.spin_angle * math.pi / 180.0))
            self.scale_y_mod = 1.0 + 0.05 * math.sin(self.spin_angle * math.pi / 90.0)
            
            if self.anim_tick % 4 == 0:
                cx = self.width() // 2 + random.randint(-40, 40)
                cy = self.height() // 2 + random.randint(-30, 30)
                self.particles.append(Particle(cx, cy, "star"))
                
            if not self.is_infinite_spin:
                if self.spin_angle >= 360.0:
                    self.spin_angle = 0.0
                    self.wobble_angle = 0.0
                    self.jump_offset_y = 0.0
                    self.state = self.STATE_HAPPY
            else:
                if self.spin_angle >= 360.0:
                    self.spin_angle = self.spin_angle % 360.0

        elif self.state == self.STATE_JUMP:
            t = self.anim_tick * 0.12
            self.jump_offset_y = -abs(math.sin(t)) * 30.0
            self.scale_y_mod = 1.0 + 0.08 * math.sin(t)
            self.wobble_angle = 4.0 * math.sin(t)
            if self.anim_tick % 8 == 0:
                cx = self.width() // 2 + random.randint(-30, 30)
                cy = self.height() - 40
                self.particles.append(Particle(cx, cy, "star"))

        elif self.state == self.STATE_WALK:
            t = self.anim_tick * 0.09 * self.cpu_wobble_boost
            self.scale_y_mod = 1.0 + 0.04 * abs(math.sin(t))
            self.wobble_angle = 8.0 * math.sin(t) * self.walk_direction * self.cpu_wobble_boost
            self.jump_offset_y = -abs(math.sin(t)) * 5.0
            
            spd = self.base_walk_speed * self.speed_factor * (1.0 if not self.cpu_monitor_enabled else min(1.8, self.cpu_wobble_boost))
            new_x = self.x() + spd * self.walk_direction
            screen = self._get_screen_geometry()
            
            if new_x <= screen.left():
                new_x = screen.left()
                self.walk_direction = 1
            elif new_x + self.width() >= screen.right():
                new_x = screen.right() - self.width()
                self.walk_direction = -1
                
            self.move(int(new_x), self.y())
            self.walk_steps_left -= 1
            if self.walk_steps_left <= 0:
                self.state = self.STATE_IDLE
                
        elif self.state == self.STATE_DRAG:
            t = self.anim_tick * 0.22
            self.wobble_angle = 10.0 * math.sin(t)
            self.scale_y_mod = 1.08 + 0.05 * math.sin(t * 1.5)
            self.jump_offset_y = 0.0
            
            if self.anim_tick % 6 == 0:
                pet_size = int(self.pet_base_size * self.scale_factor)
                pet_bottom = self.height() - int(10 * self.scale_factor)
                center_y = pet_bottom - pet_size / 2
                
                # 根据真实精灵图比例，眼睛位置大概在中心偏上约 10% 处，水平偏离中心约 15% 处
                eye_offset_y = int(pet_size * 0.1)
                eye_offset_x = int(pet_size * 0.15)
                
                cx_l = self.width() // 2 - eye_offset_x
                cx_r = self.width() // 2 + eye_offset_x
                cy = center_y - eye_offset_y
                
                self.particles.append(Particle(cx_l, cy, "tear"))
                self.particles.append(Particle(cx_r, cy, "tear"))
            
        elif self.state == self.STATE_EAT:
            t = self.anim_tick * 0.18
            self.scale_y_mod = 1.0 + 0.06 * abs(math.sin(t))
            self.wobble_angle = 4.0 * math.sin(t)
            self.jump_offset_y = -abs(math.sin(t)) * 6.0
            
            if self.anim_tick % 4 == 0:
                cx = self.width() // 2 + random.randint(-35, 35)
                cy = self.height() // 2 + random.randint(-15, 15)
                self.particles.append(Particle(cx, cy, "crumb"))
            
        elif self.state == self.STATE_HAPPY:
            t = self.anim_tick * 0.11
            self.scale_y_mod = 1.0 + 0.05 * math.sin(t)
            self.wobble_angle = 5.0 * math.sin(t * 0.8)
            self.jump_offset_y = 0.0
            
            if self.anim_tick % 10 == 0:
                cx = self.width() // 2 + random.randint(-30, 30)
                cy = self.height() // 2 - 40
                self.particles.append(Particle(cx, cy, "heart"))
            
        elif self.state == self.STATE_SLEEP:
            t = self.anim_tick * 0.015
            self.scale_y_mod = 1.0 + 0.02 * math.sin(t)
            self.wobble_angle = 0.0
            self.jump_offset_y = 0.0
            
            if self.anim_tick % 750 == 0:
                sound.box.play("snore")
            if self.anim_tick % 36 == 0:
                cx = self.width() // 2 + 25
                cy = self.height() // 2 - 40
                self.particles.append(Particle(cx, cy, "zzz"))
            
        self.update()

    def _update_behavior(self):
        self.idle_time += 1
        
        if self.pomodoro_active:
            self.pomodoro_seconds_left -= 1
            mins = self.pomodoro_seconds_left // 60
            secs = self.pomodoro_seconds_left % 60
            time_str = f"{mins:02d}:{secs:02d}"
            self.pomodoro_action.setText(f"⏹ 停止番茄钟 (剩余 {time_str})")
            if self.pomodoro_seconds_left <= 0:
                self.pomodoro_active = False
                self.is_pomodoro_bubble = False
                self.pomodoro_action.setText("⏰ 开启25分钟专注番茄钟")
                self.spin_cheer()
                self.show_message(POMODORO_WORK_END, duration_ms=8000)
            else:
                # 倒计时直接在天素罗头顶的对话框中常驻展示
                if not self.bubble_visible or getattr(self, 'is_pomodoro_bubble', False):
                    self.bubble_text = f"🍅 专注中 {time_str}"
                    self.bubble_cur_text = self.bubble_text
                    self.bubble_visible = True
                    self.is_pomodoro_bubble = True
                    self.type_timer.stop()
                    self.dismiss_timer.stop()
                    self.update()
                
        if self.water_reminder_enabled and not self.pomodoro_active and self.is_primary:
            self.water_timer_count += 1
            if self.water_timer_count >= 45 * 60:
                self.water_timer_count = 0
                reminder = random.choice([HEALTH_WATER_REMINDER, HEALTH_REST_REMINDER])
                self.show_message(reminder, duration_ms=7000)
                
        if self.is_primary:
            sound.box.muted_for_focus = any(p.pomodoro_active for p in PetManager.pets)
            
        if self.state in [self.STATE_IDLE, self.STATE_WALK] and not self.is_wall_climbing and not self.is_quitting:
            if self.find_and_fetch_nearest_chip():
                return
            if self._mischief_second():
                return
                
            if self.idle_time > 90 and self.state != self.STATE_SLEEP:
                self.state = self.STATE_SLEEP
                self.sleep_action.setText("☀️ 叫醒天素罗")
                self.show_message(get_sleep_quote())
                return
                
            if random.random() < 0.08:
                action_choice = random.choice(["walk", "spin", "jump", "talk", "idle"])
                if action_choice == "walk":
                    self.start_walk()
                elif action_choice == "spin":
                    self.spin_cheer()
                elif action_choice == "jump":
                    self.jump_cheer()
                elif action_choice == "talk":
                    self.show_message(get_idle_quote())

    # ==================== 统一画布高保真绘制 ====================
    def paintEvent(self, event):
        painter = QPainter(self)
        # 彻底清空透明背景图层，杜绝 Windows DWM 混合残留导致的重影与模糊
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        
        w = self.width()
        h = self.height()
        pet_size = int(self.pet_base_size * self.scale_factor)
        
        # 1. 绘制玩偶精灵图
        if self.state == self.STATE_DRAG or self._slipped or self._is_fake_crying():
            pixmap = self.pixmaps.get('crying', self.pixmaps.get('idle'))
        elif self.state == self.STATE_EAT:
            pixmap = self.pixmaps.get('eating', self.pixmaps.get('idle'))
        elif self.state in [self.STATE_HAPPY, self.STATE_SPIN, self.STATE_JUMP, self.STATE_FETCH_CHIP, self.STATE_FAREWELL, *self.MISCHIEF_STATES]:
            pixmap = self.pixmaps.get('happy', self.pixmaps.get('idle'))
        elif self.state == self.STATE_SLEEP:
            pixmap = self.pixmaps.get('sleeping', self.pixmaps.get('idle'))
        else:
            pixmap = self.pixmaps.get('idle')
            
        # 1. 绘制玩偶精灵图 (靠下布局，为顶部气泡留出完美展示空间)
        pet_bottom = h - int(10 * self.scale_factor)
        center_x = w / 2
        center_y = pet_bottom - pet_size / 2 + self.jump_offset_y
        pet_top = center_y - pet_size / 2
        
        if pixmap and not pixmap.isNull():
            painter.save()
            painter.translate(center_x, center_y)
            painter.rotate(self.wobble_angle)
            
            scale_x = 1.0 / math.sqrt(max(0.1, self.scale_y_mod))
            painter.scale(scale_x, self.scale_y_mod)
            
            draw_rect = QRectF(
                -pet_size / 2,
                -pet_size / 2,
                pet_size,
                pet_size
            )
            painter.drawPixmap(draw_rect.toRect(), pixmap)
            painter.restore()
        
        # 2. 绘制对话气泡 (自适应微型卵卵 50% ~ 巨无霸 160% 尺寸，QFontMetrics 精确测量，绝无文本遮挡与截断)
        if self.bubble_visible and self.bubble_cur_text:
            font_size = max(8.5, 9.8 * max(0.85, self.scale_factor))
            font = QFont("Microsoft YaHei", int(font_size), QFont.Weight.Bold)
            fm = QFontMetrics(font)
            
            # 最大文字宽度
            max_text_w = min(w - 20, max(int(110 * self.scale_factor), int(220 * self.scale_factor)))
            text_rect_calc = fm.boundingRect(
                QRect(0, 0, max_text_w, 1000),
                int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap),
                self.bubble_cur_text
            )
            
            pad_x = int(12 * max(0.85, self.scale_factor))
            pad_y = int(8 * max(0.85, self.scale_factor))
            bubble_w = max(int(120 * max(0.85, self.scale_factor)), text_rect_calc.width() + pad_x * 2)
            box_h = max(int(42 * max(0.85, self.scale_factor)), text_rect_calc.height() + pad_y * 2)
            
            bubble_x = (w - bubble_w) // 2
            
            arrow_h = int(7 * self.scale_factor)
            arrow_w = int(12 * self.scale_factor)
            arrow_cx = float(w // 2)
            
            if self.is_wall_climbing and self.wall_edge == "top":
                # 倒挂天花板时气泡在玩偶下方
                arrow_tip_y = center_y + pet_size / 2 - int(4 * self.scale_factor)
                arrow_base_y = arrow_tip_y + arrow_h
                bubble_y = min(h - box_h - 4, arrow_base_y)
                arrow_poly = QPolygonF([
                    QPointF(arrow_cx - arrow_w / 2.0, float(arrow_base_y + 1)),
                    QPointF(arrow_cx + arrow_w / 2.0, float(arrow_base_y + 1)),
                    QPointF(arrow_cx, float(arrow_tip_y))
                ])
            else:
                # 常态气泡在玩偶头顶上方，绝对不遮挡玩偶头顶，文字完全在气泡内
                arrow_tip_y = pet_top + int(4 * self.scale_factor)
                arrow_base_y = arrow_tip_y - arrow_h
                bubble_y = max(4, arrow_base_y - box_h)
                arrow_poly = QPolygonF([
                    QPointF(arrow_cx - arrow_w / 2.0, float(arrow_base_y - 1)),
                    QPointF(arrow_cx + arrow_w / 2.0, float(arrow_base_y - 1)),
                    QPointF(arrow_cx, float(arrow_tip_y))
                ])
            
            path = QPainterPath()
            corner_r = min(12.0, bubble_w / 4.0, box_h / 4.0)
            path.addRoundedRect(float(bubble_x), float(bubble_y), float(bubble_w), float(box_h), corner_r, corner_r)
            path.addPolygon(arrow_poly)
            
            painter.fillPath(path, QBrush(QColor(255, 253, 245, 248)))
            painter.strokePath(path, QPen(QColor(255, 185, 45), 2.0))
            
            painter.setPen(QColor(74, 53, 37))
            painter.setFont(font)
            text_draw_rect = QRectF(bubble_x + pad_x, bubble_y + pad_y, bubble_w - pad_x * 2, box_h - pad_y * 2)
            painter.drawText(text_draw_rect, int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), self.bubble_cur_text)
            
        # 3. 绘制动态粒子特效
        for p in list(self.particles):
            alpha = max(0, min(255, int(p.life * 230)))
            if p.p_type == "heart":
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 90, 130, alpha))
                r = p.size / 2
                h_path = QPainterPath()
                h_path.addEllipse(QPointF(p.x - r/2, p.y - r/2), r/2, r/2)
                h_path.addEllipse(QPointF(p.x + r/2, p.y - r/2), r/2, r/2)
                poly = QPolygonF([
                    QPointF(p.x - r, p.y),
                    QPointF(p.x + r, p.y),
                    QPointF(p.x, p.y + r*1.2)
                ])
                h_path.addPolygon(poly)
                painter.fillPath(h_path, QBrush(QColor(255, 90, 130, alpha)))
                
            elif p.p_type == "crumb":
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(p.rotation)
                cw = p.size * 2.2
                ch = p.size * 1.3
                
                chip_path = QPainterPath()
                chip_path.moveTo(-cw/2, -ch/3)
                chip_path.quadTo(0, -ch*0.9, cw/2, -ch/3)
                chip_path.quadTo(cw*0.4, ch*0.8, -cw/2, ch*0.4)
                chip_path.closeSubpath()
                
                painter.setPen(QPen(QColor(218, 140, 15, alpha), 1.2))
                painter.setBrush(QColor(255, 205, 50, alpha))
                painter.drawPath(chip_path)
                
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 245, 160, int(alpha * 0.75)))
                painter.drawEllipse(QPointF(-cw/4, -ch/4), cw/4, ch/4)
                painter.restore()
                
            elif p.p_type == "star":
                painter.setPen(QColor(255, 200, 50, alpha))
                painter.setBrush(QColor(255, 245, 120, alpha))
                s = p.size
                star_poly = QPolygonF([
                    QPointF(p.x, p.y - s),
                    QPointF(p.x + s*0.6, p.y),
                    QPointF(p.x, p.y + s),
                    QPointF(p.x - s*0.6, p.y)
                ])
                painter.drawPolygon(star_poly)
                
            elif p.p_type == "zzz":
                painter.setPen(QColor(100, 160, 240, alpha))
                painter.setFont(QFont("Microsoft YaHei", max(7, int(p.size * self.scale_factor)), QFont.Weight.Bold))
                painter.drawText(QPointF(p.x, p.y), "z")
                
            elif p.p_type in ["tear", "sweat"]:
                color = QColor(100, 180, 255, alpha) if p.p_type == "tear" else QColor(130, 210, 255, alpha)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawEllipse(QPointF(p.x, p.y), p.size * 0.6, p.size)

    # ==================== 鼠标交互与智能吸附 ====================
    def enterEvent(self, event):
        self._maybe_dodge(QCursor.pos().x())
        super().enterEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_mouse_pressed = True
            self.is_drag_active = False
            self._slipped = False
            self.press_global_pos = event.globalPos()
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.idle_time = 0
            self.velocity_y = 0
            self.is_falling = False
            self.target_chip = None
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_mouse_pressed and (event.buttons() & Qt.MouseButton.LeftButton):
            dist = (event.globalPos() - self.press_global_pos).manhattanLength()
            if dist > 6:
                if not self.is_drag_active:
                    self.is_drag_active = True
                    self.state = self.STATE_DRAG
                    self.spin_angle = 0.0
                    self.base_rotation = 0.0
                    self.jump_offset_y = 0.0
                    sound.box.stop_all()  # 被抓着时只叫这一种，松手才停
                    sound.box.play("drag", loop=True)
                    self.show_message(get_drag_quote())
                
                new_pos = event.globalPos() - self.drag_offset
                screen = self._get_screen_geometry()
                clamped_x = max(screen.left() - 60, min(screen.right() - 60, new_pos.x()))
                clamped_y = max(screen.top() - 30, min(screen.bottom() - 60, new_pos.y()))
                self.move(clamped_x, clamped_y)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_drag_active:
                self.is_drag_active = False
                sound.box.stop("drag")
                
                if self.is_wall_climbing:
                    self.snap_to_closest_edge(self.x(), self.y())
                else:
                    self.is_falling = True
                    self.velocity_y = 0.0
                    self.base_rotation = 0.0
                    self.state = self.STATE_IDLE
                    
                if self.is_primary:
                    self._save_config()
            elif self.is_mouse_pressed:
                if self._on_poke():
                    pass
                elif random.random() < 0.3:
                    self.spin_cheer()
                else:
                    self.pet_head()
                
            self.is_mouse_pressed = False
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.ai_config.get("enabled"):
                self.open_chat_input()
            else:
                self.feed_chips()
            event.accept()

    def contextMenuEvent(self, event):
        self.menu.exec_(QCursor.pos())

    # ==================== 核心功能交互 ====================
    def spin_cheer(self):
        if self.is_quitting:
            return
        self.idle_time = 0
        self.state = self.STATE_SPIN
        self.spin_angle = 0.0
        sound.box.play("ouye_spin")
        self.show_message(get_spin_quote(), duration_ms=5000)
        if not self.is_infinite_spin:
            QTimer.singleShot(2500, self._restore_idle)

    def toggle_infinite_spin(self, enable: bool):
        self.is_infinite_spin = enable
        if hasattr(self, 'infinite_spin_action'):
            self.infinite_spin_action.setChecked(enable)
        if enable:
            self.idle_time = 0
            self.state = self.STATE_SPIN
            self.spin_angle = 0.0
            self.show_message("🌪️ 持续旋转风火轮模式开启！天素罗神速转圈圈停不下来啦！哦耶！", duration_ms=5000)
        else:
            self.spin_angle = 0.0
            self.wobble_angle = 0.0
            self.jump_offset_y = 0.0
            self._restore_idle()
            self.show_message("呼~ 转得头晕晕，风火轮稳稳停下来啦！", duration_ms=3000)

    def find_and_fetch_nearest_chip(self) -> bool:
        """寻找桌面上最近且未被当前宠物吃掉的薯片，实现多薯片连续追踪吞食"""
        if self.is_drag_active or self.is_quitting:
            return False
        active = [c for c in DroppedChipWidget.active_chips if not c.consumed and not getattr(c, 'targeted_by_pet', False)]
        if not active:
            active = [c for c in DroppedChipWidget.active_chips if not c.consumed]
        if not active:
            return False
        pet_cx = self.x() + self.width() // 2
        nearest = min(active, key=lambda c: abs((c.x() + c.width() // 2) - pet_cx))
        nearest.targeted_by_pet = True
        self.fetch_chip(nearest)
        return True

    def jump_cheer(self):
        if self.is_quitting:
            return
        self.idle_time = 0
        self.state = self.STATE_JUMP
        sound.box.play("ouye")
        self.show_message(get_jump_quote(), duration_ms=4500)
        QTimer.singleShot(2500, self._restore_idle)

    def start_walk(self):
        if self.is_quitting:
            return
        self.idle_time = 0
        self.state = self.STATE_WALK
        self.walk_direction = random.choice([1, -1])
        self.walk_steps_left = random.randint(70, 160)
        self.show_message(get_walk_quote(), duration_ms=4000)

    def feed_chips(self):
        if self.is_quitting:
            return
        self.idle_time = 0
        self.state = self.STATE_EAT
        sound.box.play("crunch")
        QTimer.singleShot(1500, lambda: self.state == self.STATE_EAT and sound.box.play("crunch"))
        self.show_message(get_eat_quote(), duration_ms=6000)
        QTimer.singleShot(4500, self._restore_idle)

    def pet_head(self):
        if self.is_quitting:
            return
        self.idle_time = 0
        self.state = self.STATE_HAPPY
        sound.box.play("ouye")
        self.show_message(get_click_quote())
        QTimer.singleShot(3500, self._restore_idle)

    def say_random_quote(self):
        self.idle_time = 0
        self.show_message(get_click_quote())

    def reset_position(self):
        screen = self._get_screen_geometry()
        w = self.width()
        h = self.height()
        target_x = screen.right() - w - 20
        target_y = screen.bottom() - h + int(14 * self.scale_factor)
        self.is_wall_climbing = False
        self.wall_action.setChecked(False)
        self.base_rotation = 0.0
        self.spin_angle = 0.0
        self.is_falling = False
        self.velocity_y = 0
        self.move(target_x, target_y)
        self.state = self.STATE_IDLE
        self.show_message("哦耶！天素罗回到好人类身边啦！")
        if self.is_primary:
            self._save_config()

    def toggle_sleep(self):
        self.idle_time = 0
        if self.state == self.STATE_SLEEP:
            self.state = self.STATE_IDLE
            self.sleep_action.setText("💤 让天素罗去睡大觉")
            self.show_message("哦耶！天素罗醒来啦！今天又是充满乐事薯片香气的一天！")
        else:
            self.state = self.STATE_SLEEP
            self.sleep_action.setText("☀️ 叫醒天素罗")
            self.show_message(get_sleep_quote())

    def toggle_pomodoro(self):
        self.idle_time = 0
        if not self.pomodoro_active:
            self.pomodoro_active = True
            self.pomodoro_seconds_left = 25 * 60
            self.pomodoro_action.setText("⏹ 停止番茄钟 (剩余 25:00)")
            # 开启后立即在天素罗头顶气泡中常驻展示倒计时！
            self.bubble_text = "🍅 专注中 25:00"
            self.bubble_cur_text = self.bubble_text
            self.bubble_visible = True
            self.is_pomodoro_bubble = True
            self.type_timer.stop()
            self.dismiss_timer.stop()
            self.update()
        else:
            self.pomodoro_active = False
            self.is_pomodoro_bubble = False
            self.pomodoro_action.setText("⏰ 开启25分钟专注番茄钟")
            self.show_message("好人类提前结束专注啦，天素罗给你揉揉肩肩！", duration_ms=3500)

    def set_scale(self, factor: float):
        self.scale_factor = factor
        cur_center = self.geometry().center()
        self._update_window_size()
        self.move(cur_center.x() - self.width() // 2, cur_center.y() - self.height() // 2)
        if self.is_primary:
            self._save_config()

    def set_speed(self, factor: float):
        self.speed_factor = factor
        if factor >= 2.0:
            self.show_message("⚡ 神速的脚脚启动！看天素罗嗖嗖嗖飞快跑！哦耶！", duration_ms=5000)
        elif factor >= 1.4:
            self.show_message("🏃 飞快的跑跑！天素罗小脚脚哒哒哒！", duration_ms=4500)
        elif factor < 0.8:
            self.show_message("🐢 慢吞吞散步模式~ 像一只悠闲的小炸虾~", duration_ms=4000)
        else:
            self.show_message("🚶 悠闲散步步，小脚脚摇摇晃晃~", duration_ms=4000)
        if self.is_primary:
            self._save_config()

    def toggle_always_on_top(self, checked: bool):
        self.always_on_top = checked
        if checked:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        self.show()
        if self.is_primary:
            self._save_config()

    def toggle_auto_start(self, checked: bool):
        success = startup.set_auto_start(checked)
        if success:
            state_str = "开启" if checked else "关闭"
            self.show_message(f"哦耶！开机自启动已经{state_str}啦！")
        else:
            self.show_message("哦漏！设置开机自启失败了，好人类可以手动试试哦！")
        if self.is_primary:
            self._save_config()

    def toggle_water_reminder(self, checked: bool):
        self.water_reminder_enabled = checked
        msg = "哦耶！健康喝水提醒已经开启啦！" if checked else "好人类关闭了健康提醒，要记得自己喝水水哦！"
        self.show_message(msg)
        if self.is_primary:
            self._save_config()

    def _restore_idle(self):
        if self.is_infinite_spin:
            return
        if self.state in [self.STATE_EAT, self.STATE_HAPPY, self.STATE_SPIN, self.STATE_JUMP, self.STATE_FETCH_CHIP]:
            if self.is_wall_climbing:
                self.state = self.STATE_WALL_CLIMB
            else:
                # 吃完后如果场上还有剩余薯片，神速跑去吃下一片！
                if not self.find_and_fetch_nearest_chip():
                    self.state = self.STATE_IDLE

    def despawn(self):
        PetManager.unregister(self)
        self.close()

    # ==================== 配置持久化 ====================
    def _save_config(self):
        if not self.is_primary:
            return
        config_data = {
            "x": self.x(),
            "y": self.y(),
            "scale": self.scale_factor,
            "speed": self.speed_factor,
            "skin_theme": self.skin_theme,
            "always_on_top": self.always_on_top,
            "water_reminder": self.water_reminder_enabled,
            "cpu_monitor_enabled": self.cpu_monitor_enabled,
            "sound_enabled": sound.box.enabled,
            "sound_volume": sound.box.volume,
            "mischief_enabled": MischiefMixin.mischief_enabled,
            "ai_config": self.ai_config
        }
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[天素罗] 保存配置失败: {e}")

    def _load_config(self):
        screen = self._get_screen_geometry()
        
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    self.scale_factor = cfg.get("scale", 1.0)
                    self.speed_factor = cfg.get("speed", 1.0)
                    self.skin_theme = cfg.get("skin_theme", "classic")
                    self.always_on_top = cfg.get("always_on_top", True)
                    self.water_reminder_enabled = cfg.get("water_reminder", True)
                    self.cpu_monitor_enabled = cfg.get("cpu_monitor_enabled", False)
                    
                    sound.box.enabled = bool(cfg.get("sound_enabled", True))
                    sound.box.volume = max(0.0, min(1.0, float(cfg.get("sound_volume", 0.6))))
                    MischiefMixin.mischief_enabled = bool(cfg.get("mischief_enabled", True))
                    
                    loaded_ai = cfg.get("ai_config", {})
                    if loaded_ai:
                        self.ai_config.update(loaded_ai)
                    
                    self._update_window_size()
                    cw = self.width()
                    ch = self.height()
                    default_x = screen.right() - cw - 30
                    default_y = screen.bottom() - ch + int(14 * self.scale_factor)
                    
                    saved_x = cfg.get("x", default_x)
                    saved_y = cfg.get("y", default_y)
                    saved_x = max(screen.left() - 50, min(screen.right() - cw + 50, saved_x))
                    saved_y = max(screen.top() - 50, min(screen.bottom() - ch + 50, saved_y))
                    self.move(saved_x, saved_y)
                    return
            except Exception as e:
                print(f"[天素罗] 读取配置失败: {e}")
                
        self._update_window_size()
        cw = self.width()
        ch = self.height()
        default_x = screen.right() - cw - 30
        default_y = screen.bottom() - ch + int(14 * self.scale_factor)
        self.move(default_x, default_y)

    # ==================== 温情退出仪式感 ====================
    def quit_app(self):
        if self.is_quitting:
            return
        self.is_quitting = True
        
        if self.is_primary:
            self._save_config()
            
        farewell_msg = get_farewell_quote()
        for p in PetManager.pets:
            p.state = p.STATE_FAREWELL
            p.show_message(farewell_msg, duration_ms=3000)
            
        def _final_exit():
            for p in list(PetManager.pets):
                try:
                    p.tray_icon.hide()
                    p.close()
                except:
                    pass
            for c in list(DroppedChipWidget.active_chips):
                try:
                    c.close()
                except:
                    pass
            if self.chat_input_widget:
                try:
                    self.chat_input_widget.close()
                except:
                    pass
            if ChipDropOverlay.current_instance is not None:
                try:
                    ChipDropOverlay.current_instance.close()
                except:
                    pass
            QApplication.quit()
            
        QTimer.singleShot(2300, _final_exit)
