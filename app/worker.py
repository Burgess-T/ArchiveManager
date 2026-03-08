import re
import subprocess
import time
from pathlib import Path

from PyQt5.QtCore import QThread, pyqtSignal


class UnzipWorker(QThread):
    progress = pyqtSignal(int, int)
    log = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, folder_path, extract_to_folder, password, custom_formats, sevenzip_path, delete_after):
        super().__init__()
        self.folder_path = Path(folder_path)
        self.extract_to_folder = extract_to_folder
        self.password = password
        self.custom_formats = custom_formats
        self.sevenzip_path = Path(sevenzip_path) if sevenzip_path else None
        self.delete_after = delete_after
        self._is_running = True
        self.current_process = None
        self.stopped_by_user = False
        self.success_count = 0
        self.total_count = 0

    def stop(self):
        self._is_running = False
        self.stopped_by_user = True
        if self.current_process and self.current_process.poll() is None:
            try:
                self.current_process.terminate()
                for _ in range(20):
                    if self.current_process.poll() is not None:
                        break
                    time.sleep(0.1)
                else:
                    self.current_process.kill()
            except Exception:
                pass

    def extract_archive(self, archive_path, output_dir, password=None):
        if not self.sevenzip_path or not self.sevenzip_path.exists():
            self.error.emit(f"7-Zip 路径无效: {self.sevenzip_path}")
            return False

        cmd = [str(self.sevenzip_path), "x", "-y", f"-o{output_dir}", f"-p{password or ''}", str(archive_path)]

        try:
            self.current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            proc = self.current_process
            if proc is None or proc.stdout is None or proc.stderr is None:
                self.log.emit("  x 无法启动 7-Zip 进程")
                return False

            while True:
                if not self._is_running:
                    try:
                        proc.terminate()
                        proc.wait(timeout=2)
                    except Exception:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                    return "stopped"

                try:
                    stdout, stderr = proc.communicate(timeout=0.2)
                    break
                except subprocess.TimeoutExpired:
                    continue

            output_text = f"{stdout}\n{stderr}".lower()
            if "wrong password" in output_text or "cannot open encrypted file" in output_text:
                self.log.emit("  x 密码错误")
                return False

            if proc.returncode == 0:
                return True

            error_text = (stderr or stdout).strip()
            self.log.emit(f"  x 错误: {error_text or ('7-Zip 退出码: ' + str(proc.returncode))}")
            return False
        except Exception as exc:
            self.log.emit(f"  x 异常: {exc}")
            return False
        finally:
            self.current_process = None

    def get_supported_formats(self):
        base_formats = {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz", ".tbz2", ".txz"}
        volume_formats = {".001", ".z01", ".r00", ".r01", ".part1.rar", ".7z.001"}

        custom_formats_set = set()
        if self.custom_formats:
            for fmt in self.custom_formats.split(","):
                normalized = fmt.strip().lower()
                if normalized:
                    if not normalized.startswith("."):
                        normalized = "." + normalized
                    custom_formats_set.add(normalized)

        return base_formats.union(volume_formats).union(custom_formats_set)

    def is_main_volume(self, filename, supported_formats):
        name_lower = filename.lower()

        if re.search(r"\.(001|z01|r01|part0*1\.rar)$", name_lower):
            return True
        if name_lower.endswith(".rar") and not re.search(r"\.[r-z]\d\d$", name_lower):
            return True
        if re.search(r"\.(7z|zip)\.001$", name_lower):
            return True

        for fmt in supported_formats:
            if name_lower.endswith(fmt):
                if not re.search(r"\.[zr]\d\d$", name_lower) and not name_lower.endswith(".002"):
                    if fmt not in {".001", ".z01", ".r00", ".r01"}:
                        return True

        return False

    def get_clean_name(self, filename):
        patterns = [
            r"\.part\d+\.rar$",
            r"\.(7z|zip)\.\d{3}$",
            r"\.\d{3}$",
            r"\.[zr]\d\d$",
            r"\.(7z|zip|tar|gz|bz2|xz|rar|tgz|tbz2|txz)$",
        ]

        name = filename
        changed = True
        while changed:
            changed = False
            for pattern in patterns:
                new_name = re.sub(pattern, "", name, flags=re.IGNORECASE)
                if new_name != name:
                    name = new_name
                    changed = True

        return name

    def get_volume_base_name(self, filename):
        patterns = [r"\.part\d+\.rar$", r"\.(7z|zip)\.\d{3}$", r"\.\d{3}$", r"\.[zr]\d\d$"]
        name = filename.lower()
        changed = True
        while changed:
            changed = False
            for pattern in patterns:
                new_name = re.sub(pattern, "", name, flags=re.IGNORECASE)
                if new_name != name:
                    name = new_name
                    changed = True

        return name

    def get_volume_files(self, archive_path):
        base_name = self.get_volume_base_name(archive_path.name)
        volume_files = []
        for item in archive_path.parent.iterdir():
            if item.is_file() and self.get_volume_base_name(item.name) == base_name:
                volume_files.append(item)

        if archive_path not in volume_files:
            volume_files.append(archive_path)

        return volume_files

    def delete_archive_files(self, archive_path):
        deleted_files = []
        failed_files = []
        for file in self.get_volume_files(archive_path):
            try:
                if file.exists():
                    file.unlink()
                    deleted_files.append(file.name)
            except Exception as exc:
                failed_files.append((file.name, str(exc)))

        if deleted_files:
            self.log.emit(f"  ✓ 已删除 {len(deleted_files)} 个文件: {', '.join(deleted_files)}")
        for name, message in failed_files:
            self.log.emit(f"  x 无法删除 {name}: {message}")

    def ensure_output_dir(self, base_name):
        """Return a writable extraction directory, even if a same-name file already exists."""
        candidate = self.folder_path / base_name

        if candidate.exists() and candidate.is_dir():
            return candidate

        if not candidate.exists():
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate

        # Same-name file exists, use a suffixed directory name to avoid collision.
        index = 1
        while True:
            alt_candidate = self.folder_path / f"{base_name}_extracted_{index}"
            if alt_candidate.exists() and alt_candidate.is_dir():
                return alt_candidate
            if not alt_candidate.exists():
                alt_candidate.mkdir(parents=True, exist_ok=False)
                return alt_candidate
            index += 1

    def run(self):
        try:
            if not self.sevenzip_path or not self.sevenzip_path.exists():
                self.error.emit(
                    "7-Zip 程序不存在。\n\n"
                    f"当前路径: {self.sevenzip_path}\n\n"
                    "请在设置中重新指定 7-Zip 路径。"
                )
                return

            archives = []
            processed_volumes = set()
            supported_formats = self.get_supported_formats()

            self.log.emit(f"✓ 支持格式: {', '.join(sorted(supported_formats))}")

            for file in self.folder_path.iterdir():
                if not self._is_running:
                    return
                if file.is_file() and any(file.name.lower().endswith(fmt) for fmt in supported_formats):
                    if self.is_main_volume(file.name, supported_formats):
                        volume_id = self.get_volume_base_name(file.name)
                        if volume_id not in processed_volumes:
                            archives.append(file)
                            processed_volumes.add(volume_id)

            if not archives:
                self.error.emit("未找到有效的压缩文件或分卷主文件")
                return

            self.total_count = len(archives)
            self.progress.emit(0, self.total_count)
            self.log.emit(f"✓ 找到 {self.total_count} 个待处理归档")

            for idx, archive in enumerate(archives, start=1):
                if not self._is_running:
                    break

                self.log.emit(f"\n[处理] {archive.name}")

                if self.extract_to_folder:
                    clean_name = self.get_clean_name(archive.name)
                    output_dir = self.ensure_output_dir(clean_name)
                    self.log.emit(f"  -> 输出目录: {output_dir.name}/")
                else:
                    output_dir = self.folder_path

                result = self.extract_archive(archive, output_dir, self.password)
                if result is True:
                    self.success_count += 1
                    self.log.emit(f"  ✓ 解压成功: {archive.name}")
                    if self.delete_after:
                        self.delete_archive_files(archive)
                elif result == "stopped":
                    self.log.emit("  x 已停止")
                    break
                else:
                    self.log.emit("  x 解压失败，已跳过")

                self.progress.emit(idx, self.total_count)
        finally:
            self.finished.emit()
