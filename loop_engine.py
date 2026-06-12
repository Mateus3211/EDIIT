import re
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class LoopPlan:
    clip_start: float
    clip_end: float
    hook_start: float
    hook_end: float
    hook_duration: float
    final_duration: float

    @property
    def part_b_start(self) -> float:
        return self.hook_end


def _first_sentence_end(segments: List[Dict], clip_start: float, clip_end: float) -> float:
    text_accumulator = []
    for segment in segments:
        if segment["end"] <= clip_start or segment["start"] >= clip_end:
            continue
        text_accumulator.append(segment["text"])
        text = " ".join(text_accumulator)
        if re.search(r"[.!?]\s*$", text) and segment["end"] - clip_start >= 1.2:
            return min(segment["end"], clip_start + 5.0)
        if segment["end"] - clip_start >= 3.5:
            return segment["end"]
    return min(clip_start + 3.5, clip_end)


def build_loop_plan(cut: Dict) -> LoopPlan:
    clip_start = float(cut["start_time"])
    clip_end = float(cut.get("end_time", clip_start + cut["duracao"]))
    hook_end = _first_sentence_end(cut.get("segments", []), clip_start, clip_end)

    if hook_end <= clip_start + 0.5:
        hook_end = min(clip_start + 3.0, clip_end)

    return LoopPlan(
        clip_start=clip_start,
        clip_end=clip_end,
        hook_start=clip_start,
        hook_end=hook_end,
        hook_duration=hook_end - clip_start,
        final_duration=clip_end - clip_start,
    )


def _clip_segment(segment: Dict, start: float, end: float) -> Dict:
    clipped_start = max(segment["start"], start)
    clipped_end = min(segment["end"], end)
    return {
        "start": clipped_start,
        "end": clipped_end,
        "text": segment["text"],
        "source_start": segment["start"],
        "source_end": segment["end"],
    }


def reorder_subtitles_for_loop(cut: Dict, plan: LoopPlan) -> List[Dict]:
    part_b_duration = max(0.0, plan.clip_end - plan.hook_end)
    reordered = []

    for segment in cut.get("segments", []):
        if segment["end"] <= plan.hook_end and segment["start"] < plan.hook_end:
            clipped = _clip_segment(segment, plan.hook_start, plan.hook_end)
            if clipped["end"] > clipped["start"]:
                reordered.append(
                    {
                        "start": part_b_duration + (clipped["start"] - plan.hook_start),
                        "end": part_b_duration + (clipped["end"] - plan.hook_start),
                        "text": clipped["text"],
                    }
                )
        elif segment["end"] > plan.hook_end:
            clipped = _clip_segment(segment, plan.hook_end, plan.clip_end)
            if clipped["end"] > clipped["start"]:
                reordered.append(
                    {
                        "start": clipped["start"] - plan.hook_end,
                        "end": clipped["end"] - plan.hook_end,
                        "text": clipped["text"],
                    }
                )

    return sorted(reordered, key=lambda item: (item["start"], item["end"]))
