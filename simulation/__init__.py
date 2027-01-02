"""调度与会话入口：给 D 封装 HTTP，给 A 提供可回放的事件与快照。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

from engine.routing.validate import validate
from models import Topology, as_ip
from .events import DROP_EVENTS, EVENTS, title
from .scheduler import Scheduler
from .session import Session

ROOT = Path(__file__).resolve().parents[1]


def task_of(case: dict) -> dict:
    """兼容 A 岗 initial_params 与 B 内部 task 两种写法。"""
    raw = case.get("task") or case.get("initial_params") or {}
    exchange = raw.get("exchange")
    if exchange is not None:
        if not isinstance(exchange, list) or not exchange or not isinstance(exchange[0], dict):
            raise ValueError("exchange 需要非空报文列表")
        raw = exchange[0]
        if "reply_to" in raw:
            raise ValueError("首个报文不能引用尚未交付的请求")
        return dict(exchange=exchange, src=raw.get("src"), dst=raw.get("dst"),
                    ttl=raw.get("ttl", 64), header_length=20, df=True,
                    payload_length=23 if raw.get("protocol") == 6 else 11)
    header = raw.get("header_length", raw.get("ip_header_length", 20))
    return {
        "src": raw.get("src") or raw.get("source_device_id"),
        "dst": raw.get("dst") or raw.get("destination_ip"),
        "ttl": int(raw.get("ttl", 64)),
        "header_length": int(header),
        "payload_length": int(raw.get("payload_length", 60)),
        "df": bool(raw.get("df", False)),
    }


def resolve_src(topology: Topology, src) -> str:
    text = str(src or "").strip()
    try:
        topology.locate(text)
        return text
    except (LookupError, ValueError):
        pass
    device = topology.device(text)
    for interface in device.l3_interfaces():
        return str(interface.address)
    raise LookupError(f"设备 {text} 没有可用于发包的三层接口")


def load_case(path) -> Tuple[Topology, dict, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Topology.from_dict(data), task_of(data), data


def simulate(case: dict, protocol=None) -> dict:
    topology = Topology.from_dict(case)
    try:
        task = task_of(case)
        task["src"] = resolve_src(topology, task["src"])
    except (LookupError, ValueError, TypeError) as exc:
        return {"ok": False, "reason": str(exc), "issues": [], "path": [], "ttl_left": 0, "events": []}
    issues = validate(topology, task)
    errors = [item for item in issues if item.level == "error"]
    if errors:
        return {"ok": False, "reason": "配置校验未通过",
                "issues": [item.to_dict() for item in issues],
                "path": [], "ttl_left": 0, "events": []}
    try:
        outcome = Scheduler(topology, protocol).run(task)
    except (ValueError, LookupError) as exc:
        return dict(ok=False, reason=str(exc), path=[], ttl_left=0, events=[], issues=[])
    return {
        "ok": outcome["ok"],
        "reason": outcome["reason"],
        "path": outcome["path"],
        "ttl_left": outcome["ttl_left"],
        "events": outcome["events"],
        "snapshots": outcome["snapshots"],
        **({"packets": outcome["packets"]} if "packets" in outcome else {}),
        "issues": [item.to_dict() for item in issues],
    }


def build_session(case: dict, protocol=None) -> Session:
    topology = Topology.from_dict(case)
    task = task_of(case)
    task["src"] = resolve_src(topology, task["src"])
    issues = validate(topology, task)
    if any(item.level == "error" for item in issues):
        raise ValueError("；".join(str(item) for item in issues if item.level == "error"))
    return Session(topology, task, protocol)


def lookup_table(case: dict, device_id: str, dst: str) -> dict:
    from engine.routing.routing import compare
    return compare(Topology.from_dict(case).device(device_id), dst)


__all__ = ["DROP_EVENTS", "EVENTS", "ROOT", "Session", "Scheduler", "as_ip",
           "build_session", "load_case", "lookup_table", "resolve_src", "simulate",
           "task_of", "title"]
