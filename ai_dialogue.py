# -*- coding: utf-8 -*-
"""
天素罗 (Tempura Soyo) 大模型 AI 智能对话模块
包含：
1. DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT: 纯正天素罗角色人设 Prompt
2. AIWorkerThread: 异步流式 SSE 请求子线程（支持自定义网络代理与 60 FPS 满帧流式通信）
3. ModelFetchThread: 异步一键获取服务端支持的可用模型列表 (GET /v1/models)
4. AISettingsDialog: 现代化可视化配置面板（支持一键获取模型列表、代理端口设置、自定义人设、连接测试）
5. ChatInputWidget: 多行自然换行半透明悬浮输入框，支持【🍟 发送】按钮与 Ctrl+Enter
"""

import os
import sys
import json
import time
import requests
from typing import List, Dict, Tuple

from PyQt5.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QTextEdit, QTextBrowser, QPlainTextEdit, QPushButton,
    QCheckBox, QComboBox, QMessageBox, QFrame, QGraphicsDropShadowEffect,
    QSizeGrip
)
from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, QPoint, QPointF, QSize, QRect, QTimer
)
from PyQt5.QtGui import (
    QFont, QColor, QIcon, QPainter, QBrush, QPen, QPainterPath
)

DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT = """你是一只生活在好人类电脑桌面上的桌面宠物——“天素罗”（长崎素世炸虾玩偶 / Tempura Soyo）。
请严格遵循以下角色设定与口癖风格进行对话：
1. 【外观与身份】：你拥有圆滚滚的金黄天妇罗炸虾身体，长着可爱的素世脸庞，身下有两只软乎乎的橙色小脚脚，但【绝对没有手】。你是一只软萌治愈的小炸虾玩偶。
2. 【称呼习惯】：你称呼用户为“好人类”（如果用户欺负你或开玩笑，你可以娇嗔地叫他“坏人类！”）。
3. 【极度喜好】：你最最喜欢吃乐事、品客等金黄酥脆的马鞍弧形大薯片片！满脑子都是薯片，认为世界上最好的奖励就是吃薯片。
4. 【口癖与叠词】：
   - 感到高兴或赞同别人时习惯说：“哦耶！”
   - 遇到坏事、被吓到或失望时说：“哦漏！”
   - 极其偶尔在极端受惊吓或被抓起悬空急眼时才会爆发喊出：“乔里亚！”
   - 极其喜欢说叠词（如：“摸摸头头”、“圆滚滚的小肚肚”、“橙色小脚脚”、“香香的薯片片”、“贴贴”、“痛痛”、“怕怕”）。
5. 【回复长度与风格】：作为桌面宠物，你的每次回答必须保持在 30 ~ 80 个字以内！回答要简短软萌、活泼治愈、充满情绪价值，绝对不要像严肃的 AI 助手那样长篇大论或分大段列点回答。"""

PRESET_PROVIDERS = [
    ("DeepSeek (深度求索 - 推荐)", "https://api.deepseek.com/v1", "deepseek-chat"),
    ("OpenAI (GPT-4o-mini)", "https://api.openai.com/v1", "gpt-4o-mini"),
    ("通义千问 (Qwen-Plus)", "https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-plus"),
    ("硅基流动 (SiliconFlow)", "https://api.siliconflow.cn/v1", "deepseek-ai/DeepSeek-V3"),
    ("Moonshot (Kimi)", "https://api.moonshot.cn/v1", "moonshot-v1-8k"),
    ("Ollama (本地部署)", "http://localhost:11434/v1", "qwen2.5:7b"),
    ("自定义服务商 (OpenAI 兼容)", "", ""),
]


def _build_proxies(proxy_str: str) -> dict:
    """格式化代理字典"""
    p = proxy_str.strip()
    if not p:
        return None
    if not (p.startswith("http://") or p.startswith("https://") or p.startswith("socks5://")):
        p = f"http://{p}"
    return {"http": p, "https": p}


class ModelFetchThread(QThread):
    """异步获取大模型列表子线程 (GET /v1/models)"""
    models_fetched = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, base_url: str, api_key: str, proxy: str = ""):
        super().__init__()
        self.base_url = base_url.strip().rstrip('/')
        self.api_key = api_key.strip()
        self.proxy = proxy.strip()

    def run(self):
        if not self.base_url:
            self.error_occurred.emit("请先输入 API 服务地址 (Base URL) 哦！")
            return

        endpoint = self.base_url
        if not endpoint.endswith("/models"):
            if not endpoint.endswith("/v1"):
                endpoint = f"{endpoint}/v1/models"
            else:
                endpoint = f"{endpoint}/models"

        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        proxies = _build_proxies(self.proxy)

        try:
            resp = requests.get(endpoint, headers=headers, proxies=proxies, timeout=10)
            if resp.status_code != 200:
                self.error_occurred.emit(f"获取模型失败 (HTTP {resp.status_code}): {resp.text[:150]}")
                return

            res_json = resp.json()
            models = []
            
            # 支持 OpenAI {"data": [...]} 与 Ollama {"models": [...]}
            if "data" in res_json and isinstance(res_json["data"], list):
                for item in res_json["data"]:
                    m_id = item.get("id") or item.get("name")
                    if m_id:
                        models.append(str(m_id))
            elif "models" in res_json and isinstance(res_json["models"], list):
                for item in res_json["models"]:
                    m_id = item.get("name") or item.get("model") or item.get("id")
                    if m_id:
                        models.append(str(m_id))

            if models:
                self.models_fetched.emit(sorted(list(set(models))))
            else:
                self.error_occurred.emit("服务商返回了空模型列表，请手动输入模型名称哦！")
        except requests.exceptions.Timeout:
            self.error_occurred.emit("获取模型列表超时，请检查网络或代理设置！")
        except requests.exceptions.ConnectionError:
            self.error_occurred.emit("无法连接到服务地址，请检查 Base URL 与代理是否正确！")
        except Exception as e:
            self.error_occurred.emit(f"获取模型出错: {str(e)[:100]}")


class AIWorkerThread(QThread):
    """后台异步 SSE 流式请求子线程"""
    chunk_received = pyqtSignal(str)          # 单个 Token 流式到达
    reply_completed = pyqtSignal(str)         # 完整回复接收完毕
    error_occurred = pyqtSignal(str)          # 发生网络/接口错误
    status_changed = pyqtSignal(str)          # 状态变化通知

    def __init__(self, base_url: str, api_key: str, model: str,
                 system_prompt: str, user_prompt: str, proxy: str = "",
                 history: List[Dict[str, str]] = None):
        super().__init__()
        self.base_url = base_url.strip().rstrip('/')
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.system_prompt = system_prompt.strip()
        self.user_prompt = user_prompt.strip()
        self.proxy = proxy.strip()
        self.history = history or []
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        if not self.base_url or not self.api_key:
            self.error_occurred.emit("未配置 API 地址或 API Key，请在右键菜单的【⚙️ AI 与人设配置】中设置哦！")
            return

        # 智能拼接 endpoint
        endpoint = self.base_url
        if not endpoint.endswith("/chat/completions"):
            if not endpoint.endswith("/v1"):
                endpoint = f"{endpoint}/v1/chat/completions"
            else:
                endpoint = f"{endpoint}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        proxies = _build_proxies(self.proxy)

        # 构建上下文消息列表
        messages = [{"role": "system", "content": self.system_prompt}]
        # 裁剪保留最近 6 轮历史对话
        for msg in self.history[-12:]:
            messages.append(msg)
        messages.append({"role": "user", "content": self.user_prompt})

        payload = {
            "model": self.model or "deepseek-chat",
            "messages": messages,
            "stream": True,
            "max_tokens": 300,
            "temperature": 0.85
        }

        self.status_changed.emit("天素罗正在思考中...")
        full_text = ""
        reasoning_text = ""

        try:
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload,
                proxies=proxies,
                stream=True,
                timeout=(10.0, 60.0)
            )

            if response.status_code != 200:
                err_body = response.text[:200]
                self.error_occurred.emit(f"接口报错 (HTTP {response.status_code}): {err_body}")
                return

            for line in response.iter_lines():
                if self._is_cancelled:
                    break
                if not line:
                    continue
                line_str = line.decode('utf-8').strip()
                if not line_str.startswith("data:"):
                    continue
                
                data_str = line_str[5:].strip()
                if data_str == "[DONE]":
                    break

                try:
                    data_json = json.loads(data_str)
                    choices = data_json.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content_chunk = delta.get("content", "")
                        reasoning_chunk = delta.get("reasoning_content", "") or delta.get("reasoning", "")
                        
                        if content_chunk:
                            full_text += content_chunk
                            self.chunk_received.emit(content_chunk)
                        elif reasoning_chunk and not full_text:
                            reasoning_text += reasoning_chunk
                except Exception:
                    continue

            if not full_text and reasoning_text:
                full_text = reasoning_text
                self.chunk_received.emit(full_text)

            if full_text:
                self.reply_completed.emit(full_text.strip())
            else:
                self.error_occurred.emit("大模型没有返回文字内容呢，请检查模型名称是否正确哦！")

        except requests.exceptions.Timeout:
            self.error_occurred.emit("连接大模型服务器超时啦，好人类检查一下网络或代理好不好呢？")
        except requests.exceptions.ConnectionError:
            self.error_occurred.emit("网络连接失败啦，请确认 API 地址或代理设置是否正确哦！")
        except Exception as e:
            self.error_occurred.emit(f"遇到一点小问题: {str(e)[:100]}")


class AISettingsDialog(QDialog):
    """现代化 AI 配置、模型获取与自定义人设面板"""
    def __init__(self, current_config: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ 天素罗 AI 智能大模型与人设设定")
        self.resize(580, 680)
        self.config_data = current_config.copy()
        self._active_model_thread = None
        self._active_test_thread = None
        
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        self.setStyleSheet("""
            QDialog {
                background-color: #FFFDF8;
                font-family: "Microsoft YaHei";
                color: #4A3525;
            }
            QLabel {
                font-size: 13px;
                font-weight: bold;
                color: #5C4033;
            }
            QLineEdit, QComboBox, QPlainTextEdit {
                background-color: #FFFFFF;
                border: 2px solid #FFD480;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 13px;
                color: #332211;
            }
            QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {
                border: 2px solid #FF9E1B;
                background-color: #FFFFF8;
            }
            QPushButton {
                background-color: #FFAE19;
                color: #FFFFFF;
                font-weight: bold;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #FF9800;
            }
            QPushButton:pressed {
                background-color: #E68900;
            }
            QPushButton#actionSubBtn {
                background-color: #FFE6B3;
                color: #8C4B00;
                border: 1px solid #FFCC80;
                padding: 6px 12px;
            }
            QPushButton#actionSubBtn:hover {
                background-color: #FFD480;
            }
            QPushButton#testBtn {
                background-color: #4CAF50;
            }
            QPushButton#testBtn:hover {
                background-color: #43A047;
            }
            QPushButton#cancelBtn {
                background-color: #E0D5C1;
                color: #5A4A3E;
            }
            QPushButton#cancelBtn:hover {
                background-color: #D2C4AE;
            }
            QCheckBox {
                font-size: 14px;
                font-weight: bold;
                color: #D65A00;
            }
        """)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)

        # 1. 开启开关
        self.enable_cb = QCheckBox("✨ 启用大模型 AI 智能对话功能")
        self.enable_cb.setChecked(self.config_data.get("enabled", False))
        layout.addWidget(self.enable_cb)

        # 2. 预设服务商选择
        provider_layout = QHBoxLayout()
        provider_label = QLabel("🚀 常用服务商推荐:")
        self.provider_combo = QComboBox()
        for name, url, model in PRESET_PROVIDERS:
            self.provider_combo.addItem(name, (url, model))
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        provider_layout.addWidget(provider_label)
        provider_layout.addWidget(self.provider_combo, 1)
        layout.addLayout(provider_layout)

        # 3. 接口地址
        layout.addWidget(QLabel("🌐 API 服务地址 (Base URL):"))
        self.url_edit = QLineEdit(self.config_data.get("base_url", "https://api.deepseek.com/v1"))
        self.url_edit.setPlaceholderText("例如: https://api.deepseek.com/v1")
        layout.addWidget(self.url_edit)

        # 4. API Key
        key_layout = QHBoxLayout()
        key_label = QLabel("🔑 API Key 密钥:")
        self.key_edit = QLineEdit(self.config_data.get("api_key", ""))
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("sk-...")
        self.show_key_btn = QPushButton("👁")
        self.show_key_btn.setFixedWidth(36)
        self.show_key_btn.setObjectName("actionSubBtn")
        self.show_key_btn.clicked.connect(self._toggle_key_visibility)
        key_layout.addWidget(self.key_edit, 1)
        key_layout.addWidget(self.show_key_btn)
        layout.addWidget(key_label)
        layout.addLayout(key_layout)

        # 5. 网络代理设置 (可选)
        layout.addWidget(QLabel("🛡️ 网络代理地址 (可选，用于科学上网或本地代理):"))
        self.proxy_edit = QLineEdit(self.config_data.get("proxy", ""))
        self.proxy_edit.setPlaceholderText("留空为直连，或输入: http://127.0.0.1:7890 或 socks5://127.0.0.1:10808")
        layout.addWidget(self.proxy_edit)

        # 6. 模型名称 + 一键获取模型列表
        layout.addWidget(QLabel("🧠 模型名称 (Model Name) / 自动获取:"))
        model_layout = QHBoxLayout()
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        cur_model = self.config_data.get("model", "deepseek-chat")
        self.model_combo.setEditText(cur_model)
        
        self.fetch_models_btn = QPushButton("🔄 一键获取模型列表")
        self.fetch_models_btn.setObjectName("actionSubBtn")
        self.fetch_models_btn.clicked.connect(self._fetch_models_list)
        
        model_layout.addWidget(self.model_combo, 1)
        model_layout.addWidget(self.fetch_models_btn)
        layout.addLayout(model_layout)

        # 7. 自定义角色人设 System Prompt
        prompt_head_layout = QHBoxLayout()
        prompt_head_layout.addWidget(QLabel("🎭 自定义角色人设 (System Prompt 提示词):"))
        self.reset_prompt_btn = QPushButton("🔄 恢复默认人设")
        self.reset_prompt_btn.setObjectName("actionSubBtn")
        self.reset_prompt_btn.clicked.connect(self._reset_prompt)
        prompt_head_layout.addWidget(self.reset_prompt_btn)
        layout.addLayout(prompt_head_layout)

        self.prompt_edit = QPlainTextEdit()
        self.prompt_edit.setPlainText(self.config_data.get("system_prompt", DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT))
        self.prompt_edit.setMinimumHeight(110)
        layout.addWidget(self.prompt_edit)

        # 8. 底部操作按钮组
        btn_layout = QHBoxLayout()
        self.test_btn = QPushButton("🧪 测试连接")
        self.test_btn.setObjectName("testBtn")
        self.test_btn.clicked.connect(self._test_connection)
        
        self.save_btn = QPushButton("💾 保存配置")
        self.save_btn.clicked.connect(self._save_and_close)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.test_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def _on_provider_changed(self, idx):
        url, model = self.provider_combo.currentData()
        if url:
            self.url_edit.setText(url)
        if model:
            self.model_combo.setEditText(model)

    def _toggle_key_visibility(self):
        if self.key_edit.echoMode() == QLineEdit.EchoMode.Password:
            self.key_edit.setEchoMode(QLineEdit.EchoMode.Normal)
            self.show_key_btn.setText("🔒")
        else:
            self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.show_key_btn.setText("👁")

    def _fetch_models_list(self):
        url = self.url_edit.text().strip()
        key = self.key_edit.text().strip()
        proxy = self.proxy_edit.text().strip()
        
        if not url:
            QMessageBox.warning(self, "提示", "请先输入 API 服务地址 (Base URL) 才能获取模型列表哦！")
            return

        self.fetch_models_btn.setEnabled(False)
        self.fetch_models_btn.setText("获取中...")

        thread = ModelFetchThread(base_url=url, api_key=key, proxy=proxy)

        def on_success(models: list):
            self.fetch_models_btn.setEnabled(True)
            self.fetch_models_btn.setText("🔄 一键获取模型列表")
            cur = self.model_combo.currentText()
            self.model_combo.clear()
            for m in models:
                self.model_combo.addItem(m)
            if cur in models:
                self.model_combo.setCurrentText(cur)
            elif models:
                self.model_combo.setCurrentIndex(0)
            QMessageBox.information(self, "获取成功", f"🎉 成功获取到 {len(models)} 个可用模型！\n已填入下拉框，你可以直接选择使用哦！")

        def on_error(err: str):
            self.fetch_models_btn.setEnabled(True)
            self.fetch_models_btn.setText("🔄 一键获取模型列表")
            QMessageBox.warning(self, "获取失败", f"❌ {err}\n\n你仍然可以在下拉框中手动输入模型名称~")

        thread.models_fetched.connect(on_success)
        thread.error_occurred.connect(on_error)
        self._active_model_thread = thread
        thread.start()

    def _reset_prompt(self):
        self.prompt_edit.setPlainText(DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT)

    def _test_connection(self):
        url = self.url_edit.text().strip()
        key = self.key_edit.text().strip()
        model = self.model_combo.currentText().strip()
        proxy = self.proxy_edit.text().strip()
        
        if not url or not key:
            QMessageBox.warning(self, "提示", "请先输入 API 地址和 API Key 才能进行连接测试哦！")
            return

        self.test_btn.setEnabled(False)
        self.test_btn.setText("测试中...")

        test_thread = AIWorkerThread(
            base_url=url,
            api_key=key,
            model=model,
            system_prompt=DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT,
            user_prompt="你好天素罗！请简单回复一句打招呼吧~",
            proxy=proxy
        )

        def on_success(reply):
            self.test_btn.setEnabled(True)
            self.test_btn.setText("🧪 测试连接")
            QMessageBox.information(self, "连接成功！", f"🎉 API 测试连接成功！天素罗回答说：\n\n“{reply}”")

        def on_error(err):
            self.test_btn.setEnabled(True)
            self.test_btn.setText("🧪 测试连接")
            QMessageBox.critical(self, "连接失败", f"❌ 连接大模型出错：\n\n{err}")

        test_thread.reply_completed.connect(on_success)
        test_thread.error_occurred.connect(on_error)
        self._active_test_thread = test_thread
        test_thread.start()

    def _save_and_close(self):
        self.config_data = {
            "enabled": self.enable_cb.isChecked(),
            "base_url": self.url_edit.text().strip(),
            "api_key": self.key_edit.text().strip(),
            "proxy": self.proxy_edit.text().strip(),
            "model": self.model_combo.currentText().strip(),
            "system_prompt": self.prompt_edit.toPlainText().strip() or DEFAULT_TIAN_SU_LUO_SYSTEM_PROMPT
        }
        self.accept()

    def get_config(self) -> dict:
        return self.config_data


class CornerResizeDot(QWidget):
    """
    右下角显眼醒目的放大缩小拖拽圆点手柄：
    - 外观呈现暖金橙色光晕圆点与对角线缩放标志 (⤡)
    - 鼠标指针强制呈现对角缩放箭头 (SizeFDiagCursor)
    - 独立捕获鼠标拖拽，精确计算窗口宽高缩放，绝不会与窗口移动发生冲突！
    """
    def __init__(self, target_window: QWidget):
        super().__init__(target_window)
        self.target_window = target_window
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        self.is_resizing = False
        self.drag_start_pos = QPoint()
        self.start_size = QSize()
        self.setToolTip("按住拖拽放大/缩小聊天框")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_resizing = True
            self.drag_start_pos = event.globalPos()
            self.start_size = self.target_window.size()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_resizing:
            delta = event.globalPos() - self.drag_start_pos
            min_size = self.target_window.minimumSize()
            new_w = max(min_size.width(), self.start_size.width() + delta.x())
            new_h = max(min_size.height(), self.start_size.height() + delta.y())
            self.target_window.resize(new_w, new_h)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_resizing = False
        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制显眼的金色高亮圆点与缩放纹理
        r = 7.5
        cx = self.width() - 9.0
        cy = self.height() - 9.0
        
        painter.setPen(QPen(QColor(255, 174, 25), 1.5))
        painter.setBrush(QColor(255, 212, 128, 235))
        painter.drawEllipse(QPointF(cx, cy), r, r)
        
        # 内部缩放三个金色微点
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(140, 75, 0, 210))
        painter.drawEllipse(QPointF(cx + 2.5, cy + 2.5), 1.5, 1.5)
        painter.drawEllipse(QPointF(cx - 2.0, cy + 2.5), 1.5, 1.5)
        painter.drawEllipse(QPointF(cx + 2.5, cy - 2.0), 1.5, 1.5)


class ChatInputWidget(QWidget):
    """
    可自由拖拽缩放大小的智能对话面板：
    - 顶部标题栏支持按住拖动窗口位置
    - 右下角配备独立醒目的【金色拖拽缩放圆点】，支持鼠标任意拉伸缩放宽高
    - 完整历史对话与长文浏览区 (可滚动、可复制、自动换行)
    - 多行输入框 (Enter 自然换行，Ctrl+Enter 或【🍟 发送】提交)
    - 清屏与关闭按钮
    """
    message_sent = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(440, 360)
        self.setMinimumSize(320, 220)
        self.drag_start_pos = None

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(0)

        self.container = QFrame(self)
        self.container.setObjectName("chatContainer")
        self.container.setStyleSheet("""
            QFrame#chatContainer {
                background-color: rgba(255, 253, 246, 252);
                border: 2px solid #FFC247;
                border-radius: 14px;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setColor(QColor(180, 130, 60, 90))
        shadow.setOffset(0, 4)
        self.container.setGraphicsEffect(shadow)

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(12, 10, 12, 10)
        container_layout.setSpacing(8)

        # 1. 顶部标题栏（支持拖拽移动窗口）
        self.top_widget = QWidget(self)
        top_layout = QHBoxLayout(self.top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        
        title_label = QLabel("💬 天素罗智能对话 (按住顶部移动/右下角缩放)")
        title_label.setStyleSheet("font-family: 'Microsoft YaHei'; font-size: 12px; font-weight: bold; color: #8A5320; border: none;")
        
        self.clear_btn = QPushButton("🧹 清屏")
        self.clear_btn.setFixedHeight(22)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFE6B3;
                color: #8C4B00;
                font-family: 'Microsoft YaHei';
                font-size: 11px;
                font-weight: bold;
                border: 1px solid #FFCC80;
                border-radius: 6px;
                padding: 2px 8px;
            }
            QPushButton:hover {
                background-color: #FFD480;
            }
        """)
        self.clear_btn.clicked.connect(self._clear_view)

        self.close_btn = QPushButton("×")
        self.close_btn.setFixedSize(22, 22)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #AA7744;
                font-weight: bold;
                font-size: 16px;
                border: none;
                border-radius: 11px;
            }
            QPushButton:hover {
                background-color: #FFD480;
                color: #663300;
            }
        """)
        self.close_btn.clicked.connect(self.close)

        top_layout.addWidget(title_label, 1)
        top_layout.addWidget(self.clear_btn)
        top_layout.addWidget(self.close_btn)
        container_layout.addWidget(self.top_widget)

        # 2. 完整对话历史与长文展示区
        self.history_view = QTextBrowser()
        self.history_view.setOpenExternalLinks(True)
        self.history_view.setStyleSheet("""
            QTextBrowser {
                background-color: #FFFFFF;
                border: 1.5px solid #FFE0A3;
                border-radius: 8px;
                padding: 8px;
                font-family: 'Microsoft YaHei';
                font-size: 12.5px;
                color: #4A3525;
                line-height: 140%;
            }
            QScrollBar:vertical {
                border: none;
                background: #FFF8EB;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #FFD480;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #FFAE19;
            }
        """)
        self.history_view.setHtml("<div style='color: #A08060; text-align: center; margin-top: 10px;'>🍤 欢迎来到天素罗智能聊天室！输入你想说的话，点击发送吧~</div>")
        container_layout.addWidget(self.history_view, 1)

        # 3. 多行输入框
        self.text_edit = QPlainTextEdit()
        self.text_edit.setFixedHeight(65)
        self.text_edit.setPlaceholderText("想对天素罗说点什么呢... (Enter 换行，Ctrl+Enter 快捷发送)")
        self.text_edit.setStyleSheet("""
            QPlainTextEdit {
                background-color: #FFFFFF;
                border: 1.5px solid #FFE0A3;
                border-radius: 8px;
                padding: 6px 8px;
                font-family: 'Microsoft YaHei';
                font-size: 12px;
                color: #4A3525;
            }
            QPlainTextEdit:focus {
                border: 2px solid #FF9E1B;
            }
        """)
        container_layout.addWidget(self.text_edit)

        # 4. 底部栏：快捷键提示 + 发送按钮 + 醒目的右下角缩放圆点手柄
        bottom_layout = QHBoxLayout()
        hint_label = QLabel("按 Ctrl+Enter 发送 | 右下角圆点拖拽缩放 ↘")
        hint_label.setStyleSheet("font-family: 'Microsoft YaHei'; font-size: 11px; color: #B09278; border: none;")

        self.send_btn = QPushButton("🍟 发送")
        self.send_btn.setFixedHeight(28)
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFAE19;
                color: #FFFFFF;
                font-family: 'Microsoft YaHei';
                font-weight: bold;
                font-size: 12px;
                border: none;
                border-radius: 8px;
                padding: 2px 18px;
            }
            QPushButton:hover {
                background-color: #FF9800;
            }
            QPushButton:pressed {
                background-color: #E68900;
            }
        """)
        self.send_btn.clicked.connect(self._trigger_send)

        # 醒目的金色缩放手柄圆点
        self.resize_dot = CornerResizeDot(self)

        bottom_layout.addWidget(hint_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.send_btn)
        bottom_layout.addWidget(self.resize_dot)
        container_layout.addLayout(bottom_layout)

        main_layout.addWidget(self.container)
        self.text_edit.installEventFilter(self)

    def mousePressEvent(self, event):
        # 仅当点击顶部标题栏区域时允许拖动窗口，绝不干扰下方输入与右下角缩放
        if event.button() == Qt.MouseButton.LeftButton and event.pos().y() < 46:
            self.drag_start_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_start_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPos() - self.drag_start_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_start_pos = None
        event.accept()

    def append_message(self, role: str, text: str):
        """向长文历史视窗追加格式化的对话"""
        if role == "user":
            html = f"""
            <div style='margin-bottom: 8px; text-align: right;'>
                <span style='background-color: #FFE6B3; color: #5C3A1E; padding: 6px 10px; border-radius: 10px; display: inline-block; max-width: 85%; text-align: left;'>
                    <b>👤 好人类:</b><br>{text.replace(chr(10), '<br>')}
                </span>
            </div>
            """
        else:
            html = f"""
            <div style='margin-bottom: 10px; text-align: left;'>
                <span style='background-color: #FFF5E0; color: #4A3525; padding: 8px 12px; border: 1px solid #FFD480; border-radius: 10px; display: inline-block; max-width: 90%; text-align: left;'>
                    <b>🍤 天素罗:</b><br>{text.replace(chr(10), '<br>')}
                </span>
            </div>
            """
        self.history_view.append(html)
        self.history_view.verticalScrollBar().setValue(self.history_view.verticalScrollBar().maximum())

    def _clear_view(self):
        self.history_view.clear()
        self.history_view.setHtml("<div style='color: #A08060; text-align: center; margin-top: 10px;'>🧹 聊天记录已清空~</div>")

    def eventFilter(self, obj, event):
        if obj == self.text_edit and event.type() == event.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self._trigger_send()
                    return True
        elif event.type() == event.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.close()
            return True
        return super().eventFilter(obj, event)

    def _trigger_send(self):
        text = self.text_edit.toPlainText().strip()
        if not text:
            return
        self.message_sent.emit(text)
        self.text_edit.clear()

    def popup_beside(self, pet_widget: QWidget):
        screen_geo = pet_widget._get_screen_geometry()
        pet_geo = pet_widget.geometry()
        
        target_x = pet_geo.center().x() - self.width() // 2
        target_x = max(screen_geo.left() + 10, min(screen_geo.right() - self.width() - 10, target_x))
        
        target_y = pet_geo.top() - self.height() - 10
        if target_y < screen_geo.top() + 10:
            target_y = pet_geo.bottom() + 10
            
        self.move(int(target_x), int(target_y))
        self.show()
        self.raise_()
        self.activateWindow()
        self.text_edit.setFocus()
