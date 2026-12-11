# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from datetime import date, timedelta
from hashlib import sha256
import json
import re

from genlayer import *


SOURCE = "https://api.npmjs.org/downloads/range/"
MAX_SAMPLES = 28


def _fetch(package: str, first: date, days: int) -> list[int]:
    labels = [(first + timedelta(days=offset)).isoformat() for offset in range(days)]
    response = gl.nondet.web.get(f"{SOURCE}{labels[0]}:{labels[-1]}/{package}")
    if response.status != 200 or len(response.body) > 16_384:
        raise gl.vm.UserError("npm download archive unavailable")
    try:
        payload = json.loads(response.body)
        rows = payload["downloads"]
        if (payload["package"] != package or payload["start"] != labels[0] or payload["end"] != labels[-1]
                or not isinstance(rows, list) or len(rows) != days):
            raise ValueError("Wrong download series")
        values = {}
        for row in rows:
            label, count = row["day"], row["downloads"]
            if label not in labels or label in values or type(count) is not int or not 0 <= count <= 10_000_000_000:
                raise ValueError("Invalid observation")
            values[label] = count
        return [values[label] for label in labels]
    except (TypeError, KeyError, ValueError):
        raise gl.vm.UserError("Invalid or incomplete npm download evidence") from None


def _fit(samples: list[int]) -> dict:
    peak = 0
    drawdown = 0
    witness = None
    for index, value in enumerate(samples):
        if value > samples[peak]:
            peak = index
        drop = samples[peak] - value
        if drop > drawdown:
            drawdown = drop
            witness = [peak, index]
    radius = (drawdown + 1) // 2

    lower, upper = [], []
    floor = 0
    ceiling = samples[-1] + radius
    for before, after in zip(samples, reversed(samples)):
        floor = max(floor, before - radius)
        ceiling = min(ceiling, after + radius)
        lower.append(floor)
        upper.append(ceiling)
    return {"radius": radius, "lower": lower, "upper": upper[::-1], "drawdown_witness": witness}


def _encode(result: dict) -> str:
    return json.dumps(result, sort_keys=True, separators=(",", ":"))


class TrendBounds(gl.Contract):
    profiles: TreeMap[str, str]

    def __init__(self):
        pass

    def _store(self, package: str, start: str, result: dict) -> dict:
        evidence = {"package": package, "start": start, "samples": result["samples"]}
        profile_id = sha256(_encode(evidence).encode("utf-8")).hexdigest()
        if profile_id not in self.profiles:
            self.profiles[profile_id] = _encode({"id": profile_id, **evidence, **result})
        return json.loads(self.profiles[profile_id])

    @gl.public.write
    def observe(self, package: str, start: str, days: u256) -> dict:
        if (re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", package) is None or not 1 <= days <= 14
                or re.fullmatch(r"20[1-8][0-9]-[0-9]{2}-[0-9]{2}", start) is None or start < "2015-01-10"):
            raise gl.vm.UserError("Invalid package or archive window")
        try:
            first = date.fromisoformat(start)
        except ValueError:
            raise gl.vm.UserError("Invalid package or archive window") from None
        length = int(days)

        def evaluate() -> str:
            values = _fetch(package, first, length)
            return _encode({"samples": values, **_fit(values)})

        def validate(leader) -> bool:
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return leader.calldata == evaluate()
            except gl.vm.UserError:
                return False

        result = json.loads(gl.vm.run_nondet_unsafe(evaluate, validate))
        return self._store(package, start, result)

    @gl.public.write
    def merge(self, left_id: str, right_id: str) -> dict:
        left, right = self.get_profile(left_id), self.get_profile(right_id)
        if (left is None or right is None or left["package"] != right["package"]
                or len(left["samples"]) + len(right["samples"]) > MAX_SAMPLES
                or (date.fromisoformat(left["start"]) + timedelta(days=len(left["samples"]))).isoformat() != right["start"]):
            raise gl.vm.UserError("Expected adjacent profiles of the same package within the size limit")
        samples = left["samples"] + right["samples"]
        return self._store(left["package"], left["start"], {"samples": samples, **_fit(samples)})

    @gl.public.view
    def get_profile(self, profile_id: str) -> dict | None:
        return json.loads(self.profiles[profile_id]) if len(profile_id) == 64 and profile_id in self.profiles else None

    @gl.public.view
    def crossing(self, profile_id: str, threshold: u256) -> dict | None:
        profile = self.get_profile(profile_id)
        if profile is None:
            return None
        earliest = next((i for i, value in enumerate(profile["upper"]) if value >= threshold), None)
        latest = next((i for i, value in enumerate(profile["lower"]) if value >= threshold), None)
        return {"earliest_possible": earliest, "latest_guaranteed": latest}
