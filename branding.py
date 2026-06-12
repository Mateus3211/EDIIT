import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class BrandConfig:
    color: str = "FFD400"
    logo_filename: str = "logo.png"
    logo_opacity: float = 0.40
    logo_width: int = 220
    logo_position: str = "top-center"


def find_logo(project_dir: str, config: BrandConfig) -> Optional[str]:
    logo_path = os.path.join(project_dir, config.logo_filename)
    return logo_path if os.path.exists(logo_path) else None


def logo_overlay_position(position: str) -> str:
    if position == "bottom-center":
        return "(W-w)/2:H-h-80"
    return "(W-w)/2:44"
