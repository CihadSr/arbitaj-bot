"""Uygulama içi otomatik güncelleme.

Çalışma mantığı:
1. Bot, config'teki `update.check_url`'den bir version.json okur:
     {"version": "1.0.9", "url": "https://.../arbitaj-update-1.0.9.zip", "notes": "..."}
2. Uzak sürüm yereldeki VERSION dosyasından yüksekse → güncelleme var.
3. Kullanıcı panelden "Güncelle" deyince: zip indirilir, `_update_staging/` klasörüne açılır,
   bot 42 çıkış koduyla kapanır. start-bot.bat bu kodu görünce staged dosyaları
   üzerine kopyalar ve botu yeni kodla yeniden başlatır.

Not: Güncelleme paketi sadece KOD içerir (src/ + kök dosyalar). Gömülü Python (.python)
dokunulmaz — küçük ve hızlı indirme. Python/bağımlılık değişirse tam installer gönderilir.
"""
import io
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

from ..utils.log import get_logger

log = get_logger()

STAGING_DIR = "_update_staging"


def get_local_version() -> str:
    try:
        return Path("VERSION").read_text(encoding="utf-8").strip()
    except Exception:
        return "0.0.0"


def _parse(v: str) -> list[int]:
    parts = []
    for x in str(v).strip().split("."):
        try:
            parts.append(int(x))
        except ValueError:
            parts.append(0)
    return parts


def is_newer(remote: str, local: str) -> bool:
    try:
        return _parse(remote) > _parse(local)
    except Exception:
        return False


def check_update(check_url: str) -> dict:
    """version.json'u oku, güncelleme var mı bildir. Hata olursa güvenli döner."""
    local = get_local_version()
    if not check_url:
        return {"configured": False, "available": False, "local": local,
                "remote": None, "url": None, "notes": "", "error": None}
    try:
        req = urllib.request.Request(check_url, headers={"User-Agent": "ArbitajBot"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        remote = str(data.get("version", "0.0.0")).strip()
        return {
            "configured": True,
            "available": is_newer(remote, local),
            "local": local,
            "remote": remote,
            "url": data.get("url"),
            "notes": data.get("notes", ""),
            "error": None,
        }
    except Exception as e:
        return {"configured": True, "available": False, "local": local,
                "remote": None, "url": None, "notes": "", "error": str(e)}


def stage_update(zip_url: str) -> None:
    """Güncelleme zip'ini indir ve _update_staging/ klasörüne aç. Hata fırlatır."""
    if not zip_url:
        raise ValueError("Güncelleme indirme adresi (url) boş")
    req = urllib.request.Request(zip_url, headers={"User-Agent": "ArbitajBot"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    staging = Path(STAGING_DIR)
    if staging.exists():
        shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        # Güvenlik: zip-slip koruması (yol dışına çıkan girişleri reddet)
        for member in z.namelist():
            target = (staging / member).resolve()
            if not str(target).startswith(str(staging.resolve())):
                raise ValueError(f"Güvenlik: geçersiz zip yolu {member}")
        z.extractall(staging)
    log.info(f"Güncelleme {STAGING_DIR}/ klasörüne açıldı ({len(data)} byte)")
