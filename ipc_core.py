import os
import json
import time
from contextlib import contextmanager

BUS_FILE = "ipc_bus.json"

# Кроссплатформенная блокировка файла
if os.name == 'nt':
    import msvcrt 

    
    #Блокировка и разблокировка файла (решение "Состояния гонки")
    def lock_file(f):
        f.seek(0)  
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1) 


    def unlock_file(f):
        f.seek(0) 
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl 

    
    #Блокировка и разблокировка файла (решение "Состояния гонки")
    def lock_file(f):
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)


    def unlock_file(f):
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@contextmanager
def access_bus():
    """Безопасный доступ к единому файлу-дескриптору с эксклюзивной блокировкой."""
    f = open(BUS_FILE, "a+", encoding="utf-8")
    lock_file(f)
    try:
        f.seek(0)
        content = f.read()
        if content.strip() != "":
            data = json.loads(content)
        else:
            data = {"servers": {}, "messages": []}
        yield data
        f.seek(0)
        f.truncate() 
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.flush() 
        os.fsync(f.fileno()) 
    finally:
        unlock_file(f)
        f.close()


def cleanup_dead_servers(data, timeout=2.0):
    """Удаляет серверы, которые не обновляли статус дольше timeout секунд."""
    now = time.time() 

    dead = [sid for sid, last_seen in data["servers"].items() if now - last_seen > timeout]
    for sid in dead:
        del data["servers"][sid] 

    if not data["servers"]:    
        data["messages"] = []  
