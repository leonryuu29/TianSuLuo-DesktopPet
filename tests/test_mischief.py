# -*- coding: utf-8 -*-
"""运行: python -m unittest discover -s tests（无界面、不出声、不写配置）"""
import os
import sys
import tempfile
import unittest
import wave
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtCore import QEvent, QPointF, Qt
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])

import mischief
import pet as pet_module
import sound

EVENTS = ["ouye", "ouye_sad", "ouye_spin", "oulou", "cry", "lue", "hehe",
          "crunch", "boing", "splat", "snore"]


class SoundTest(unittest.TestCase):
    def test_every_event_has_a_readable_wav(self):
        with mock.patch.object(sound, "CUSTOM_DIR", os.path.join(tempfile.gettempdir(), "no-such-dir")):
            for event in EVENTS:
                files = sound.find_files(event)
                self.assertTrue(files, event)
                for path in files:
                    with wave.open(path) as w:
                        self.assertGreater(w.getnframes(), 1000, path)

    def test_event_does_not_pick_up_longer_names(self):
        self.assertFalse([f for f in sound.find_files("ouye") if "sad" in f or "spin" in f])

    def test_custom_sound_wins(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "ouye_1.wav"), "wb").close()
            with mock.patch.object(sound, "CUSTOM_DIR", d):
                self.assertEqual(sound.find_files("ouye"), [os.path.join(d, "ouye_1.wav")])
                self.assertIn("assets", sound.find_files("cry")[0])

    def test_disabled_or_focus_is_silent(self):
        box = sound.SoundBox()
        box.enabled = False
        self.assertFalse(box.play("ouye"))
        box.enabled, box.muted_for_focus = True, True
        self.assertFalse(box.play("ouye"))


class MischiefTest(unittest.TestCase):
    def setUp(self):
        self.played = []
        for target, attr, new in [
            (pet_module.TianSuLuoPet, "_load_config", lambda s: None),
            (pet_module.TianSuLuoPet, "_save_config", lambda s: None),
            (sound.box, "play", lambda e, loop=False: self.played.append(e) or True),
        ]:
            p = mock.patch.object(target, attr, new)
            p.start()
            self.addCleanup(p.stop)
        mischief.MischiefMixin.mischief_enabled = True
        self.pet = pet_module.TianSuLuoPet()
        for t in (self.pet.anim_timer, self.pet.behavior_timer):
            t.stop()
        self.pet.reset_position()
        self.addCleanup(self.pet.despawn)

    def frames(self, n):
        for _ in range(n):
            self.pet._update_animation()

    def test_flop_cries_then_admits_it(self):
        self.pet.flop()
        self.frames(100)
        self.assertEqual(self.pet.state, "flop")
        self.assertGreater(self.pet.wobble_angle, 75)
        self.frames(240)
        self.assertEqual(self.pet.state, "idle")
        self.assertLess(abs(self.pet.wobble_angle), 5)  # 站直了，只剩待机轻晃
        self.assertIn("ouye", self.played)

    def test_sulk_sobs_with_crying_face_then_recovers(self):
        self.pet.cry_on_demand()
        self.assertEqual(self.played, ["sob"])
        self.frames(100)
        self.assertEqual(self.pet.state, "sulk")
        self.assertTrue(self.pet._is_fake_crying())
        self.frames(240)
        self.assertEqual(self.pet.state, "idle")
        self.assertIn("ouye_sad", self.played)

    def test_drag_only_makes_drag_sound_and_stops_on_release(self):
        def event(kind, buttons, x):
            return QMouseEvent(kind, QPointF(x, 50), QPointF(500 + x, 550), Qt.LeftButton, buttons, Qt.NoModifier)
        with mock.patch.object(sound.box, "stop") as stop:
            self.pet.mousePressEvent(event(QEvent.MouseButtonPress, Qt.LeftButton, 50))
            for x in (80, 110, 140):
                self.pet.mouseMoveEvent(event(QEvent.MouseMove, Qt.LeftButton, x))
            self.frames(60)
            self.assertEqual(self.played, ["drag"])
            stop.assert_not_called()
            self.pet.mouseReleaseEvent(event(QEvent.MouseButtonRelease, Qt.NoButton, 140))
            stop.assert_called_with("drag")

    def test_cry_on_demand_does_not_interrupt_climbing(self):
        self.pet.clumsy_climb()
        self.pet.cry_on_demand()
        self.assertTrue(self.pet.is_wall_climbing)
        self.assertIn("sob", self.played)

    def test_dodge_stays_on_screen_from_both_edges(self):
        screen = self.pet._get_screen_geometry()
        for x, away in ((screen.left(), -1), (screen.right() - self.pet.width(), 1)):
            self.pet.move(x, self.pet.y())
            self.pet.dodge(away)
            self.frames(28)
            self.assertEqual(self.pet.state, "taunt")
            self.assertNotEqual(self.pet.x(), x)
            self.assertGreaterEqual(self.pet.x(), screen.left())
            self.assertLessEqual(self.pet.x() + self.pet.width(), screen.right() + 1)
            self.frames(131)
            self.assertEqual(self.pet.state, "idle")

    def test_five_pokes_trigger_tantrum(self):
        self.assertEqual([self.pet._on_poke() for _ in range(5)], [False, False, True, False, True])
        self.assertEqual(self.pet.state, "flop")

    def test_slip_falls_and_flops_then_recovers(self):
        self.pet.clumsy_climb()
        self.pet.wall_edge = "right"
        self.pet.move(self.pet.x(), 0)
        self.pet._slip()
        self.assertFalse(self.pet.is_wall_climbing)
        self.frames(600)
        self.assertIn("oulou", self.played)
        self.assertIn("splat", self.played)
        self.frames(300)
        self.assertEqual(self.pet.state, "idle")
        self.assertFalse(self.pet.is_falling)

    def test_no_mischief_when_off_or_focusing(self):
        for off in ("mode", "pomodoro"):
            mischief.MischiefMixin.mischief_enabled = off != "mode"
            self.pet.pomodoro_active = off == "pomodoro"
            self.pet._mischief_countdown = 0
            self.assertFalse(self.pet._mischief_second())
            self.assertFalse(any(self.pet._on_poke() for _ in range(6)))
            self.assertFalse(self.pet._mischief_ready())

    def test_long_random_run_never_gets_stuck(self):
        self.pet._mischief_countdown = 1
        seen = set()
        for i in range(40000):  # 约 11 分钟
            self.pet._update_animation()
            if i % 62 == 0:
                self.pet._update_behavior()
                self.pet.idle_time = min(self.pet.idle_time, 60)
                self.pet._mischief_countdown = min(self.pet._mischief_countdown, 3)  # 多抽几次，每种都轮到
            if i % 160 == 0:
                self.pet._restore_idle()  # 快进时真实时钟的 singleShot 来不及触发
            seen.add(self.pet.state)
        self.assertTrue({"flop", "sulk", "taunt", "wall_climb"} <= seen, seen)
        self.assertTrue(self.pet._get_screen_geometry().adjusted(-200, -200, 200, 200).contains(self.pet.pos()))


if __name__ == "__main__":
    unittest.main()
