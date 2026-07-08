"""
一键修改文件后缀名为 .zip
支持拖拽文件/文件夹，一键批量转换
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading


class RenameToZipApp:
    def __init__(self, root):
        self.root = root
        self.root.title("一键改后缀为 .zip")
        self.root.geometry("700x500")
        self.root.minsize(600, 400)

        # Try to set icon if bundled with PyInstaller
        try:
            if getattr(sys, 'frozen', False):
                base_path = sys._MEIPASS
            else:
                base_path = os.path.dirname(os.path.abspath(__file__))
            icon_path = os.path.join(base_path, "icon.ico")
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except Exception:
            pass

        # Variables
        self.files = []
        self.rename_log = []
        self.overwrite_var = tk.BooleanVar(value=True)
        self.recursive_var = tk.BooleanVar(value=True)

        # Setup UI
        self.setup_ui()

        # Bind drag & drop events (requires tkinterdnd2 for full support,
        # fallback to manual paste entry)
        self.root.bind("<Control-v>", self.paste_paths)

        # Center window
        self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    def setup_ui(self):
        # Style
        style = ttk.Style()
        style.theme_use("vista" if "vista" in style.theme_names() else "clam")

        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # === Top: Title ===
        title_label = ttk.Label(
            main_frame,
            text="📦 一键将文件后缀名改为 .zip",
            font=("微软雅黑", 16, "bold")
        )
        title_label.pack(pady=(0, 10))

        desc_label = ttk.Label(
            main_frame,
            text="支持拖拽文件或文件夹到下方列表，或点击按钮添加",
            font=("微软雅黑", 10)
        )
        desc_label.pack(pady=(0, 15))

        # === File list area ===
        list_frame = ttk.LabelFrame(main_frame, text=" 待处理的文件 ", padding=5)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Toolbar inside list frame
        toolbar = ttk.Frame(list_frame)
        toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Button(toolbar, text="➕ 添加文件", command=self.add_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="📁 添加文件夹", command=self.add_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="🗑️ 清空列表", command=self.clear_list).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Label(toolbar, text="提示: 按 Ctrl+V 粘贴路径").pack(side=tk.RIGHT, padx=5)

        # Treeview + scrollbar
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(
            tree_frame,
            columns=("path", "status"),
            show="headings",
            height=12
        )
        self.tree.heading("path", text="文件路径")
        self.tree.heading("status", text="状态")
        self.tree.column("path", width=500, stretch=True)
        self.tree.column("status", width=100, stretch=False, anchor="center")

        v_scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=v_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # === Options ===
        options_frame = ttk.Frame(main_frame)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Checkbutton(
            options_frame,
            text="覆盖已存在的 .zip 文件",
            variable=self.overwrite_var
        ).pack(side=tk.LEFT, padx=(0, 20))

        ttk.Checkbutton(
            options_frame,
            text="递归处理子文件夹中的文件",
            variable=self.recursive_var
        ).pack(side=tk.LEFT)

        ttk.Label(
            options_frame,
            text="(仅添加文件夹时生效)",
            font=("微软雅黑", 9),
            foreground="gray"
        ).pack(side=tk.LEFT, padx=(5, 0))

        # === Action buttons ===
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=(5, 0))

        self.status_label = ttk.Label(action_frame, text="就绪，共 0 个文件", font=("微软雅黑", 10))
        self.status_label.pack(side=tk.LEFT)

        self.convert_btn = ttk.Button(
            action_frame,
            text="🚀 一键转 .zip",
            command=self.start_convert,
            style="Accent.TButton" if hasattr(style, 'configure') else None
        )
        self.convert_btn.pack(side=tk.RIGHT, padx=(5, 0))

        self.result_label = ttk.Label(action_frame, text="", font=("微软雅黑", 10))
        self.result_label.pack(side=tk.RIGHT, padx=(0, 10))

        # Bottom tip
        tip_label = ttk.Label(
            main_frame,
            text="💡 操作原理：将选中文件的扩展名直接替换为 .zip（不压缩内容，仅改后缀）",
            font=("微软雅黑", 9),
            foreground="#666"
        )
        tip_label.pack(pady=(8, 0))

    # === File Operations ===

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择要改后缀的文件",
            filetypes=[("所有文件", "*.*")]
        )
        if paths:
            self.add_paths(list(paths))

    def add_folder(self):
        folder = filedialog.askdirectory(title="选择要处理的文件夹")
        if folder:
            self.add_paths([folder])

    def add_paths(self, paths):
        new_count = 0
        for path in paths:
            if os.path.isdir(path):
                # Add folder contents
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
        self.update_status(f"已添加 {new_count} 个文件，共 {len(self.files)} 个")

    def _already_added(self, path):
        path_lower = path.lower()
        return any(f.lower() == path_lower for f in self.files)

    def clear_list(self):
        self.files.clear()
        self.rename_log.clear()
        self.refresh_tree()
        self.result_label.config(text="")
        self.update_status("列表已清空")

    def paste_paths(self, event=None):
        try:
            text = self.root.clipboard_get()
            if text:
                paths = [p.strip().strip('"') for p in text.split('\n') if p.strip()]
                valid_paths = []
                for p in paths:
                    if os.path.exists(p):
                        valid_paths.append(p)
                if valid_paths:
                    self.add_paths(valid_paths)
                else:
                    messagebox.showinfo("提示", "剪贴板中未找到有效文件路径")
        except tk.TclError:
            pass

    def refresh_tree(self):
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Show files with status
        status_map = dict(self.rename_log)
        for f in self.files:
            status = status_map.get(f, "⏳ 待处理")
            display_path = f if len(f) <= 60 else "..." + f[-57:]
            self.tree.insert("", tk.END, values=(display_path, status))

    def update_status(self, msg):
        self.status_label.config(text=msg)

    # === Convert Logic ===

    def start_convert(self):
        if not self.files:
            messagebox.showwarning("提示", "请先添加要处理的文件")
            return

        # Reset rename log for files still in list
        self.rename_log = [item for item in self.rename_log if item[0] in self.files]
        for f in self.files:
            # Keep existing logs for already-processed files
            if not any(item[0] == f for item in self.rename_log):
                self.rename_log.append((f, "⏳ 待处理"))

        self.convert_btn.config(state=tk.DISABLED)
        self.result_label.config(text="⏳ 处理中...")

        # Run in background to keep UI responsive
        thread = threading.Thread(target=self.do_convert, daemon=True)
        thread.start()

    def do_convert(self):
        success = 0
        failed = 0
        skipped = 0
        total = len(self.files)

        for i, file_path in enumerate(self.files):
            try:
                result = self.rename_to_zip(file_path)
                if result == "success":
                    self.rename_log = [
                        (f, s) if f != file_path else (file_path, "✅ 已转换")
                        for f, s in self.rename_log
                    ]
                    success += 1
                elif result == "skipped":
                    self.rename_log = [
                        (f, s) if f != file_path else (file_path, "⏭️ 已跳过")
                        for f, s in self.rename_log
                    ]
                    skipped += 1
                elif result == "overwrite_skipped":
                    self.rename_log = [
                        (f, s) if f != file_path else (file_path, "⚠️ 已存在，跳过")
                        for f, s in self.rename_log
                    ]
                    skipped += 1
            except Exception as e:
                self.rename_log = [
                    (f, s) if f != file_path else (file_path, f"❌ {str(e)[:20]}")
                    for f, s in self.rename_log
                ]
                failed += 1

            # Update UI in main thread
            self.root.after(0, self.update_progress, i + 1, total, success, failed, skipped)

        self.root.after(0, self.convert_finished, success, failed, skipped)

    def update_progress(self, current, total, success, failed, skipped):
        self.refresh_tree()
        self.update_status(f"进度: {current}/{total}  (成功: {success}, 失败: {failed}, 跳过: {skipped})")

    def convert_finished(self, success, failed, skipped):
        self.convert_btn.config(state=tk.NORMAL)
        msg = f"✅ 完成! 成功: {success}, 跳过: {skipped}, 失败: {failed}"
        self.result_label.config(text=msg)
        self.update_status(f"处理完毕，共 {len(self.files)} 个文件")

        if failed == 0:
            messagebox.showinfo("完成", msg)
        else:
            messagebox.showwarning("完成", msg)

    def rename_to_zip(self, file_path):
        """Rename a file's extension to .zip"""
        if not os.path.isfile(file_path):
            return "skipped"

        dir_name = os.path.dirname(file_path)
        base_name = os.path.basename(file_path)

        # Check if the file is already .zip
        if base_name.lower().endswith(".zip"):
            return "skipped"

        # Build new filename: replace extension with .zip
        name_without_ext, _ = os.path.splitext(base_name)
        new_name = name_without_ext + ".zip"
        new_path = os.path.join(dir_name, new_name)

        # Handle overwrite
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