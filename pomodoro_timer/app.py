import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
import winsound
from typing import Optional

from timer_engine import PHASE_LABELS, Phase, PomodoroTimer, TimerState
from task_manager import TaskManager
from data_manager import load_data, save_data, add_pomodoro, get_today_key


FONT_DIGITAL = ("Consolas", 72, "bold")
FONT_PHASE = ("Microsoft YaHei", 18, "bold")
FONT_LABEL = ("Microsoft YaHei", 12)
FONT_BUTTON = ("Microsoft YaHei", 11)
FONT_TASK = ("Microsoft YaHei", 10)

COLOR_WORK = "#e74c3c"
COLOR_BREAK = "#27ae60"
COLOR_BG = "#f5f5f5"
COLOR_CARD = "#ffffff"


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, settings: dict, on_save):
        super().__init__(parent)
        self.title("设置")
        self.geometry("350x300")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.settings = settings.copy()
        self.on_save = on_save
        self.result: Optional[dict] = None

        pad = 15
        row = 0

        tk.Label(self, text="专注时长（分钟）：", font=FONT_LABEL).grid(
            row=row, column=0, sticky="w", padx=pad, pady=(pad, 2)
        )
        self.work_var = tk.IntVar(value=settings["work_duration"] // 60)
        tk.Spinbox(
            self, from_=1, to=120, textvariable=self.work_var, width=8, font=FONT_LABEL
        ).grid(row=row, column=1, padx=pad, pady=(pad, 2))
        row += 1

        tk.Label(self, text="短休息时长（分钟）：", font=FONT_LABEL).grid(
            row=row, column=0, sticky="w", padx=pad, pady=2
        )
        self.short_var = tk.IntVar(value=settings["short_break"] // 60)
        tk.Spinbox(
            self, from_=1, to=60, textvariable=self.short_var, width=8, font=FONT_LABEL
        ).grid(row=row, column=1, padx=pad, pady=2)
        row += 1

        tk.Label(self, text="长休息时长（分钟）：", font=FONT_LABEL).grid(
            row=row, column=0, sticky="w", padx=pad, pady=2
        )
        self.long_var = tk.IntVar(value=settings["long_break"] // 60)
        tk.Spinbox(
            self, from_=1, to=60, textvariable=self.long_var, width=8, font=FONT_LABEL
        ).grid(row=row, column=1, padx=pad, pady=2)
        row += 1

        tk.Label(self, text="长休息间隔（番茄数）：", font=FONT_LABEL).grid(
            row=row, column=0, sticky="w", padx=pad, pady=2
        )
        self.interval_var = tk.IntVar(value=settings["long_break_interval"])
        tk.Spinbox(
            self, from_=2, to=10, textvariable=self.interval_var, width=8, font=FONT_LABEL
        ).grid(row=row, column=1, padx=pad, pady=2)
        row += 1

        tk.Label(self, text="每日目标（番茄数）：", font=FONT_LABEL).grid(
            row=row, column=0, sticky="w", padx=pad, pady=2
        )
        self.goal_var = tk.IntVar(value=settings.get("daily_goal", 8))
        tk.Spinbox(
            self, from_=1, to=48, textvariable=self.goal_var, width=8, font=FONT_LABEL
        ).grid(row=row, column=1, padx=pad, pady=2)
        row += 1

        btn_frame = tk.Frame(self)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(pad, pad))
        tk.Button(
            btn_frame, text="保存", command=self._save, width=10, font=FONT_BUTTON
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(
            btn_frame, text="取消", command=self.destroy, width=10, font=FONT_BUTTON
        ).pack(side=tk.LEFT, padx=5)

    def _save(self):
        self.result = {
            "work_duration": self.work_var.get() * 60,
            "short_break": self.short_var.get() * 60,
            "long_break": self.long_var.get() * 60,
            "long_break_interval": self.interval_var.get(),
            "daily_goal": self.goal_var.get(),
        }
        self.on_save(self.result)
        self.destroy()


class PomodoroApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("番茄钟")
        self.geometry("700x500")
        self.minsize(600, 400)

        self.data = load_data()
        settings = self.data["settings"]

        self.timer = PomodoroTimer(
            work_duration=settings["work_duration"],
            short_break=settings["short_break"],
            long_break=settings["long_break"],
            long_break_interval=settings["long_break_interval"],
        )
        self.task_manager = TaskManager(self.data.get("tasks", []))

        self._setup_callbacks()
        self._build_ui()
        self._update_ui()
        self._refresh_tasks()
        self._refresh_stats()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_callbacks(self):
        self.timer.on_time_update = self._on_time_update
        self.timer.on_phase_change = self._on_phase_change
        self.timer.on_state_change = self._on_state_change
        self.timer.on_complete = self._on_timer_complete
        self.timer.on_pomodoro_complete = self._on_pomodoro_complete
        self.task_manager.set_on_change(self._on_tasks_changed)

    def _build_ui(self):
        self.configure(bg=COLOR_BG)

        # Menu
        menubar = tk.Menu(self)
        menu_settings = tk.Menu(menubar, tearoff=0)
        menu_settings.add_command(label="设置", command=self._open_settings)
        menu_settings.add_separator()
        menu_settings.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="菜单", menu=menu_settings)
        self.config(menu=menubar)

        # Main paned window
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- Left panel: Timer ---
        self.left_frame = tk.Frame(paned, bg=COLOR_CARD, relief=tk.FLAT, bd=0)
        paned.add(self.left_frame, weight=2)

        self.phase_label = tk.Label(
            self.left_frame,
            text="专注",
            font=FONT_PHASE,
            fg=COLOR_WORK,
            bg=COLOR_CARD,
        )
        self.phase_label.pack(pady=(40, 5))

        self.time_label = tk.Label(
            self.left_frame,
            text="25:00",
            font=FONT_DIGITAL,
            fg="#2c3e50",
            bg=COLOR_CARD,
        )
        self.time_label.pack(pady=(0, 5))

        self.progress_label = tk.Label(
            self.left_frame,
            text="第 0 个番茄",
            font=FONT_LABEL,
            fg="#7f8c8d",
            bg=COLOR_CARD,
        )
        self.progress_label.pack(pady=(0, 15))

        # Buttons
        btn_frame = tk.Frame(self.left_frame, bg=COLOR_CARD)
        btn_frame.pack(pady=(0, 10))

        self.btn_start = tk.Button(
            btn_frame,
            text="开始",
            font=FONT_BUTTON,
            width=8,
            command=self._on_start_click,
            bg="#3498db",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
        )
        self.btn_start.pack(side=tk.LEFT, padx=4)

        self.btn_pause = tk.Button(
            btn_frame,
            text="暂停",
            font=FONT_BUTTON,
            width=8,
            command=self._on_pause_click,
            bg="#f39c12",
            fg="white",
            relief=tk.FLAT,
            state=tk.DISABLED,
            cursor="hand2",
        )
        self.btn_pause.pack(side=tk.LEFT, padx=4)

        self.btn_reset = tk.Button(
            btn_frame,
            text="重置",
            font=FONT_BUTTON,
            width=8,
            command=self._on_reset_click,
            bg="#95a5a6",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
        )
        self.btn_reset.pack(side=tk.LEFT, padx=4)

        self.btn_skip = tk.Button(
            btn_frame,
            text="跳过休息",
            font=FONT_BUTTON,
            command=self._on_skip_click,
            bg="#e74c3c",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
        )

        # --- Right panel: Tasks + Stats ---
        right_frame = tk.Frame(paned, bg=COLOR_CARD, relief=tk.FLAT, bd=0)
        paned.add(right_frame, weight=1)

        # Stats
        stats_frame = tk.Frame(right_frame, bg=COLOR_CARD)
        stats_frame.pack(fill=tk.X, padx=10, pady=(15, 5))

        self.stats_label = tk.Label(
            stats_frame,
            text="今日完成: 0 个番茄",
            font=FONT_LABEL,
            fg="#2c3e50",
            bg=COLOR_CARD,
        )
        self.stats_label.pack()

        self.goal_label = tk.Label(
            stats_frame,
            text="目标: 8 个番茄",
            font=("Microsoft YaHei", 10),
            fg="#7f8c8d",
            bg=COLOR_CARD,
        )
        self.goal_label.pack()

        # Separator
        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(
            fill=tk.X, padx=10, pady=10
        )

        # Task input
        task_input_frame = tk.Frame(right_frame, bg=COLOR_CARD)
        task_input_frame.pack(fill=tk.X, padx=10, pady=(0, 5))

        self.task_entry = tk.Entry(
            task_input_frame, font=FONT_TASK, relief=tk.SOLID, bd=1
        )
        self.task_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        self.task_entry.bind("<Return>", lambda e: self._add_task())
        self.task_entry.bind("<KP_Enter>", lambda e: self._add_task())

        btn_add = tk.Button(
            task_input_frame,
            text="添加",
            font=FONT_BUTTON,
            command=self._add_task,
            bg="#2ecc71",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
        )
        btn_add.pack(side=tk.LEFT, padx=(5, 0))

        # Task list
        task_list_frame = tk.Frame(right_frame, bg=COLOR_CARD)
        task_list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 15))

        self.task_listbox = tk.Listbox(
            task_list_frame,
            font=FONT_TASK,
            relief=tk.SOLID,
            bd=1,
            selectmode=tk.SINGLE,
            activestyle="none",
            height=12,
        )
        self.task_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(task_list_frame, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.task_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.task_listbox.yview)

        self.task_listbox.bind("<ButtonRelease-1>", self._on_task_click)
        self.task_listbox.bind("<Delete>", lambda e: self._delete_selected_task())
        # Right click / context menu for delete
        self.task_listbox.bind("<Button-3>", self._on_task_right_click)

        # Delete task button
        tk.Button(
            right_frame,
            text="删除选中任务",
            font=("Microsoft YaHei", 9),
            command=self._delete_selected_task,
            bg="#e74c3c",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
        ).pack(padx=10, pady=(0, 15))

    def _on_start_click(self):
        if self.timer.state == TimerState.IDLE:
            self.timer.start()
        elif self.timer.state == TimerState.PAUSED:
            self.timer.resume()

    def _on_pause_click(self):
        self.timer.pause()

    def _on_reset_click(self):
        self.timer.reset()

    def _on_skip_click(self):
        self.timer.skip_break()

    def _on_time_update(self, remaining: int):
        self.after(0, lambda: self._update_time_display(remaining))

    def _update_time_display(self, remaining: int):
        mm, ss = divmod(remaining, 60)
        self.time_label.config(text=f"{mm:02d}:{ss:02d}")

    def _on_phase_change(self, phase: Phase):
        self.after(0, lambda: self._update_phase_display(phase))

    def _update_phase_display(self, phase: Phase):
        label = PHASE_LABELS[phase]
        color = COLOR_WORK if phase == Phase.WORK else COLOR_BREAK
        self.phase_label.config(text=label, fg=color)
        self._update_progress()

    def _on_state_change(self, state: TimerState):
        self.after(0, lambda: self._update_buttons(state))

    def _update_buttons(self, state: TimerState):
        if state == TimerState.IDLE:
            self.btn_start.config(text="开始", state=tk.NORMAL, bg="#3498db")
            self.btn_pause.config(state=tk.DISABLED)
            self.btn_skip.pack_forget()
        elif state == TimerState.RUNNING:
            self.btn_start.config(text="继续", state=tk.DISABLED, bg="#3498db")
            self.btn_pause.config(state=tk.NORMAL)
            if self.timer.phase != Phase.WORK:
                self.btn_skip.pack(side=tk.LEFT, padx=4, before=self.btn_reset)
            else:
                self.btn_skip.pack_forget()
        elif state == TimerState.PAUSED:
            self.btn_start.config(text="继续", state=tk.NORMAL, bg="#2ecc71")
            self.btn_pause.config(state=tk.DISABLED)

    def _on_timer_complete(self, phase: Phase):
        self.after(0, lambda: self._handle_complete(phase))

    def _handle_complete(self, phase: Phase):
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        if phase == Phase.WORK:
            messagebox.showinfo("番茄钟", "专注时间结束！开始休息吧！")
            self._refresh_stats()
        else:
            messagebox.showinfo("番茄钟", "休息结束！开始新的专注！")
        self._update_ui()

    def _on_pomodoro_complete(self, count: int):
        self.data["stats"] = add_pomodoro(self.data["stats"])
        self._save_data()

    def _on_tasks_changed(self):
        self.after(0, self._refresh_tasks)

    def _refresh_tasks(self):
        self.task_listbox.delete(0, tk.END)
        for task in self.task_manager.get_tasks():
            prefix = "✓ " if task.completed else "  "
            display = f"{prefix}{task.text}"
            self.task_listbox.insert(tk.END, display)
            if task.completed:
                self.task_listbox.itemconfig(
                    tk.END, fg="#95a5a6", selectforeground="#95a5a6"
                )

    def _refresh_stats(self):
        today_key = get_today_key()
        day_data = self.data["stats"].get(today_key, {})
        count = day_data.get("pomodoros", 0)
        goal = self.data["settings"].get("daily_goal", 8)
        self.stats_label.config(text=f"今日完成: {count} 个番茄")
        self.goal_label.config(
            text=f"目标: {goal} 个番茄  {'已完成!' if count >= goal else ''}"
        )

    def _update_progress(self):
        if self.timer.phase == Phase.WORK:
            total = self.timer.pomodoro_count + 1
            self.progress_label.config(text=f"第 {total} 个番茄")
        else:
            self.progress_label.config(text="休息时间")

    def _update_ui(self):
        self._update_time_display(int(self.timer.remaining))
        self._update_phase_display(self.timer.phase)
        self._update_buttons(self.timer.state)
        self._update_progress()
        self._refresh_stats()

    def _add_task(self):
        text = self.task_entry.get().strip()
        if not text:
            return
        self.task_manager.add_task(text)
        self.task_entry.delete(0, tk.END)
        self._save_data()

    def _on_task_click(self, event):
        selection = self.task_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        tasks = self.task_manager.get_tasks()
        if 0 <= index < len(tasks):
            self.task_manager.toggle_task(tasks[index].id)
            self._save_data()

    def _on_task_right_click(self, event):
        index = self.task_listbox.nearest(event.y)
        self.task_listbox.selection_clear(0, tk.END)
        self.task_listbox.selection_set(index)
        self._delete_selected_task()

    def _delete_selected_task(self):
        selection = self.task_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        tasks = self.task_manager.get_tasks()
        if 0 <= index < len(tasks):
            self.task_manager.delete_task(tasks[index].id)
            self._save_data()

    def _open_settings(self):
        def on_save(new_settings):
            self.data["settings"].update(new_settings)
            self.timer.set_durations(
                work=new_settings["work_duration"],
                short=new_settings["short_break"],
                long=new_settings["long_break"],
                interval=new_settings["long_break_interval"],
            )
            self._save_data()
            self._refresh_stats()
            self._update_ui()

        SettingsDialog(self, self.data["settings"], on_save)

    def _show_about(self):
        messagebox.showinfo("关于", "番茄钟 v1.0\n\n专注25分钟，提高工作效率！")

    def _save_data(self):
        self.data["tasks"] = self.task_manager.to_dict_list()
        save_data(self.data)

    def _on_close(self):
        if self.timer.state == TimerState.RUNNING:
            self.timer.pause()
        self._save_data()
        self.destroy()
