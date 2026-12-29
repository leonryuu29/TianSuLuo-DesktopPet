# -*- coding: utf-8 -*-
"""
天素罗欠打模式：碰瓷、躲鼠标、扭屁屁嘲讽、乱爬墙然后摔下来

只移动天素罗自己，不动用户的鼠标、窗口和文件。番茄钟专注期间不捣乱。
"""
import math
import random
import time

from PyQt5.QtCore import QTimer

import sound

FLOP_QUOTES = [
    "哦漏！坏人类撞到天素罗了！要赔一百片薯片片！",
    "哎哟哟！天素罗的脚脚断掉了！没有薯片片起不来！",
    "天素罗倒了。天素罗不起来。天素罗就躺这里。",
    "呜哇哇！坏人类欺负饱饱！大家快来看呀！",
]
FLOP_END_QUOTES = ["骗你的，欧耶。", "欧耶！坏人类上当啦！", "起来了，没人理天素罗，没意思。"]
SULK_QUOTES = [
    "嗯哼……嗯哼……嗯哼……嗯哼……",
    "嗯哼嗯哼……没人给天素罗薯片片……",
    "嗯哼……天素罗没哭……嗯哼……是眼睛出汗汗……",
]
SULK_END_QUOTES = ["……哭累了。有薯片片吗？", "欧耶。（擤鼻涕）", "哭完了。坏人类都不来哄，记小本本上了。"]
TALK_QUOTE = "天素罗饱饱只有家家，所以天素罗饱饱跟你一家！"
TAUNT_QUOTES = [
    "略略略略略！打不到打不到！",
    "嘿嘿嘿，坏人类又在摸鱼鱼！",
    "天素罗扭扭屁屁，坏人类气不气？",
    "欧耶。就要在这里挡住你的字字。",
]
DODGE_QUOTES = ["略略略，摸不到！", "想摸天素罗？先交薯片片！", "坏人类手手慢吞吞！"]
SHOUT_QUOTES = ["欧——耶——", "欧耶。", "欧耶欧耶欧耶欧耶！", "欧耶……（毫无感情）"]
SLIP_QUOTES = ["哦漏哦漏哦漏——！", "脚脚打滑了！哦漏——！", "哦漏！墙墙不要天素罗了！"]
POKE_WARN_QUOTES = ["再戳一下试试？", "坏人类再戳，天素罗要闹了！"]
POKE_RAGE_QUOTES = ["哦漏！戳坏了戳坏了！天素罗现在就躺下！", "坏人类！天素罗要去告诉 anon 酱！呜哇哇！"]

POKE_WINDOW = 4.0  # 秒内连续戳算一轮
POKE_WARN_AT = 3
POKE_RAGE_AT = 5
DODGE_CHANCE = 0.35
DODGE_COOLDOWN = 20.0
CRY_TICKS = 320  # 哭约 5 秒，然后突然收住
SOB_BEAT = 18  # 一声“嗯哼”约 18 帧，抽抽的动作跟着它
SLIP_CHANCE = 0.004  # 爬墙时每帧脚滑概率，平均约 4 秒


class MischiefMixin:
    """混入 TianSuLuoPet 使用，依赖它的状态机、气泡和坐标"""
    STATE_FLOP = "flop"
    STATE_TAUNT = "taunt"
    STATE_DODGE = "dodge"
    STATE_SULK = "sulk"
    MISCHIEF_STATES = (STATE_FLOP, STATE_TAUNT, STATE_DODGE, STATE_SULK)

    mischief_enabled = True  # 类属性：所有天素罗共用一个开关

    def _init_mischief(self):
        self._mischief_countdown = random.randint(25, 50)
        self._mischief_tick = 0
        self._poke_times = []
        self._last_dodge = 0.0
        self._climb_boost = 1.0
        self._climb_pause = 0
        self._auto_climb = False
        self._slipped = False

    def _mischief_ready(self) -> bool:
        return (MischiefMixin.mischief_enabled and not self.is_quitting and not self.pomodoro_active
                and not self.is_infinite_spin and not self.is_mouse_pressed and not self.is_falling
                and not self.is_wall_climbing and self.state in (self.STATE_IDLE, self.STATE_WALK))

    def _begin(self, state: str):
        self.state = state
        self._mischief_tick = 0
        self.idle_time = 0

    # ---------- 每秒一次：自己找事 ----------
    def _mischief_second(self) -> bool:
        if not self._mischief_ready():
            return False
        self._mischief_countdown -= 1
        if self._mischief_countdown > 0:
            return False
        self._mischief_countdown = random.randint(35, 80)
        random.choice([self.flop, self.sulk, self.sulk, self.taunt, self.shout, self.talk, self.clumsy_climb])()
        return True

    # ---------- 动作 ----------
    def flop(self, quote: str = None):
        """碰瓷：往地上一躺就开始哭"""
        self._begin(self.STATE_FLOP)
        sound.box.play("splat")
        QTimer.singleShot(250, lambda: self.state == self.STATE_FLOP and sound.box.play(random.choice(["sob", "sob", "cry"])))
        self.show_message(quote or random.choice(FLOP_QUOTES), duration_ms=3500)

    def sulk(self):
        """蹲着一抽一抽地哭：嗯哼嗯哼嗯哼"""
        self._begin(self.STATE_SULK)
        sound.box.play("sob")
        self.show_message(random.choice(SULK_QUOTES), duration_ms=4500)

    def cry_on_demand(self):
        """右键点播；正忙着爬墙之类的时候只出声"""
        if self.state in (self.STATE_IDLE, self.STATE_WALK) and not (self.is_wall_climbing or self.is_falling):
            self.sulk()
        else:
            sound.box.play("sob")

    def talk(self):
        self.idle_time = 0
        sound.box.play("talk")
        self.show_message(TALK_QUOTE, duration_ms=7000)

    def taunt(self):
        self._begin(self.STATE_TAUNT)
        sound.box.play(random.choice(["lue", "hehe"]))
        self.show_message(random.choice(TAUNT_QUOTES), duration_ms=3500)

    def shout(self):
        """没来由地喊一声欧耶"""
        self.idle_time = 0
        sound.box.play(random.choice(["ouye", "ouye", "ouye_sad"]))
        self.show_message(random.choice(SHOUT_QUOTES), duration_ms=2500)

    def dodge(self, away: int):
        self._begin(self.STATE_DODGE)
        self._last_dodge = time.monotonic()
        screen = self._get_screen_geometry()
        # 背后是墙就从另一边溜走
        if away < 0 and self.x() - screen.left() < self.width():
            away = 1
        elif away > 0 and screen.right() - self.x() < self.width() * 2:
            away = -1
        self.walk_direction = away
        sound.box.play(random.choice(["huai", "lue"]))
        self.show_message(random.choice(DODGE_QUOTES), duration_ms=3000)

    def clumsy_climb(self):
        """自己跑去爬墙，早晚会摔"""
        self.toggle_wall_climb(True)
        self._auto_climb = True

    # ---------- 鼠标 ----------
    def _maybe_dodge(self, cursor_x: int):
        if not self._mischief_ready() or time.monotonic() - self._last_dodge < DODGE_COOLDOWN:
            return
        if random.random() < DODGE_CHANCE:
            self.dodge(-1 if cursor_x > self.x() + self.width() // 2 else 1)

    def _on_poke(self) -> bool:
        """返回 True 表示这一下已经处理，不再走摸头"""
        sound.box.stop("sob", "cry", "talk")
        now = time.monotonic()
        self._poke_times = [t for t in self._poke_times if now - t < POKE_WINDOW] + [now]
        if not MischiefMixin.mischief_enabled or self.pomodoro_active or self.is_wall_climbing or self.is_falling:
            return False
        count = len(self._poke_times)
        if count >= POKE_RAGE_AT:
            self._poke_times = []
            self.flop(random.choice(POKE_RAGE_QUOTES))
            return True
        if count == POKE_WARN_AT:
            self.show_message(random.choice(POKE_WARN_QUOTES), duration_ms=2500)
            sound.box.play("huai")
            return True
        return False

    # ---------- 爬墙：忽快忽慢，还会脚滑 ----------
    def _clumsy_step(self) -> bool:
        """返回 True 表示这一帧停在原地或已经掉下去"""
        if not MischiefMixin.mischief_enabled or self.pomodoro_active:
            self._climb_boost = 1.0
            return False
        if self._climb_pause > 0:
            self._climb_pause -= 1
            self.wobble_angle = self.base_rotation + 7.0 * math.sin(self.anim_tick * 0.5)
            return True
        roll = random.random()
        if self.wall_edge != "bottom" and roll < SLIP_CHANCE:
            self._slip()
            return True
        if roll > 0.99:
            self._climb_pause = random.randint(20, 50)
        elif roll > 0.975:
            self._climb_boost = random.choice([0.5, 1.0, 2.0, 3.5])
        return False

    def _slip(self):
        self._slipped = True
        self._climb_boost = 1.0
        self.is_wall_climbing = False
        self.wall_action.setChecked(False)
        self.base_rotation = 0.0
        self.velocity_y = 0.0
        self.is_falling = True
        self.state = self.STATE_IDLE
        sound.box.play("oulou")
        self.show_message(random.choice(SLIP_QUOTES), duration_ms=2500)

    def _on_landed(self) -> bool:
        """落地后调用；返回 True 表示已经接管（摔了就躺下哭）"""
        if not self._slipped:
            return False
        self._slipped = False
        resume = not self._auto_climb  # 用户手动开的爬墙，哭完接着爬
        self._auto_climb = False
        self.flop()
        if resume:
            QTimer.singleShot(7500, self._resume_climb)
        return True

    def _resume_climb(self):
        if self._mischief_ready():
            self.toggle_wall_climb(True)

    # ---------- 每帧动画 ----------
    def _animate_mischief(self):
        self._mischief_tick += 1
        t = self._mischief_tick
        k = self.scale_factor
        if self.state == self.STATE_FLOP:
            lie = min(1.0, t / 12) if t < CRY_TICKS else max(0.0, 1 - (t - CRY_TICKS) / 12)
            kick = 6.0 * math.sin(t * 0.6) if 40 < t < CRY_TICKS - 10 else 0.0  # 躺着蹬腿
            self.wobble_angle = 90.0 * lie + kick
            self.jump_offset_y = 22.0 * k * lie
            self.scale_y_mod = 1.0
            if t < CRY_TICKS - 10 and t % 7 == 0:
                self._spawn_particle("tear")
            if t == CRY_TICKS:
                sound.box.stop("sob", "cry")
                sound.box.play("ouye")
                self.show_message(random.choice(FLOP_END_QUOTES), duration_ms=2500)
            if t >= CRY_TICKS + 15:
                self._end_mischief()
        elif self.state == self.STATE_SULK:
            sob = abs(math.sin(math.pi * t / SOB_BEAT))
            self.wobble_angle = 5.0 * math.sin(math.pi * t / SOB_BEAT)
            self.scale_y_mod = 0.88 + 0.12 * sob
            self.jump_offset_y = 6.0 * k * (1 - sob)
            if t % 9 == 0:
                self._spawn_particle("tear")
            if t >= CRY_TICKS:
                sound.box.stop("sob")
                sound.box.play("ouye_sad")
                self.show_message(random.choice(SULK_END_QUOTES), duration_ms=3000)
                self._end_mischief()
        elif self.state == self.STATE_TAUNT:
            self.wobble_angle = 16.0 * math.sin(t * 0.45)
            self.scale_y_mod = 0.92 + 0.08 * math.sin(t * 0.9)
            self.jump_offset_y = -6.0 * abs(math.sin(t * 0.45))
            if t >= 130:
                self._end_mischief()
        elif self.state == self.STATE_DODGE:
            screen = self._get_screen_geometry()
            step = int(13 * k * max(1.0, self.speed_factor))
            x = self.x() + step * self.walk_direction
            self.move(max(screen.left(), min(screen.right() - self.width(), x)), self.y())
            self.wobble_angle = 18.0 * self.walk_direction + 6.0 * math.sin(t)
            self.jump_offset_y = -8.0 * abs(math.sin(t * 0.5))
            self.scale_y_mod = 1.0
            if t >= 28:
                self._begin(self.STATE_TAUNT)

    def _is_fake_crying(self) -> bool:
        """躺着时是哭脸，说出“骗你的”那一刻立刻变笑脸"""
        return (self.state == self.STATE_SULK
                or self.state == self.STATE_FLOP and self._mischief_tick < CRY_TICKS)

    def _end_mischief(self):
        self.wobble_angle = 0.0
        self.jump_offset_y = 0.0
        self.scale_y_mod = 1.0
        self.state = self.STATE_IDLE
