import os
import json
import time
from contextlib import contextmanager

BUS_FILE = "ipc_bus.json"

# Кроссплатформенная блокировка файла
if os.name == 'nt':
    import msvcrt


    def lock_file(f):
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)


    def unlock_file(f):
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl


    def lock_file(f):
        fcntl.flock(f, fcntl.LOCK_EX)


    def unlock_file(f):
        fcntl.flock(f, fcntl.LOCK_UN)


@contextmanager
def access_bus():
    """Безопасный доступ к единому файлу-дескриптору с эксклюзивной блокировкой."""
    if not os.path.exists(BUS_FILE):
        with open(BUS_FILE, "w", encoding="utf-8") as f:
            json.dump({"servers": {}, "messages": []}, f)

    with open(BUS_FILE, "r+", encoding="utf-8") as f:
        lock_file(f)
        try:
            f.seek(0)
            content = f.read()
            data = json.loads(content) if content.strip() else {"servers": {}, "messages": []}
            yield data
            f.seek(0)
            f.truncate()
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        finally:
            unlock_file(f)


def cleanup_dead_servers(data, timeout=5.0):
    """Удаляет серверы, которые не обновляли статус дольше timeout секунд."""
    now = time.time()
    dead = [sid for sid, last_seen in data["servers"].items() if now - last_seen > timeout]
    for sid in dead:
        del data["servers"][sid]
