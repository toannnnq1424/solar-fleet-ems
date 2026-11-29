from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import sqlite3
import sys
import uuid
import warnings
from contextlib import contextmanager
from pathlib import Path

import uvicorn

from .adapters.deye import HOSTS
from .data_maintenance import DataMaintenanceIncomplete, migrate_vendor_on_demand
from .data_policy import VENDOR_ON_DEMAND
from .domain import Role, SafetyError
from .security import Vault, create_user, master_key, reset_user_password
from .storage import Store


@contextmanager
def instance_lock(path: Path):
    """OS lock released on crash, unlike a stale PID file. One writer process per database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+b")
    handle.seek(0)
    if handle.read(1) == b"":
        handle.write(b"0")
        handle.flush()
    handle.seek(0)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise SafetyError("another_controller_or_admin_process_is_using_this_data_directory") from None
    try:
        yield
    finally:
        handle.close()


def ask_password() -> str:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Mật khẩu mới (12–256 ký tự): ")
            if value != getpass.getpass("Nhập lại: "):
                raise SafetyError("passwords_do_not_match")
    except getpass.GetPassWarning:
        raise SafetyError("password_reset_secure_terminal_required") from None
    return value


def parser():
    p = argparse.ArgumentParser(description="Solar Fleet EMS — local controller, default READ ONLY")
    p.add_argument("--data-dir", type=Path, default=Path(os.getenv("SOLAR_DATA_DIR", "./data")))
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser(
        "init", help="Create first administrator; new databases default to vendor-on-demand data"
    )
    init.add_argument("--username", default="admin")
    user = sub.add_parser(
        "add-user", help="Add a local user; engineering rights are separate from administration"
    )
    user.add_argument("username")
    user.add_argument("--role", choices=list(Role), required=True)
    user.add_argument(
        "--site", action="append", required=True, help="Exact site ID or explicit * for all sites"
    )
    user.add_argument("--permission", action="append", default=[])
    reset = sub.add_parser("reset-password", help="Offline: reset an existing active local user's password")
    reset.add_argument("username")
    revoke = sub.add_parser("disable-user")
    revoke.add_argument("username")
    deye = sub.add_parser(
        "add-deye", help="Prompt for OpenAPI credentials; web login cookies are never reused"
    )
    deye.add_argument("--name", required=True)
    deye.add_argument("--region", required=True, choices=list(HOSTS))
    deye.add_argument("--identity", choices=["email", "username", "mobile"], default="email")
    deye.add_argument("--company-id", type=int)
    deye.add_argument("--country-code")
    deye.add_argument(
        "--account-type", choices=["Owner", "Installer", "Company", "UNKNOWN"], default="UNKNOWN"
    )
    sub.add_parser("list-sites")
    sub.add_parser("verify-audit")
    serve = sub.add_parser("serve")
    serve.add_argument("--port", type=int, default=int(os.getenv("SOLAR_PORT", "8765")))
    maintenance = sub.add_parser(
        "use-vendor-data",
        help="Offline: delete collected measurements/reports and use vendor-on-demand data",
        description=(
            "Stop the controller first. Under its exclusive lock, delete observation rows, receipts, "
            "payloads, samples and latest/station_report/agent_latest/report_archive/archive_gap entities. "
            "Preserve authentication, configuration, device information, plans, commands and audit. "
            "Commit vendor-on-demand policy, VACUUM, truncate WAL and check database integrity. "
            "Print only deletion counts and file sizes; no full database backup is created."
        ),
    )
    maintenance.add_argument(
        "--confirm-delete-collected-data", action="store_true", required=True,
        help="Explicitly confirm permanent deletion of the collected measurements and report caches",
    )
    return p


def run(args):
    if args.command == "use-vendor-data" and not getattr(args, "confirm_delete_collected_data", False):
        raise SafetyError("confirm_delete_collected_data_required")
    directory = args.data_dir.resolve()
    database = directory / "solar.db"
    if args.command == "use-vendor-data" and not database.is_file():
        raise SafetyError("data_maintenance_requires_existing_database")
    if args.command == "reset-password" and not database.is_file():
        raise SafetyError("password_reset_requires_existing_database")
    directory.mkdir(parents=True, exist_ok=True)
    with instance_lock(directory / "controller.lock"):
        new_database = not database.exists()
        if args.command == "use-vendor-data" and new_database:
            raise SafetyError("data_maintenance_requires_existing_database")
        store = Store(database)
        try:
            if args.command == "init":
                if store.db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
                    raise SafetyError("controller_already_initialized")
                master_key(directory, create=True)
                password = ask_password()
                with store.transaction():
                    create_user(store, args.username, password, Role.ADMIN, ["*"])
                    if new_database:
                        store.put("data_policy", "global", {"mode": VENDOR_ON_DEMAND})
                print("Đã khởi tạo. Chạy: solar-fleet serve. Địa chỉ mặc định http://127.0.0.1:8765")
            elif args.command == "add-user":
                create_user(store, args.username, ask_password(), Role(args.role), args.site, args.permission)
                print("Đã tạo người dùng.")
            elif args.command == "reset-password":
                if not store.db.execute("SELECT 1 FROM users WHERE id=? AND active=1", (args.username,)).fetchone():
                    raise SafetyError("password_reset_user_unavailable")
                reset_user_password(store, args.username, ask_password())
                print("Đã đổi mật khẩu và thu hồi các phiên cũ của tài khoản.")
            elif args.command == "disable-user":
                with store.transaction() as db:
                    db.execute("UPDATE users SET active=0 WHERE id=?", (args.username,))
                    db.execute("DELETE FROM sessions WHERE user_id=?", (args.username,))
                store.audit("security", {"event": "user_disabled", "operator": args.username})
                print("Đã thu hồi phiên và vô hiệu hóa tài khoản.")
            elif args.command == "add-deye":
                vault = Vault(store, master_key(directory))
                print("Nhập credential Deye OpenAPI đã được cấp quyền; không dùng cookie phiên trình duyệt.")
                credentials = {
                    "app_id": getpass.getpass("App ID: "),
                    "app_secret": getpass.getpass("App Secret: "),
                    "identity_field": args.identity,
                    "identity_value": getpass.getpass(f"{args.identity}: "),
                    "password_sha256": hashlib.sha256(
                        getpass.getpass("Mật khẩu Deye: ").encode()
                    ).hexdigest(),
                    "company_id": args.company_id,
                    "country_code": args.country_code,
                }
                if any(not credentials[k] for k in ("app_id", "app_secret", "identity_value")):
                    raise SafetyError("credentials_incomplete")
                id = uuid.uuid4().hex
                vault.put(id, credentials)
                store.put(
                    "integration",
                    id,
                    {
                        "id": id,
                        "name": args.name,
                        "vendor": "Deye",
                        "region": args.region,
                        "enabled": True,
                        "account_type": args.account_type,
                        "privilege": None,
                    },
                )
                store.audit(
                    "security",
                    {"event": "integration_credentials_added", "integration_id": id, "vendor": "Deye"},
                )
                print("Đã lưu credential mã hóa. Khởi động controller để thử kết nối chỉ đọc.")
            elif args.command == "list-sites":
                for site in store.list("site"):
                    print(site["id"], site["name"])
            elif args.command == "verify-audit":
                if not store.verify_audit():
                    raise SafetyError("audit_chain_invalid")
                print("Audit hash chain hợp lệ. Không thay thế backup/checkpoint ngoài máy.")
            elif args.command == "use-vendor-data":
                print(json.dumps(migrate_vendor_on_demand(store), indent=2, sort_keys=True))
            elif args.command == "serve":
                if not 1024 <= args.port <= 65535:
                    raise SafetyError("port_must_be_1024_to_65535")
                if not store.db.execute("SELECT 1 FROM users WHERE active=1 LIMIT 1").fetchone():
                    raise SafetyError("run_init_first")
                from .app import create_app
                from .controller import Controller

                controller = Controller(
                    store,
                    Vault(store, master_key(directory)),
                    writes_enabled=os.getenv("SOLAR_WRITES_ENABLED", "false").lower() == "true",
                )
                uvicorn.run(
                    create_app(controller, port=args.port),
                    host="127.0.0.1",
                    port=args.port,
                    workers=1,
                    proxy_headers=False,
                    access_log=False,
                    log_level="warning",
                )
        finally:
            store.close()


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        run(parser().parse_args())
    except DataMaintenanceIncomplete as exc:
        print(json.dumps(exc.result, indent=2, sort_keys=True))
        print("Đã xóa dữ liệu thu thập và đổi chế độ; thu hồi dung lượng/kiểm tra chưa hoàn tất. "
              "Giữ controller dừng và chạy lại lệnh bảo trì.")
        raise SystemExit(1) from None
    except (SafetyError, ValueError) as exc:
        # Static controlled errors only; sqlite/HTTP exception messages can expose private values.
        maintenance_errors = {
            "password_reset_requires_existing_database": "Không tìm thấy solar.db; kiểm tra --data-dir.",
            "password_reset_user_unavailable": "Tài khoản không tồn tại hoặc đang bị tắt.",
            "password_reset_secure_terminal_required": "Mở Terminal có thể ẩn ký tự nhập rồi thử lại.",
            "passwords_do_not_match": "Hai lần nhập mật khẩu không khớp. Chưa thay đổi mật khẩu.",
            "password must contain 12–256 characters": "Mật khẩu cần từ 12 đến 256 ký tự.",
            "confirm_delete_collected_data_required": "Cần --confirm-delete-collected-data để xác nhận xóa.",
            "data_maintenance_requires_existing_database": "Không tìm thấy solar.db; kiểm tra --data-dir.",
            "data_maintenance_insufficient_vacuum_space": (
                "Chưa xóa dữ liệu: không đủ dung lượng trống cho VACUUM. Giải phóng dung lượng rồi thử lại."
            ),
            "data_maintenance_audit_chain_invalid": "Chưa xóa dữ liệu: chuỗi audit không hợp lệ.",
            "data_maintenance_protected_data_changed": "Đã rollback: dữ liệu cần giữ không khớp kiểm tra.",
            "another_controller_or_admin_process_is_using_this_data_directory": (
                "Thư mục dữ liệu đang được dùng. Dừng controller/admin process trước khi bảo trì."
            ),
        }
        print(maintenance_errors.get(str(exc),
              "Không hoàn tất. Kiểm tra cấu hình, keyring, mật khẩu và trạng thái controller theo README."))
        raise SystemExit(1) from None
    except sqlite3.Error:
        print("Không ghi được dữ liệu hoặc tên tài khoản đã tồn tại.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
