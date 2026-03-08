import html
import os
import shutil
from pathlib import Path

from PyQt5.QtCore import QSettings, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt5.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .constants import APP_NAME, APP_ORG
from .settings_dialog import SettingsDialog
from .theme import Theme
from .widgets import CardWidget, StyledButton
from .worker import UnzipWorker


class UnzipGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings(APP_ORG, APP_NAME)
        self.worker = None

        self.setWindowTitle("ArchiveMaster")
        self.setMinimumSize(920, 700)
        self.setWindowIcon(self.build_icon())

        self.folder_path = self.settings.value("folder_path", os.getcwd(), type=str)
        self.sevenzip_path = self.settings.value("sevenzip_path", self.find_sevenzip_default(), type=str)

        self.init_ui()
        self.load_saved_options()
        self.refresh_status_ui()

        self.log_message("ArchiveMaster 已启动")
        self.log_message(f"工作目录: {self.folder_path}")
        self.log_message(f"7-Zip: {self.sevenzip_path if self.sevenzip_path else '未配置'}")

    def init_ui(self):
        central = QWidget()
        central.setObjectName("root")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)

        banner = CardWidget()
        banner.setObjectName("heroCard")
        banner_layout = QVBoxLayout(banner)
        banner_layout.setContentsMargins(24, 22, 24, 22)
        banner_layout.setSpacing(10)

        hero_top = QHBoxLayout()
        hero_top.setSpacing(10)

        status_dot = QLabel("●")
        status_dot.setObjectName("heroDot")
        status_text = QLabel("Ready for Batch Extract")
        status_text.setObjectName("heroStatus")
        hero_top.addWidget(status_dot)
        hero_top.addWidget(status_text)
        hero_top.addStretch()

        quick_hint = QLabel("支持自动识别分卷 / 自定义扩展名 / 删除源文件")
        quick_hint.setObjectName("heroHint")
        hero_top.addWidget(quick_hint)

        title = QLabel("ArchiveMaster")
        title.setObjectName("heroTitle")
        subtitle = QLabel("批量解压、分卷识别、自定义扩展名一次完成")
        subtitle.setObjectName("heroSubtitle")

        banner_layout.addLayout(hero_top)
        banner_layout.addWidget(title)
        banner_layout.addWidget(subtitle)
        root.addWidget(banner)

        config_card = CardWidget()
        config_card.setObjectName("configCard")
        config_layout = QVBoxLayout(config_card)
        config_layout.setContentsMargins(22, 20, 22, 20)
        config_layout.setSpacing(12)

        config_title = QLabel("任务配置")
        config_title.setObjectName("cardTitle")
        config_layout.addWidget(config_title)

        form = QFormLayout()
        form.setSpacing(10)
        form.setHorizontalSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        folder_row = QHBoxLayout()
        folder_row.setSpacing(10)
        self.folder_label = QLabel(self.folder_path)
        self.folder_label.setWordWrap(True)
        self.folder_label.setObjectName("inlineValue")
        folder_btn = StyledButton("选择目录", "secondary")
        folder_btn.clicked.connect(self.select_folder)
        folder_row.addWidget(self.folder_label, 1)
        folder_row.addWidget(folder_btn)
        form.addRow("工作目录", folder_row)

        sevenzip_row = QHBoxLayout()
        sevenzip_row.setSpacing(10)
        self.sevenzip_label = QLabel("")
        self.sevenzip_label.setWordWrap(True)
        self.sevenzip_label.setObjectName("inlineValue")
        sevenzip_btn = StyledButton("配置 7-Zip", "secondary")
        sevenzip_btn.clicked.connect(self.open_settings)
        sevenzip_row.addWidget(self.sevenzip_label, 1)
        sevenzip_row.addWidget(sevenzip_btn)
        form.addRow("7-Zip", sevenzip_row)

        self.extract_folder_cb = QCheckBox("解压到同名文件夹")
        self.extract_folder_cb.setChecked(True)
        form.addRow("输出策略", self.extract_folder_cb)

        self.delete_after_cb = QCheckBox("解压后删除原文件和分卷")
        self.delete_after_cb.setStyleSheet(f"color: {Theme.DANGER}; font-weight: 600;")
        form.addRow("清理策略", self.delete_after_cb)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("可留空")
        form.addRow("全局密码", self.password_input)

        self.custom_formats_input = QLineEdit()
        self.custom_formats_input.setPlaceholderText("例如: datzip, .abc, backup")
        form.addRow("自定义扩展名", self.custom_formats_input)

        config_layout.addLayout(form)
        root.addWidget(config_card)

        log_card = CardWidget()
        log_card.setObjectName("logCard")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(22, 18, 22, 18)
        log_layout.setSpacing(10)

        log_header = QHBoxLayout()
        log_title = QLabel("运行日志")
        log_title.setObjectName("cardTitle")
        self.stats_label = QLabel("待命")
        self.stats_label.setObjectName("badgeInfo")
        clear_btn = StyledButton("清空", "secondary")
        clear_btn.clicked.connect(self.clear_logs)

        log_header.addWidget(log_title)
        log_header.addStretch()
        log_header.addWidget(self.stats_label)
        log_header.addWidget(clear_btn)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setObjectName("log")

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("准备就绪")

        log_layout.addLayout(log_header)
        log_layout.addWidget(self.log_text, 1)
        log_layout.addWidget(self.progress_bar)
        root.addWidget(log_card, 1)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.status_chip = QLabel("系统状态: 就绪")
        self.status_chip.setObjectName("statusChip")

        self.start_btn = StyledButton("开始解压", "primary")
        self.stop_btn = StyledButton("停止", "danger")
        self.stop_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_extraction)
        self.stop_btn.clicked.connect(self.stop_extraction)

        actions.addWidget(self.status_chip)
        actions.addStretch()
        actions.addWidget(self.start_btn)
        actions.addWidget(self.stop_btn)
        root.addLayout(actions)

        self.status_bar = self.statusBar()
        self.status_bar.showMessage("就绪")

        self.apply_stylesheet()

    def apply_stylesheet(self):
        self.setStyleSheet(
            f"""
            QWidget#root {{
                background: qradialgradient(cx:0.10, cy:0.0, radius:1.1,
                    fx:0.2, fy:0.1,
                    stop:0 #ddeafe, stop:0.55 #edf3fb, stop:1 #f5f8fc);
                color: {Theme.TEXT};
            }}
            #CardWidget {{
                background: {Theme.SURFACE};
                border: 1px solid {Theme.BORDER};
                border-radius: 16px;
            }}
            #heroCard {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #f8fbff, stop:1 #f4f9ff);
                border: 1px solid #cfe0f5;
            }}
            QLabel#heroDot {{
                color: {Theme.SUCCESS};
                font-size: 14px;
                font-weight: 900;
            }}
            QLabel#heroStatus {{
                color: {Theme.TEXT_MUTED};
                font-size: 12px;
                font-weight: 700;
            }}
            QLabel#heroHint {{
                color: {Theme.PRIMARY_DARK};
                font-size: 12px;
                font-weight: 700;
                background: #e5f0ff;
                border: 1px solid #bfd5f2;
                border-radius: 8px;
                padding: 4px 10px;
            }}
            QLabel#heroTitle {{
                font-size: 34px;
                font-weight: 900;
                letter-spacing: 0.4px;
            }}
            QLabel#heroSubtitle {{
                color: {Theme.TEXT_MUTED};
                font-size: 13px;
            }}
            QLabel#cardTitle {{
                font-size: 18px;
                font-weight: 800;
            }}
            QLabel#badgeInfo {{
                color: {Theme.PRIMARY_DARK};
                background: #eaf2ff;
                border: 1px solid #c9daf3;
                border-radius: 8px;
                padding: 4px 10px;
                font-weight: 700;
            }}
            QLabel#inlineValue {{
                background: {Theme.SURFACE_ALT};
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 10px;
                color: {Theme.TEXT_MUTED};
            }}
            QFormLayout QLabel {{
                color: {Theme.TEXT_MUTED};
                font-weight: 700;
            }}
            QLineEdit {{
                background: white;
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 10px;
                selection-background-color: {Theme.PRIMARY_LIGHT};
            }}
            QLineEdit:focus {{
                border: 1px solid {Theme.PRIMARY};
                background: #fbfdff;
            }}
            QCheckBox {{
                font-size: 13px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid {Theme.BORDER};
                background: white;
            }}
            QCheckBox::indicator:checked {{
                background: {Theme.PRIMARY};
                border-color: {Theme.PRIMARY};
            }}
            QTextEdit#log {{
                background: #f8fbff;
                border: 1px solid {Theme.BORDER};
                border-radius: 10px;
                font-family: Consolas;
                font-size: 12px;
                padding: 8px;
            }}
            QProgressBar {{
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                text-align: center;
                min-height: 22px;
                background: {Theme.SURFACE_ALT};
                color: {Theme.TEXT};
                font-weight: 700;
            }}
            QProgressBar::chunk {{
                border-radius: 8px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Theme.PRIMARY}, stop:1 {Theme.PRIMARY_LIGHT});
            }}
            QLabel#statusChip {{
                color: {Theme.TEXT_MUTED};
                background: #ffffff;
                border: 1px solid {Theme.BORDER};
                border-radius: 10px;
                padding: 8px 12px;
                font-weight: 700;
            }}
            QStatusBar {{
                background: {Theme.SURFACE};
                border-top: 1px solid {Theme.BORDER};
                color: {Theme.TEXT_MUTED};
            }}
            """
        )

    def build_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setBrush(QColor(Theme.PRIMARY))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(4, 4, 56, 56, 14, 14)

        painter.setBrush(QColor("white"))
        painter.drawRoundedRect(18, 12, 28, 35, 5, 5)

        painter.setPen(QColor(Theme.PRIMARY_DARK))
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.drawText(23, 37, "ZIP")

        painter.end()
        return QIcon(pixmap)

    def find_sevenzip_default(self):
        in_path = shutil.which("7z.exe")
        if in_path:
            return in_path

        candidates = [
            r"C:\Program Files\7-Zip\7z.exe",
            r"C:\Program Files (x86)\7-Zip\7z.exe",
            os.path.expanduser(r"~\AppData\Local\Programs\7-Zip\7z.exe"),
        ]
        for item in candidates:
            if Path(item).exists():
                return item
        return ""

    def clear_logs(self):
        self.log_text.clear()

    def refresh_status_ui(self):
        sevenzip_ok = bool(self.sevenzip_path and Path(self.sevenzip_path).exists())
        if sevenzip_ok:
            self.sevenzip_label.setText(self.sevenzip_path)
            self.sevenzip_label.setStyleSheet(
                f"background: {Theme.SURFACE_ALT}; color: {Theme.SUCCESS}; border: 1px solid {Theme.BORDER};"
                "border-radius: 8px; padding: 8px 10px; font-weight: 600;"
            )
            self.status_chip.setText("系统状态: 就绪")
            self.status_chip.setStyleSheet(
                f"color: {Theme.SUCCESS}; background: #edf9f1; border: 1px solid #b9e6c8;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.status_bar.showMessage("就绪")
        else:
            self.sevenzip_label.setText("未配置或路径无效")
            self.sevenzip_label.setStyleSheet(
                f"background: {Theme.SURFACE_ALT}; color: {Theme.DANGER}; border: 1px solid {Theme.BORDER};"
                "border-radius: 8px; padding: 8px 10px; font-weight: 600;"
            )
            self.status_chip.setText("系统状态: 待配置")
            self.status_chip.setStyleSheet(
                f"color: {Theme.DANGER}; background: #fff1f1; border: 1px solid #f5c7c7;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.status_bar.showMessage("请先配置 7-Zip 路径")

    def load_saved_options(self):
        self.extract_folder_cb.setChecked(self.settings.value("extract_to_folder", True, type=bool))
        self.delete_after_cb.setChecked(self.settings.value("delete_after", False, type=bool))
        self.custom_formats_input.setText(self.settings.value("custom_formats", "", type=str))

    def save_current_options(self):
        self.settings.setValue("folder_path", self.folder_path)
        self.settings.setValue("sevenzip_path", self.sevenzip_path)
        self.settings.setValue("extract_to_folder", self.extract_folder_cb.isChecked())
        self.settings.setValue("delete_after", self.delete_after_cb.isChecked())
        self.settings.setValue("custom_formats", self.custom_formats_input.text().strip())

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择工作目录",
            self.folder_path if self.folder_path else str(Path.home()),
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if folder:
            self.folder_path = folder
            self.folder_label.setText(folder)
            self.status_bar.showMessage(f"目录已切换: {folder}")
            self.log_message(f"目录切换为: {folder}")
            self.save_current_options()

    def open_settings(self):
        dialog = SettingsDialog(self.sevenzip_path, self)
        if dialog.exec_() == QDialog.Accepted:
            path = dialog.get_path()
            if path:
                self.sevenzip_path = path
                self.save_current_options()
                self.refresh_status_ui()
                self.log_message(f"7-Zip 路径已更新: {path}")

    def start_extraction(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "提示", "已有任务在运行")
            return

        if not self.sevenzip_path or not Path(self.sevenzip_path).exists():
            QMessageBox.critical(self, "错误", "7-Zip 路径无效，请先在设置中配置")
            return

        if self.delete_after_cb.isChecked():
            reply = QMessageBox.warning(
                self,
                "确认删除",
                "当前选择了解压后删除源文件。该操作不可撤销，确认继续？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        password = self.password_input.text().strip() or None
        custom_formats = self.custom_formats_input.text().strip()

        self.worker = UnzipWorker(
            self.folder_path,
            self.extract_folder_cb.isChecked(),
            password,
            custom_formats,
            self.sevenzip_path,
            self.delete_after_cb.isChecked(),
        )
        self.worker.progress.connect(self.update_progress)
        self.worker.log.connect(self.log_message)
        self.worker.error.connect(self.handle_error)
        self.worker.finished.connect(self.extraction_finished)

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("正在准备任务")
        self.stats_label.setText("执行中")
        self.status_chip.setText("系统状态: 运行中")
        self.status_chip.setStyleSheet(
            f"color: {Theme.PRIMARY_DARK}; background: #e9f3ff; border: 1px solid #c8dcf8;"
            "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
        )
        self.status_bar.showMessage("正在解压...")
        self.log_message("========================================")
        self.log_message("任务开始")
        self.log_message("========================================")

        self.save_current_options()
        self.worker.start()

    def stop_extraction(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.stop_btn.setEnabled(False)
            self.status_chip.setText("系统状态: 正在停止")
            self.status_bar.showMessage("正在停止任务...")
            self.log_message("收到停止请求，正在结束当前任务...")

    def update_progress(self, current, total):
        if total <= 0:
            return
        progress = int((current / total) * 100)
        self.progress_bar.setValue(progress)
        self.progress_bar.setFormat(f"{current}/{total} ({progress}%)")
        self.stats_label.setText(f"{current}/{total}")

    def log_message(self, message):
        safe = html.escape(message)
        low = message.lower()
        if "✓" in message:
            color = Theme.SUCCESS
        elif "x" in low or "错误" in message or "失败" in message:
            color = Theme.DANGER
        elif "处理" in message or "输出目录" in message:
            color = Theme.PRIMARY
        else:
            color = Theme.TEXT

        self.log_text.append(f"<span style='color:{color}'>{safe}</span>")
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def handle_error(self, message):
        self.log_message(f"错误: {message}")
        self.status_bar.showMessage("执行失败")

    def extraction_finished(self):
        worker = self.worker
        self.worker = None

        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        if not worker:
            return

        if worker.stopped_by_user:
            self.progress_bar.setFormat("已停止")
            self.status_bar.showMessage("任务已停止")
            self.stats_label.setText("已停止")
            self.status_chip.setText("系统状态: 已停止")
            self.status_chip.setStyleSheet(
                f"color: {Theme.WARNING}; background: #fff8eb; border: 1px solid #f7ddb2;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.log_message("任务已停止")
            QMessageBox.information(self, "已停止", "解压任务已停止")
            return

        if worker.total_count == 0:
            self.progress_bar.setValue(0)
            self.progress_bar.setFormat("无可处理文件")
            self.stats_label.setText("0/0")
            self.status_chip.setText("系统状态: 无任务")
            self.status_chip.setStyleSheet(
                f"color: {Theme.WARNING}; background: #fff8eb; border: 1px solid #f7ddb2;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.status_bar.showMessage("未找到可处理文件")
            return

        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("任务完成")
        self.stats_label.setText(f"成功 {worker.success_count}/{worker.total_count}")

        if worker.success_count == worker.total_count:
            self.status_bar.showMessage("全部解压完成")
            self.status_chip.setText("系统状态: 全部成功")
            self.status_chip.setStyleSheet(
                f"color: {Theme.SUCCESS}; background: #edf9f1; border: 1px solid #b9e6c8;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.log_message("任务完成，全部成功")
            QMessageBox.information(self, "完成", "解压任务已完成")
        else:
            self.status_bar.showMessage("任务完成，存在失败项")
            self.status_chip.setText("系统状态: 部分失败")
            self.status_chip.setStyleSheet(
                f"color: {Theme.DANGER}; background: #fff1f1; border: 1px solid #f5c7c7;"
                "border-radius: 10px; padding: 8px 12px; font-weight: 700;"
            )
            self.log_message("任务完成，部分文件解压失败")
            QMessageBox.warning(
                self,
                "部分失败",
                f"完成 {worker.success_count}/{worker.total_count}，请查看日志了解详情",
            )
