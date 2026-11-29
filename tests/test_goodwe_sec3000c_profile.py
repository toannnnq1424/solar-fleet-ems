"""SEC3000C commissioning baseline through the existing Local Agent reader."""

import struct
import sys

import pytest
from test_model_library import FakeSocket, configured, sec3000c_config, tcp_response

from solar_fleet import local_models
from solar_fleet.agent import Outbox
from solar_fleet.agent import main as agent_main
from solar_fleet.local_models import ModbusTcpReader, collect_model
from solar_fleet.model_library import get_profile


@pytest.mark.parametrize("mode", ["remote", "local", "unknown", "unsupported", "wrong_unit"])
def test_sec3000c_preflight_reads_measurements_and_setpoints_from_unit_zero(mode):
    profile = get_profile("goodwe-sec3000c-v06")
    fields = {
        "pv_regulation_target": (20013, struct.pack(">I", 125), 12.5),
        "pv_power": (20025, struct.pack(">i", 0), 0),
        "ess_power": (25011, struct.pack(">i", -1234), -1.234),
        "ess_regulation_target": (25102, struct.pack(">i", -1000), -1),
        "combined_regulation_target": (25302, struct.pack(">i", 4200), 4.2),
        "control_mode": (25401, struct.pack(">H", {"local": 0, "unknown": 2}.get(mode, 1)), int(mode != "local")),
    }
    config = configured(
        profile_id=profile.id, profile_digest=profile.profile_digest, logger_model="SEC3000C",
        unit_id=0, field_ids=list(fields), request_delay_seconds=0,
    )
    responses = [
        tcp_response(tx=tx, unit=0, function=3, count=len(raw), data=raw)
        for tx, (_, raw, _) in enumerate(fields.values(), 1)
    ]
    if mode == "unsupported":
        responses[-1] = struct.pack(">HHHBBB", len(fields), 0, 3, 0, 0x83, 2)
    elif mode == "wrong_unit":
        responses[-1] = tcp_response(tx=len(fields), unit=1, function=3, count=2, data=b"\x00\x01")
    sock = FakeSocket(b"".join(responses))

    def reader(config):
        return ModbusTcpReader(config, connector=lambda *_args, **_kwargs: sock)

    failure = {
        "unknown": "invalid or missing model values",
        "unsupported": r"Modbus device rejected read \(exception 2\)",
        "wrong_unit": "Modbus MBAP correlation",
    }.get(mode)
    if failure:
        with pytest.raises(ValueError, match=failure):
            collect_model(config, factory=reader)
    else:
        points = collect_model(config, factory=reader)
        assert [point["value"] for point in points] == [value for _, _, value in fields.values()]
        assert [point["unit"] for point in points] == ["kW"] * 5 + [None]
        assert all(point["device_id"] == config.device_id for point in points)

    assert sock.closed
    assert [struct.unpack(">HHHBBHH", frame) for frame in sock.sent] == [
        (tx, 0, 6, 0, 3, address, len(raw) // 2)
        for tx, (address, raw, _) in enumerate(fields.values(), 1)
    ]


class PollClock:
    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class TimedSocket(FakeSocket):
    send_delay = 1 / 8
    fragment_delay = 1 / 64

    def __init__(self, response, clock):
        super().__init__(response)
        self.clock = clock
        self.timeout = None
        self.send_timeouts = []
        self.receive_timeouts = []

    def settimeout(self, value):
        super().settimeout(value)
        self.timeout = value

    def sendall(self, frame):
        self.send_timeouts.append(self.timeout)
        self.clock.sleep(self.send_delay)
        super().sendall(frame)

    def recv(self, size):
        self.receive_timeouts.append(self.timeout)
        if self.timeout < self.fragment_delay:
            self.clock.sleep(self.timeout)
            raise TimeoutError("fixture receive timeout")
        self.clock.sleep(self.fragment_delay)
        return super().recv(size)


@pytest.fixture
def timed_sec3000c(monkeypatch):
    clock = PollClock()
    frames = tcp_response(unit=0, function=3, data=struct.pack(">i", 0)) + tcp_response(
        tx=2, unit=0, function=3, data=struct.pack(">i", -1234)
    )
    sock = TimedSocket(frames, clock)
    connect_timeouts = []

    def connect(endpoint, *, timeout):
        assert endpoint == ("192.168.50.1", 502)
        connect_timeouts.append(timeout)
        clock.sleep(1 / 4)
        return sock

    monkeypatch.setattr(local_models, "time", clock)
    monkeypatch.setattr(local_models.socket, "create_connection", connect)
    return clock, sock, connect_timeouts


@pytest.mark.parametrize(("budget", "timeout", "connect_timeout", "first_send_timeout"), [
    (2, 5, 2, 1.75),
    (5, 1, 1, 1),
])
def test_sec3000c_socket_uses_smaller_of_request_and_poll_budgets(
    timed_sec3000c, budget, timeout, connect_timeout, first_send_timeout,
):
    _, sock, connect_timeouts = timed_sec3000c
    config = sec3000c_config(max_poll_seconds=budget, timeout_seconds=timeout)

    assert [point["value"] for point in collect_model(config)] == [0, -1.234]
    assert connect_timeouts == [connect_timeout]
    assert sock.send_timeouts[0] == first_send_timeout
    assert sock.receive_timeouts[:2] == [
        first_send_timeout - sock.send_delay,
        first_send_timeout - sock.send_delay - sock.fragment_delay,
    ]
    assert sock.closed


def test_sec3000c_stops_before_pacing_past_the_deadline(timed_sec3000c):
    clock, sock, _ = timed_sec3000c
    config = sec3000c_config(max_poll_seconds=1, request_delay_seconds=0.5)

    with pytest.raises(TimeoutError, match="model poll exceeded freshness budget"):
        collect_model(config)

    assert len(sock.sent) == 1
    assert clock.now == 0.25 + sock.send_delay + len(sock.receive_timeouts) * sock.fragment_delay
    assert sock.closed


def test_sec3000c_deadline_on_second_response_does_not_queue_a_partial_poll(
    timed_sec3000c, monkeypatch, tmp_path,
):
    clock, sock, _ = timed_sec3000c
    config = sec3000c_config(max_poll_seconds=1, request_delay_seconds=0.25)
    profile_path = tmp_path / "sec3000c.json"
    spool_path = tmp_path / "agent.sqlite"
    profile_path.write_text(config.model_dump_json(), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "solar-fleet-agent", "--spool", str(spool_path), "collect-model", "--profile", str(profile_path),
    ])

    with pytest.raises(SystemExit) as exc:
        agent_main()

    assert exc.value.code == 1
    assert clock.now == config.max_poll_seconds
    assert [struct.unpack(">HHHBBHH", frame) for frame in sock.sent] == [
        (1, 0, 6, 0, 3, 20025, 2), (2, 0, 6, 0, 3, 25011, 2),
    ]
    assert sock.closed
    outbox = Outbox(spool_path)
    try:
        assert outbox.db.execute("SELECT COUNT(*) FROM queue").fetchone() == (0,)
    finally:
        outbox.close()
