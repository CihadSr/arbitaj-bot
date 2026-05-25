"""İlk açılışta çalışır:
- config.example.yaml'ı config.yaml'a kopyalar
- secret_key alanına rastgele bir değer üretir
"""
import secrets
import shutil
from pathlib import Path

example = Path("config.example.yaml")
target = Path("config.yaml")

if not target.exists():
    if not example.exists():
        print("HATA: config.example.yaml bulunamadi")
        raise SystemExit(1)
    shutil.copy(example, target)

content = target.read_text(encoding="utf-8")
if 'secret_key: ""' in content:
    new_secret = secrets.token_hex(32)
    content = content.replace('secret_key: ""', f'secret_key: "{new_secret}"')
    target.write_text(content, encoding="utf-8")
    print("config.yaml hazirlandi, secret_key uretildi")
else:
    print("config.yaml zaten hazirlanmis")

for d in ("data", "logs"):
    Path(d).mkdir(exist_ok=True)
