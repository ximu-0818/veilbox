"""Persistent JSON profile storage & isolated user_data_dir management."""

from __future__ import annotations

import json
import secrets
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import BoxCreateRequest, BoxProfile, BoxUpdateRequest
from .presets import build_box_from_preset


class BoxStorage:
    def __init__(self, base_dir: Path, server_port: int = 18420) -> None:
        self.base_dir = base_dir
        self.server_port = server_port
        self.boxes_dir = self.base_dir / "boxes"
        self.profiles_dir = self.base_dir / "profiles"
        self.ephemeral_dir = self.base_dir / "ephemeral"
        for d in (self.boxes_dir, self.profiles_dir, self.ephemeral_dir):
            d.mkdir(parents=True, exist_ok=True)

        # Seed curated starter environments on very first launch
        if not list(self.boxes_dir.glob("*.json")):
            for preset_id, title in (
                ("us_west_clean", "美国西岸 · Windows 11"),
                ("us_macos_work", "美国东岸 · macOS"),
                ("eu_linux_fortress", "欧洲德国 · Linux"),
                ("burn_after_reading", "临时隔离会话（退出即清）"),
            ):
                starter = build_box_from_preset(
                    box_id="box_" + secrets.token_hex(4),
                    name=title,
                    preset_id=preset_id,
                    server_port=self.server_port,
                )
                self.save(starter)

    def _box_file(self, box_id: str) -> Path:
        safe_id = "".join(c for c in box_id if c.isalnum() or c in {"_", "-"})
        return self.boxes_dir / f"{safe_id}.json"

    def profile_dir(self, box_id: str) -> Path:
        safe_id = "".join(c for c in box_id if c.isalnum() or c in {"_", "-"})
        d = self.profiles_dir / safe_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def list_boxes(self) -> list[BoxProfile]:
        items: list[BoxProfile] = []
        for path in sorted(self.boxes_dir.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                items.append(BoxProfile.model_validate(raw))
            except Exception:
                continue
        items.sort(key=lambda b: b.created_at)
        return items

    def get(self, box_id: str) -> Optional[BoxProfile]:
        path = self._box_file(box_id)
        if not path.exists():
            return None
        return BoxProfile.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def save(self, box: BoxProfile) -> BoxProfile:
        box.updated_at = datetime.now(timezone.utc).isoformat()
        path = self._box_file(box.id)
        path.write_text(
            json.dumps(box.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return box

    def create(self, req: BoxCreateRequest) -> BoxProfile:
        box_id = "box_" + secrets.token_hex(4)
        box = build_box_from_preset(
            box_id=box_id,
            name=req.name.strip() or "未命名隐私箱",
            preset_id=req.preset_id or "us_west_clean",
            server_port=self.server_port,
        )
        if req.tag is not None:
            box.tag = req.tag
        if req.color is not None:
            box.color = req.color
        if req.notes is not None:
            box.notes = req.notes
        if req.ephemeral is not None:
            box.ephemeral = req.ephemeral
        if req.startup_urls is not None:
            box.startup_urls = req.startup_urls
        if req.proxy is not None:
            box.proxy = req.proxy
        if req.locale_font is not None:
            box.locale_font = req.locale_font
        if req.hardware is not None:
            box.hardware = req.hardware
            if not box.hardware.identity_seed:
                box.hardware.identity_seed = secrets.token_hex(8)
        if req.hardening is not None:
            box.hardening = req.hardening
        return self.save(box)

    def update(self, box_id: str, req: BoxUpdateRequest) -> Optional[BoxProfile]:
        box = self.get(box_id)
        if not box:
            return None
        patch = req.model_dump(exclude_none=True)
        for key, value in patch.items():
            setattr(box, key, getattr(req, key))
        if not box.hardware.identity_seed:
            box.hardware.identity_seed = secrets.token_hex(8)
        return self.save(box)

    def clone(self, box_id: str) -> Optional[BoxProfile]:
        original = self.get(box_id)
        if not original:
            return None
        cloned = original.model_copy(deep=True)
        cloned.id = "box_" + secrets.token_hex(4)
        cloned.name = f"{original.name} (副本)"
        cloned.hardware.identity_seed = secrets.token_hex(8)
        cloned.created_at = datetime.now(timezone.utc).isoformat()
        return self.save(cloned)

    def regenerate_seed(self, box_id: str) -> Optional[BoxProfile]:
        box = self.get(box_id)
        if not box:
            return None
        box.hardware.identity_seed = secrets.token_hex(8)
        return self.save(box)

    def wipe_profile_data(self, box_id: str) -> bool:
        pdir = self.profiles_dir / "".join(c for c in box_id if c.isalnum() or c in {"_", "-"})
        if pdir.exists():
            shutil.rmtree(pdir, ignore_errors=True)
            return True
        return False

    def delete(self, box_id: str) -> bool:
        path = self._box_file(box_id)
        if not path.exists():
            return False
        path.unlink(missing_ok=True)
        self.wipe_profile_data(box_id)
        return True

    def seed_missing_presets(self) -> list[BoxProfile]:
        """Add curated preset masks whose tags aren't already present."""
        existing_tags = {b.tag for b in self.list_boxes()}
        created: list[BoxProfile] = []
        catalog = [
            ("us_west_clean", "美国西岸 · Windows 11", "US-West"),
            ("us_macos_work", "美国东岸 · macOS", "US-Mac"),
            ("eu_linux_fortress", "欧洲德国 · Linux", "EU-DE"),
            ("tokyo_clean", "日本东京 · Windows 11", "JP-Tokyo"),
            ("singapore_en", "新加坡 · Windows 11", "SG-EN"),
            ("burn_after_reading", "临时隔离会话（退出即清）", "Temp-UTC"),
        ]
        for preset_id, title, tag in catalog:
            if tag not in existing_tags:
                box = build_box_from_preset(
                    box_id="box_" + secrets.token_hex(4),
                    name=title,
                    preset_id=preset_id,
                    server_port=self.server_port,
                )
                self.save(box)
                created.append(box)
        return created

    def profile_disk_size_bytes(self, box_id: str) -> int:
        pdir = self.profiles_dir / "".join(c for c in box_id if c.isalnum() or c in {"_", "-"})
        if not pdir.exists():
            return 0
        total = 0
        for p in pdir.rglob("*"):
            if p.is_file():
                try:
                    total += p.stat().st_size
                except OSError:
                    pass
        return total
