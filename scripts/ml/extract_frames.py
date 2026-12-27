"""Sample a constant-frame-rate video into timestamped JPEGs."""

import argparse
import math
import re
from pathlib import Path

import cv2


def extract_frames(
    video: Path, output: Path, fps: float, session: str | None = None
) -> int:
    if session is None and video.parent.name.lower() == "raw":
        session = video.resolve().parent.parent.name
    if session is not None and not re.fullmatch(r"[\w-]+", session):
        raise ValueError(
            "Use only letters, digits, underscores or hyphens in --session"
        )
    stem = f"{session}_{video.stem}" if session else video.stem
    if not video.is_file():
        raise FileNotFoundError(f"Video not found: {video}")
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("--fps must be finite and positive")

    capture = cv2.VideoCapture(str(video))
    try:
        if not capture.isOpened():
            raise ValueError(f"Cannot open video: {video}")
        source_fps = capture.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(source_fps) or source_fps <= 0:
            raise ValueError("Cannot determine source frame rate")
        if fps > min(source_fps, 1000):
            raise ValueError("--fps exceeds source rate or millisecond resolution")

        expected = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        output.mkdir(parents=True, exist_ok=False)
        index = count = 0
        while capture.grab():
            # Compute each target independently to avoid cumulative rounding drift.
            if index == round(count * source_fps / fps):
                ok, frame = capture.retrieve()
                if not ok:
                    raise ValueError(f"Cannot decode frame {index}")
                ms = round(index * 1000 / source_fps)
                path = output / f"{stem}_{ms:07d}.jpg"
                ok, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                if not ok:
                    raise ValueError(f"Cannot encode frame {index}")
                with path.open("xb") as file:
                    file.write(data.tobytes())
                count += 1
            index += 1
        if not count:
            raise ValueError("No frames decoded")
        # Frame counts can be estimates. Allow small rounding or container errors.
        if math.isfinite(expected) and expected - index > max(2, expected * 0.01):
            raise ValueError(
                f"Possible incomplete video: read {index} of {expected:.0f} frames "
                f"reported by metadata. Check the source before using the "
                f"{count} partial images in {output}."
            )
        return count
    finally:
        capture.release()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path, help="New directory for this clip")
    parser.add_argument(
        "--fps", type=float, default=1, help="Samples per second (default 1)"
    )
    parser.add_argument(
        "--session", help="Session ID (inferred for <session>/raw/<clip>)"
    )
    args = parser.parse_args()
    try:
        count = extract_frames(args.video, args.output, args.fps, args.session)
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))
    print(f"Saved {count} frames to {args.output}")


if __name__ == "__main__":
    main()
