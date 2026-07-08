"""
一键修改文件后缀名为 .zip — 极简圆润风格
支持拖拽文件/文件夹，一键批量转换
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading

# ── 颜色方案 ──────────────────────────────────────────────
C_BG       = "#F5F5F7"       # 背景
C_CARD     = "#FFFFFF"       # 卡片白
C_PRIMARY  = "#4A6CF7"       # 主色调
C_PRIMARY2 = "#3B5DE7"       # 主色 hover
C_SUCCESS  = "#22C55E"       # 成功
C_WARN     = "#F59E0B"       # 警告
C_TEXT     = "#1D1D1F"       # 主文字
C_TEXT2    = "#86868B"       # 辅助文字
C_BORDER   = "#E5E5EA"       # 边框
C_HOVER    = "#F0F0F5"       # 悬停背景


class RenameToZipApp:
    def __init__(self, root):
        self.root = root
        self.root.title("改后缀为 .zip")
        self.root.geometry("680x520")
        self.root.minsize(600, 460)
        self.root.configure(bg=C_BG)

        # Variables
        self.files = []
        self.rename_log = {}
        self.overwrite_var = tk.BooleanVar(value=True)
        self.recursive_var = tk.BooleanVar(value=True)

        self.setup_ui()
        self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw-w)//2}+{(sh-h)//2}")

    # ── 自定义圆角按钮 ──────────────────────────────────

    def _make_btn(self, parent, text, cmd, fg="white", bg=C_PRIMARY,
                  width=None, height=36, font_size=13, bold=False):
        """创建圆角风格的按钮"""
        btn = tk.Button(
            parent, text=text, command=cmd,
            font=("Segoe UI", font_size, "bold" if bold else "normal"),
            bg=bg, fg=fg,
            relief="flat", bd=0,
            padx=20, pady=0,
            width=width,
            height=0,  # tkinter ignores, we use ipady
            highlightthickness=0,
            activebackground=self._darken(bg),
            activeforeground=fg,
            cursor="hand2"
        )
        btn.bind("<Enter>", lambda e: btn.configure(bg=self._darken(bg)))
        btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
        return btn

    def _darken(self, color):
        """简单加深颜色"""
        try:
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = max(0, r - 25)
            g = max(0, g - 25)
            b = max(0, b - 25)
            return f"#{r:02x}{g:02x}{b:02x}"
        except:
            return color

    def _lighten(self, color, amount=15):
        try:
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = min(255, r + amount)
            g = min(255, g + amount)
            b = min(255, b + amount)
            return f"#{r:02x}{g:02x}{b:02x}"
        except:
            return color

    # ── 主界面 ──────────────────────────────────────────

    def setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg=C_BG)
        header.pack(fill=tk.X, padx=30, pady=(28, 6))

        tk.Label(
            header, text="📦",
            font=("Segoe UI", 28), bg=C_BG, fg=C_PRIMARY
        ).pack(side=tk.LEFT, padx=(0, 12))

        tk.Label(
            header, text="改后缀为 .zip",
            font=("Segoe UI", 20, "bold"), bg=C_BG, fg=C_TEXT
        ).pack(side=tk.LEFT)

        tk.Label(
            header, text="一键批量转换",
            font=("Segoe UI", 12), bg=C_BG, fg=C_TEXT2
        ).pack(side=tk.LEFT, padx=(12, 0), pady=(6, 0))

        # Main card
        card = tk.Frame(self.root, bg=C_CARD, highlightbackground=C_BORDER,
                        highlightthickness=1, bd=0)
        card.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        # ── Drop zone / file list ──
        list_area = tk.Frame(card, bg=C_CARD)
        list_area.pack(fill=tk.BOTH, expand=True, padx=20, pady=(20, 0))

        # Toolbar
        toolbar = tk.Frame(list_area, bg=C_CARD)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        self._make_btn(toolbar, "＋ 添加文件", self.add_files,
                       bg=C_PRIMARY, font_size=11).pack(side=tk.LEFT, padx=(0, 8))
        self._make_btn(toolbar, "📁 添加文件夹", self.add_folder,
                       bg="#6B7280", font_size=11).pack(side=tk.LEFT, padx=(0, 8))
        self._make_btn(toolbar, "✕ 清空", self.clear_list,
                       bg="#EF4444", font_size=11).pack(side=tk.LEFT)

        tk.Label(
            toolbar, text="Ctrl + V 粘贴路径",
            font=("Segoe UI", 10), bg=C_CARD, fg=C_TEXT2
        ).pack(side=tk.RIGHT)

        # Listbox with scrollbar
        list_bg = tk.Frame(list_area, bg=C_CARD)
        list_bg.pack(fill=tk.BOTH, expand=True)

        # Custom styled listbox
        row_frame = tk.Frame(list_bg, bg=C_CARD)
        row_frame.pack(fill=tk.BOTH, expand=True)

        # Header row
        hdr = tk.Frame(row_frame, bg=C_HOVER, height=32)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        tk.Label(hdr, text="文件路径", font=("Segoe UI", 10, "bold"),
                 bg=C_HOVER, fg=C_TEXT2, anchor="w").pack(side=tk.LEFT, padx=12, fill=tk.X, expand=True)
        tk.Label(hdr, text="状态", font=("Segoe UI", 10, "bold"),
                 bg=C_HOVER, fg=C_TEXT2, anchor="center", width=10).pack(side=tk.RIGHT, padx=12)

        # Scrollable list area
        canvas = tk.Canvas(row_frame, bg=C_CARD, highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(row_frame, orient="vertical", command=canvas.yview)
        self.list_container = tk.Frame(canvas, bg=C_CARD)

        self.list_container.bind("<Configure>",
                                 lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.list_container, anchor="nw", tags="frame")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas = canvas

        # Bind mousewheel
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel, add="+")

        # ── Options ──
        opt_frame = tk.Frame(card, bg=C_CARD)
        opt_frame.pack(fill=tk.X, padx=20, pady=(12, 0))

        sep = tk.Frame(opt_frame, bg=C_BORDER, height=1)
        sep.pack(fill=tk.X, pady=(0, 12))

        row1 = tk.Frame(opt_frame, bg=C_CARD)
        row1.pack(fill=tk.X)

        self._make_chk(row1, "覆盖已存在的 .zip 文件", self.overwrite_var).pack(side=tk.LEFT, padx=(0, 24))
        self._make_chk(row1, "递归处理子文件夹", self.recursive_var).pack(side=tk.LEFT)

        tk.Label(
            row1, text="（添加文件夹时生效）",
            font=("Segoe UI", 10), bg=C_CARD, fg=C_TEXT2
        ).pack(side=tk.LEFT, padx=(6, 0))

        # ── Footer ──
        footer = tk.Frame(card, bg=C_CARD)
        footer.pack(fill=tk.X, padx=20, pady=(12, 16))

        sep2 = tk.Frame(footer, bg=C_BORDER, height=1)
        sep2.pack(fill=tk.X, pady=(0, 12))

        row2 = tk.Frame(footer, bg=C_CARD)
        row2.pack(fill=tk.X)

        self.status_label = tk.Label(
            row2, text="就绪  •  共 0 个文件",
            font=("Segoe UI", 11), bg=C_CARD, fg=C_TEXT2
        )
        self.status_label.pack(side=tk.LEFT)

        self.result_label = tk.Label(
            row2, text="", font=("Segoe UI", 11, "bold"), bg=C_CARD
        )
        self.result_label.pack(side=tk.RIGHT, padx=(0, 10))

        self.convert_btn = self._make_btn(
            row2, "开始转换", self.start_convert,
            bg=C_PRIMARY, font_size=14, bold=True, height=40
        )
        self.convert_btn.pack(side=tk.RIGHT)

        # Tip
        tip = tk.Label(
            card,
            text="操作原理：将选中文件的扩展名直接替换为 .zip（不压缩内容，仅改后缀）",
            font=("Segoe UI", 9), bg=C_CARD, fg=C_TEXT2
        )
        tip.pack(padx=20, pady=(0, 12), anchor="w")

    def _make_chk(self, parent, text, var):
        """自定义复选框"""
        cb = tk.Checkbutton(
            parent, text=text, variable=var,
            font=("Segoe UI", 11), bg=C_CARD, fg=C_TEXT,
            selectcolor=C_CARD,
            activebackground=C_CARD, activeforeground=C_TEXT,
            relief="flat", bd=0,
            highlightthickness=0,
            cursor="hand2"
        )
        return cb

    # ── 文件列表渲染 ────────────────────────────────────

    def refresh_tree(self):
        for w in self.list_container.winfo_children():
            w.destroy()

        if not self.files:
            empty = tk.Frame(self.list_container, bg=C_CARD, height=120)
            empty.pack(fill=tk.X)
            empty.pack_propagate(False)
            tk.Label(
                empty, text="拖拽文件到这里，或点击上方按钮添加",
                font=("Segoe UI", 12), bg=C_CARD, fg=C_TEXT2
            ).pack(expand=True)
            return

        for i, f in enumerate(self.files):
            bg_color = C_CARD if i % 2 == 0 else C_HOVER
            status = self.rename_log.get(f, "待处理")
            status_color = C_TEXT2
            emoji = "○"

            if status == "已转换":
                emoji, status_color = "✓", C_SUCCESS
            elif status == "跳过" or status == "已跳过":
                emoji, status_color = "−", C_WARN
            elif status.startswith("失败") or status.startswith("❌"):
                emoji, status_color = "✗", "#EF4444"

            row = tk.Frame(self.list_container, bg=bg_color, height=32)
            row.pack(fill=tk.X)
            row.pack_propagate(False)

            display_path = f if len(f) <= 65 else "..." + f[-62:]

            tk.Label(
                row, text=display_path,
                font=("Segoe UI", 10), bg=bg_color, fg=C_TEXT,
                anchor="w"
            ).pack(side=tk.LEFT, padx=12, fill=tk.X, expand=True)

            tk.Label(
                row, text=f"{emoji} {status}",
                font=("Segoe UI", 10), bg=bg_color, fg=status_color,
                anchor="center", width=12
            ).pack(side=tk.RIGHT, padx=12)

    # ── 文件操作 ────────────────────────────────────────

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择文件", filetypes=[("所有文件", "*.*")]
        )
        if paths:
            self.add_paths(list(paths))

    def add_folder(self):
        folder = filedialog.askdirectory(title="选择文件夹")
        if folder:
            self.add_paths([folder])

    def add_paths(self, paths):
        new_count = 0
        for path in paths:
            if os.path.isdir(path):
                if self.recursive_var.get():
                    for root_dir, _, files in os.walk(path):
                        for f in files:
                            full_path = os.path.join(root_dir, f)
                            if not self._already_added(full_path):
                                self.files.append(full_path)
                                new_count += 1
                else:
                    for f in os.listdir(path):
                        full_path = os.path.join(path, f)
                        if os.path.isfile(full_path) and not self._already_added(full_path):
                            self.files.append(full_path)
                            new_count += 1
            else:
                if os.path.isfile(path) and not self._already_added(path):
                    self.files.append(path)
                    new_count += 1

        self.refresh_tree()
        self.update_status(f"已添加 {new_count} 个文件  •  共 {len(self.files)} 个")

    def _already_added(self, path):
        pl = path.lower()
        return any(f.lower() == pl for f in self.files)

    def clear_list(self):
        self.files.clear()
        self.rename_log.clear()
        self.refresh_tree()
        self.result_label.config(text="")
        self.update_status("列表已清空")

    def update_status(self, msg):
        self.status_label.config(text=msg)

    # ── 转换逻辑 ────────────────────────────────────────

    def start_convert(self):
        if not self.files:
            messagebox.showwarning("提示", "请先添加要处理的文件")
            return

        self.rename_log = {f: "待处理" for f in self.files}
        self.convert_btn.config(state=tk.DISABLED)
        self.result_label.config(text="⏳ 处理中...", fg=C_PRIMARY)

        thread = threading.Thread(target=self.do_convert, daemon=True)
        thread.start()

    def do_convert(self):
        success = failed = skipped = 0
        total = len(self.files)

        for i, file_path in enumerate(self.files):
            try:
                result = self.rename_to_zip(file_path)
                if result == "success":
                    self.rename_log[file_path] = "已转换"
                    success += 1
                else:
                    self.rename_log[file_path] = "已跳过"
                    skipped += 1
            except Exception as e:
                self.rename_log[file_path] = f"失败"
                failed += 1

            self.root.after(0, self.update_progress, i + 1, total,
                            success, failed, skipped)

        self.root.after(0, self.convert_finished, success, failed, skipped)

    def update_progress(self, current, total, success, failed, skipped):
        self.refresh_tree()
        self.update_status(
            f"进度  {current}/{total}  •  ✓ {success}  − {skipped}  ✗ {failed}")

    def convert_finished(self, success, failed, skipped):
        self.convert_btn.config(state=tk.NORMAL)
        msg = f"完成！成功 {success} 个"
        if skipped:
            msg += f"，跳过 {skipped} 个"
        if failed:
            msg += f"，失败 {failed} 个"
            self.result_label.config(text=msg, fg="#EF4444")
        else:
            self.result_label.config(text=msg, fg=C_SUCCESS)
        self.update_status(f"处理完毕  •  共 {len(self.files)} 个文件")

        messagebox.showinfo("完成", msg)

    def rename_to_zip(self, file_path):
        if not os.path.isfile(file_path):
            return "skipped"

        dir_name = os.path.dirname(file_path)
        base_name = os.path.basename(file_path)

        if base_name.lower().endswith(".zip"):
            return "skipped"

        name_without_ext, _ = os.path.splitext(base_name)
        new_name = name_without_ext + ".zip"
        new_path = os.path.join(dir_name, new_name)

        if os.path.exists(new_path):
            if not self.overwrite_var.get():
                return "overwrite_skipped"
            os.remove(new_path)

        os.rename(file_path, new_path)
        return "success"


def main():
    root = tk.Tk()
    app = RenameToZipApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()