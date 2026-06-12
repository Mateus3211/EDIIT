import os
import subprocess
import tempfile
from typing import Dict, List, Optional

from branding import BrandConfig, find_logo, logo_overlay_position
from loop_engine import LoopPlan
from subtitle_engine import write_premium_ass


def _filter_path(path: str) -> str:
    normalized = os.path.abspath(path).replace("\\", "/")
    return normalized.replace(":", r"\:").replace("'", r"\\'")


def _base_video_filters(duration: float, ass_path: str, brand: BrandConfig) -> str:
    return ",".join(
        [
            "scale=1160:2062:force_original_aspect_ratio=increase",
            "crop=1080:1920:x='(iw-1080)/2+20*sin(2*PI*t/3.2)':y='(ih-1920)/2+14*cos(2*PI*t/4.1)'",
            "eq=contrast=1.15:saturation=0.90:brightness=-0.015",
            "colorbalance=bs=0.035:rs=-0.015",
            "unsharp=5:5:0.45:3:3:0.15",
            f"drawbox=x=0:y=ih-12:w='iw*t/{duration:.3f}':h=12:color=0x{brand.color}@0.95:t=fill",
            f"subtitles='{_filter_path(ass_path)}'",
            "format=yuv420p",
        ]
    )


def _build_filter_complex(
    plan: LoopPlan,
    ass_path: str,
    brand: BrandConfig,
    logo_path: Optional[str],
) -> str:
    filters: List[str] = [
        f"[0:v]trim=start={plan.part_b_start:.3f}:end={plan.clip_end:.3f},setpts=PTS-STARTPTS[vb]",
        f"[0:a]atrim=start={plan.part_b_start:.3f}:end={plan.clip_end:.3f},asetpts=PTS-STARTPTS[ab]",
        f"[0:v]trim=start={plan.hook_start:.3f}:end={plan.hook_end:.3f},setpts=PTS-STARTPTS[va]",
        f"[0:a]atrim=start={plan.hook_start:.3f}:end={plan.hook_end:.3f},asetpts=PTS-STARTPTS[aa]",
        "[vb][ab][va][aa]concat=n=2:v=1:a=1[vcat][acat]",
        f"[vcat]{_base_video_filters(plan.final_duration, ass_path, brand)}[vstyled]",
    ]

    if logo_path:
        filters.extend(
            [
                f"[1:v]scale={brand.logo_width}:-1,format=rgba,colorchannelmixer=aa={brand.logo_opacity:.2f}[logo]",
                f"[vstyled][logo]overlay={logo_overlay_position(brand.logo_position)}[vout]",
            ]
        )
    else:
        filters.append("[vstyled]null[vout]")

    filters.append("[acat]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    return ";".join(filters)


def render_professional_short(
    video_path: str,
    cut: Dict,
    plan: LoopPlan,
    subtitles: List[Dict],
    output_path: str,
    project_dir: str,
) -> bool:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    brand = BrandConfig()
    logo_path = find_logo(project_dir, brand)

    with tempfile.TemporaryDirectory(prefix="autoclipper_") as tmpdir:
        ass_path = os.path.join(tmpdir, "premium_subtitles.ass")
        write_premium_ass(
            subtitles=subtitles,
            output_path=ass_path,
            duration=plan.final_duration,
            keywords=cut.get("keywords", []),
        )

        command = ["ffmpeg", "-y", "-i", video_path]
        if logo_path:
            command.extend(["-loop", "1", "-i", logo_path])

        command.extend(
            [
                "-filter_complex",
                _build_filter_complex(plan, ass_path, brand, logo_path),
                "-map",
                "[vout]",
                "-map",
                "[aout]",
                "-t",
                f"{plan.final_duration:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                output_path,
            ]
        )

        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise RuntimeError(result.stderr[-2000:])
        return True
