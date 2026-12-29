# -*- coding: utf-8 -*-
"""
天素罗音效播放

内置音效在 assets/sounds/<事件>_<序号>.wav，同一事件随机挑一个。
想换成自己的声音：在程序旁边建 custom_sounds/，放同名 wav（如 ouye_1.wav），会优先使用。
custom_sounds/ 不进 Git，里面的素材只留在自己电脑上。
"""
import glob
import os
import random
import sys
import time

from PyQt5.QtCore import QUrl

try:
    from PyQt5.QtMultimedia import QSoundEffect
except ImportError:  # 缺少多媒体组件时静音运行，不影响桌宠
    QSoundEffect = None

BASE_DIR = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
BUILTIN_DIR = os.path.join(getattr(sys, '_MEIPASS', BASE_DIR), 'assets', 'sounds')
CUSTOM_DIR = os.path.join(BASE_DIR, 'custom_sounds')

# 同一事件两次播放的最短间隔（秒），防止刷屏式吵闹
MIN_GAP = {"snore": 6.0, "crunch": 0.8}
DEFAULT_GAP = 0.25

# 没有对应音效时用哪个顶替
FALLBACK = {"huai": "lue", "sob": "cry", "talk": "ouye", "drag": "oulou"}


def find_files(event: str) -> list:
    """自定义音效优先，没有才用内置"""
    for folder in (CUSTOM_DIR, BUILTIN_DIR):
        files = sorted(glob.glob(os.path.join(glob.escape(folder), f"{event}_[0-9]*.wav")))
        if files:
            return files
    return []


class SoundBox:
    """所有天素罗共用一个音箱"""

    def __init__(self):
        self.enabled = True
        self.volume = 0.6
        self.muted_for_focus = False  # 番茄钟专注期间闭嘴
        self._effects = {}
        self._last = {}

    def play(self, event: str, loop: bool = False) -> bool:
        if not self.enabled or self.muted_for_focus or QSoundEffect is None:
            return False
        now = time.monotonic()
        if now - self._last.get(event, -999.0) < MIN_GAP.get(event, DEFAULT_GAP):
            return False
        if event not in self._effects:
            files = find_files(event) or find_files(FALLBACK.get(event, event))
            self._effects[event] = [self._load(path) for path in files]
        if not self._effects[event]:
            return False
        self._last[event] = now
        effect = random.choice(self._effects[event])
        effect.setVolume(self.volume)
        effect.setLoopCount(QSoundEffect.Infinite if loop else 1)
        effect.play()
        return True

    def stop(self, *events):
        for event in events:
            for effect in self._effects.get(event, []):
                effect.stop()

    def stop_all(self):
        for effects in self._effects.values():
            for effect in effects:
                effect.stop()

    @staticmethod
    def _load(path: str):
        effect = QSoundEffect()
        effect.setSource(QUrl.fromLocalFile(path))
        return effect


box = SoundBox()
