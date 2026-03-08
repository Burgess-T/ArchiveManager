import subprocess
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFileDialog, QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout

from .theme import Theme
from .widgets import StyledButton


class SettingsDialog(QDialog):
    def __init__(self, current_path="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("7-Zip 设置")
        self.setMinimumSize(620, 220)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowMaximizeButtonHint)
        self.setObjectName("settingsDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("配置 7-Zip 可执行文件")
        title.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {Theme.TEXT};")
        root.addWidget(title)

        hint = QLabel("通常为 7z.exe，配置后会自动保存。")
        hint.setStyleSheet(f"color: {Theme.TEXT_MUTED};")
        root.addWidget(hint)

        row = QHBoxLayout()
        self.path_input = QLineEdit(current_path)
        self.path_input.setPlaceholderText(r"示例: C:\Program Files\7-Zip\7z.exe")
        browse_btn = StyledButton("浏览", "secondary")
        browse_btn.clicked.connect(self.browse)

        row.addWidget(self.path_input, 1)
        row.addWidget(browse_btn)
        root.addLayout(row)

        controls = QHBoxLayout()
        test_btn = StyledButton("测试", "primary")
        test_btn.clicked.connect(self.test_path)
        cancel_btn = StyledButton("取消", "secondary")
        cancel_btn.clicked.connect(self.reject)
        save_btn = StyledButton("保存", "primary")
        save_btn.clicked.connect(self.accept)

        controls.addWidget(test_btn)
        controls.addStretch()
        controls.addWidget(cancel_btn)
        controls.addWidget(save_btn)
        root.addLayout(controls)

        self.apply_stylesheet()

    def apply_stylesheet(self):
        self.setStyleSheet(
            f"""
            QDialog#settingsDialog {{
                background: #f3f7fb;
            }}
            QLabel {{
                color: {Theme.TEXT};
            }}
            QLineEdit {{
                background: #ffffff;
                border: 1px solid {Theme.BORDER};
                border-radius: 8px;
                padding: 8px 10px;
                selection-background-color: {Theme.PRIMARY_LIGHT};
            }}
            QLineEdit:focus {{
                border: 1px solid {Theme.PRIMARY};
                background: #fbfdff;
            }}
            """
        )

    def browse(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 7z.exe",
            "C:\\Program Files\\7-Zip\\",
            "7-Zip 程序 (7z.exe);;可执行文件 (*.exe);;所有文件 (*.*)",
        )
        if file_path:
            self.path_input.setText(file_path)

    def test_path(self):
        path = self.path_input.text().strip()
        if not path:
            QMessageBox.warning(self, "提示", "请先输入 7-Zip 路径")
            return
        if not Path(path).exists():
            QMessageBox.critical(self, "错误", f"路径不存在: {path}")
            return

        try:
            result = subprocess.run(
                [path, "i"],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=5,
            )
            if result.returncode == 0:
                QMessageBox.information(self, "成功", "7-Zip 路径可用")
            else:
                msg = (result.stderr or result.stdout or "未知错误").strip()
                QMessageBox.critical(self, "失败", f"测试失败:\n{msg}")
        except Exception as exc:
            QMessageBox.critical(self, "失败", f"无法执行测试:\n{exc}")

    def get_path(self):
        return self.path_input.text().strip()
