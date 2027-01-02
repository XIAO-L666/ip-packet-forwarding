"""会话：冻结配置、逐事件/逐跳推进、快照查看与历史定位。"""

from __future__ import annotations

from typing import List, Optional
from copy import deepcopy

from models import Topology
from .scheduler import Scheduler


class Session:
    def __init__(self, topology: Topology, task: dict, protocol=None) -> None:
        self.topology = topology
        self.task = deepcopy(task)
        self.scheduler = Scheduler(topology, protocol)
        self.status = "ready"
        self.cursor = 0
        self._result: Optional[dict] = None

    @property
    def editable(self) -> bool:
        return self.status == "ready"

    def _ensure(self) -> dict:
        if self._result is None:
            self._result = self.scheduler.run(self.task)
        return self._result

    def start(self) -> dict:
        if self.status != "ready":
            raise RuntimeError(f"当前状态为 {self.status}，该操作要求 ready")
        self._ensure()
        self.status = "running"
        return self.state()

    def pause(self) -> dict:
        if self.status != "running":
            raise RuntimeError(f"当前状态为 {self.status}，该操作要求 running")
        self.status = "paused"
        return self.state()

    def resume(self) -> dict:
        if self.status != "paused":
            raise RuntimeError(f"当前状态为 {self.status}，该操作要求 paused")
        self.status = "running"
        return self.state()

    def stop(self) -> dict:
        if self.status in ("running", "paused"):
            self.status = "stopped"
        return self.state()

    def reset(self) -> dict:
        self.status = "ready"
        self.cursor = 0
        self._result = None
        self.scheduler.events, self.scheduler.snapshots = [], []
        return self.state()

    def step(self, mode: str = "event") -> dict:
        result = self._ensure()
        events = result["events"]
        if self.cursor >= len(events):
            if self.status != "stopped":
                self.status = "finished"
            return {"done": True, "event": None, "state": self.state()}
        if mode == "hop":
            device = result["snapshots"][self.cursor]["device_id"]
            self.cursor += 1
            while self.cursor < len(events) and result["snapshots"][self.cursor]["device_id"] == device:
                self.cursor += 1
        else:
            self.cursor += 1
        if self.cursor >= len(events) and self.status != "stopped":
            self.status = "finished"
        return {"done": self.cursor >= len(events),
                "event": events[self.cursor - 1], "state": self.state()}

    def seek(self, seq: int) -> dict:
        limit = len(self._ensure()["events"])
        if not 0 <= seq <= limit:
            raise ValueError(f"seq 应在 0~{limit} 之间，收到 {seq}")
        self.cursor = seq
        return self.state()

    def run_until(self, device: Optional[str] = None, event: Optional[str] = None,
                  max_steps: Optional[int] = None) -> dict:
        result = self._ensure()
        limit = max_steps or len(result["events"])
        steps = 0
        while self.cursor < len(result["events"]) and steps < limit:
            self.step("event")
            steps += 1
            current = result["events"][self.cursor - 1]
            if (device and current.get("device_id") == device) or (event and current.get("type") == event):
                self.status = "paused"
                break
        return {"cursor": self.cursor, "state": self.state(),
                "last": result["events"][self.cursor - 1] if self.cursor else None}

    def state(self) -> dict:
        result = self._ensure()
        if self.cursor == 0:
            return {"seq": 0, "device_id": self.task.get("src", ""), "ttl": self.task.get("ttl", 64),
                    "path": [], "type": "INIT", "status": self.status, "total": len(result["events"])}
        snapshot = dict(result["snapshots"][self.cursor - 1])
        snapshot.update({"status": self.status, "total": len(result["events"])})
        return snapshot

    def events(self, after: int = 0) -> List[dict]:
        return self._ensure()["events"][after:]

    def result(self) -> dict:
        result = self._ensure()
        return {**({"packets": result["packets"]} if "packets" in result else {}),
                "ok": result["ok"], "reason": result["reason"], "path": result["path"],
                "ttl_left": result["ttl_left"], "events": result["events"],
                "total": len(result["events"])}
