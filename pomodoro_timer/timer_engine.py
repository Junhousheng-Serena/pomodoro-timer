import threading
import time
from enum import Enum
from typing import Callable, Optional


class Phase(Enum):
    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


PHASE_LABELS = {
    Phase.WORK: "专注",
    Phase.SHORT_BREAK: "短休息",
    Phase.LONG_BREAK: "长休息",
}


class TimerState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


class PomodoroTimer:
    def __init__(
        self,
        work_duration: int = 25 * 60,
        short_break: int = 5 * 60,
        long_break: int = 15 * 60,
        long_break_interval: int = 4,
    ):
        self.work_duration = work_duration
        self.short_break = short_break
        self.long_break = long_break
        self.long_break_interval = long_break_interval

        self.state: TimerState = TimerState.IDLE
        self.phase: Phase = Phase.WORK
        self.pomodoro_count = 0
        self.remaining: float = float(work_duration)
        self._elapsed_paused: float = 0.0
        self._last_tick: Optional[float] = None
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()

        self.on_time_update: Optional[Callable[[int], None]] = None
        self.on_phase_change: Optional[Callable[[Phase], None]] = None
        self.on_state_change: Optional[Callable[[TimerState], None]] = None
        self.on_complete: Optional[Callable[[Phase], None]] = None
        self.on_pomodoro_complete: Optional[Callable[[int], None]] = None

    def _get_duration(self) -> int:
        if self.phase == Phase.WORK:
            return self.work_duration
        elif self.phase == Phase.SHORT_BREAK:
            return self.short_break
        else:
            return self.long_break

    def set_durations(
        self,
        work: Optional[int] = None,
        short: Optional[int] = None,
        long: Optional[int] = None,
        interval: Optional[int] = None,
    ) -> None:
        with self._lock:
            if work is not None:
                self.work_duration = work
            if short is not None:
                self.short_break = short
            if long is not None:
                self.long_break = long
            if interval is not None:
                self.long_break_interval = interval
            if self.state == TimerState.IDLE:
                self.remaining = float(self._get_duration())

    def start(self) -> None:
        with self._lock:
            if self.state == TimerState.RUNNING:
                return
            if self.state == TimerState.IDLE:
                self.remaining = float(self._get_duration())
                self.pomodoro_count = 0
            self.state = TimerState.RUNNING
            self._last_tick = time.time()
        self._notify_state()
        self._tick()

    def pause(self) -> None:
        with self._lock:
            if self.state != TimerState.RUNNING:
                return
            self.state = TimerState.PAUSED
            if self._timer:
                self._timer.cancel()
                self._timer = None
        self._notify_state()

    def resume(self) -> None:
        with self._lock:
            if self.state != TimerState.PAUSED:
                return
            self.state = TimerState.RUNNING
            self._last_tick = time.time()
        self._notify_state()
        self._tick()

    def reset(self) -> None:
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self.state = TimerState.IDLE
            self.phase = Phase.WORK
            self.pomodoro_count = 0
            self.remaining = float(self.work_duration)
            self._elapsed_paused = 0.0
            self._last_tick = None
        self._notify_state()
        self._notify_phase()
        self._notify_time()

    def skip_break(self) -> None:
        with self._lock:
            if self.phase == Phase.WORK:
                return
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self.state = TimerState.IDLE
            self.phase = Phase.WORK
            self.pomodoro_count = 0
            self.remaining = float(self.work_duration)
            self._elapsed_paused = 0.0
            self._last_tick = None
        self._notify_state()
        self._notify_phase()
        self._notify_time()

    def _tick(self) -> None:
        with self._lock:
            if self.state != TimerState.RUNNING:
                return
            now = time.time()
            if self._last_tick is not None:
                self.remaining -= now - self._last_tick
            self._last_tick = now

            if self.remaining <= 0:
                self.remaining = 0
                self._notify_time()
                self._handle_phase_complete()
                return

            self._notify_time()
            self._timer = threading.Timer(0.5, self._tick)
            self._timer.daemon = True
            self._timer.start()

    def _handle_phase_complete(self) -> None:
        self.state = TimerState.IDLE
        self._last_tick = None

        if self.phase == Phase.WORK:
            self.pomodoro_count += 1
            if self.on_pomodoro_complete:
                self.on_pomodoro_complete(self.pomodoro_count)
            if (
                self.pomodoro_count % self.long_break_interval == 0
            ):
                self.phase = Phase.LONG_BREAK
            else:
                self.phase = Phase.SHORT_BREAK
            self.remaining = float(self._get_duration())
            self._notify_phase()
            self._notify_state()
        else:
            self.phase = Phase.WORK
            self.remaining = float(self.work_duration)
            self._notify_phase()
            self._notify_state()

        self._notify_time()
        if self.on_complete:
            self.on_complete(self.phase)

    def _notify_time(self) -> None:
        if self.on_time_update:
            self.on_time_update(int(self.remaining))

    def _notify_phase(self) -> None:
        if self.on_phase_change:
            self.on_phase_change(self.phase)

    def _notify_state(self) -> None:
        if self.on_state_change:
            self.on_state_change(self.state)
