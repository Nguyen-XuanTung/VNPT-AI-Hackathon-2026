"""SHA-256 của toàn bộ tasks/: với mỗi tệp theo thứ tự đường dẫn posix: đường dẫn utf-8, byte 0, nội dung, byte 0."""
import hashlib
from pathlib import Path
T = Path(__file__).resolve().parent / "tasks"
h = hashlib.sha256(); n = 0
for p in sorted((p for p in T.rglob("*") if p.is_file()), key=lambda p: p.relative_to(T).as_posix()):
    h.update(p.relative_to(T).as_posix().encode() + b"\0" + p.read_bytes() + b"\0"); n += 1
print(f"{h.hexdigest()}  tasks ({n} files)")
