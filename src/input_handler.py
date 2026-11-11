"""
Universal Input Handler for Autonomous Navigation Perception System.

Supports all common image and video formats, RTSP/HTTP streams, webcam input,
batch folder processing, and URL sources. Handles format detection, validation,
and graceful fallback for unsupported or missing files.
"""

import os
import glob
import logging
from pathlib import Path
from typing import List, Optional, Tuple, Union

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Supported Extension Tables
# ---------------------------------------------------------------------------

# Static image formats supported by OpenCV 5.x and PIL/pi_heif
IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif",
    ".heic", ".heif",   # Modern iOS and smartphone images
    ".tiff", ".tif",    # TIFF (scientific cameras, GIS imagery)
    ".ppm", ".pgm", ".pbm",  # Netpbm
    ".jp2",             # JPEG 2000
    ".exr",             # OpenEXR (HDR)
    ".hdr",             # Radiance HDR
    ".dib",             # Device-independent bitmap (Windows)
    ".pic",             # Softimage PIC
    ".sr", ".ras",      # Sun raster
    ".avif",            # AVIF (modern web format, OpenCV 5+)
}

# Video / container formats supported by OpenCV + FFmpeg backend
VIDEO_EXTENSIONS = {
    ".mp4", ".avi", ".mov", ".mkv", ".wmv",
    ".flv", ".webm", ".ts", ".m2ts", ".mts",
    ".m4v", ".3gp", ".3g2",
    ".mpg", ".mpeg", ".m2v",
    ".vob",             # DVD video object
    ".ogv",             # Ogg video
    ".asf",             # Advanced Systems Format (Windows Media)
    ".rm", ".rmvb",     # RealMedia
    ".divx",            # DivX container
    ".f4v",             # Flash MP4 video
    ".mxf",             # Material Exchange Format (broadcast)
    ".dv",              # DV camcorder format
    ".hevc", ".h265",   # Raw H.265 elementary streams
    ".h264",            # Raw H.264 elementary streams
}

# URL prefixes that indicate streaming / network sources
STREAM_PREFIXES = (
    "rtsp://", "rtmp://", "http://", "https://",
    "udp://", "tcp://", "rtp://",
)

# YouTube URL patterns (note: needs yt-dlp installed separately)
YOUTUBE_PATTERNS = ("youtube.com/watch", "youtu.be/", "youtube.com/shorts/")


# ---------------------------------------------------------------------------
# Source Type Enum
# ---------------------------------------------------------------------------

class SourceKind:
    WEBCAM = "webcam"
    IMAGE = "image"
    VIDEO = "video"
    STREAM = "stream"
    BATCH_IMAGES = "batch_images"
    BATCH_VIDEOS = "batch_videos"
    BATCH_MIXED = "batch_mixed"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Main Input Handler
# ---------------------------------------------------------------------------

class InputHandler:
    """
    Analyses and resolves any input source string to a typed, validated
    description that the pipeline can consume.
    """

    @staticmethod
    def resolve(source: str) -> Tuple[str, Union[int, str, List[str]], str]:
        """
        Resolve an input source string into a (kind, value, description) tuple.

        Args:
            source: Raw source string from CLI (e.g. '0', 'video.mp4',
                    'data/images/', 'rtsp://...', 'data/images/*.jpg').

        Returns:
            Tuple of:
              - kind   : One of SourceKind constants
              - value  : Resolved value ready for pipeline use:
                           int for webcam, str for single file/stream,
                           list[str] for batch
              - desc   : Human-readable description string
        """
        source = source.strip()

        # ---- Webcam (digit or empty) ----
        if source == "" or source.isdigit():
            cam_index = int(source) if source.isdigit() else 0
            return (
                SourceKind.WEBCAM,
                cam_index,
                f"Webcam device index {cam_index}"
            )

        # ---- Streaming URL / RTSP ----
        lower_src = source.lower()
        if any(lower_src.startswith(pfx) for pfx in STREAM_PREFIXES):
            if any(yt in lower_src for yt in YOUTUBE_PATTERNS):
                return (
                    SourceKind.STREAM,
                    source,
                    f"YouTube URL stream: {source}"
                )
            return (
                SourceKind.STREAM,
                source,
                f"Network stream: {source}"
            )

        # ---- Glob / wildcard ----
        if any(c in source for c in ["*", "?", "["]):
            return InputHandler._resolve_glob(source)

        # ---- Directory ----
        if os.path.isdir(source):
            return InputHandler._resolve_directory(source)

        # ---- Single file ----
        return InputHandler._resolve_single_file(source)

    @staticmethod
    def _resolve_single_file(path: str) -> Tuple[str, str, str]:
        """Resolve a single file path."""
        ext = Path(path).suffix.lower()

        if not os.path.exists(path):
            # Still pass through so the pipeline can emit its own error
            if ext in IMAGE_EXTENSIONS:
                return SourceKind.IMAGE, path, f"Image (not found): {path}"
            if ext in VIDEO_EXTENSIONS:
                return SourceKind.VIDEO, path, f"Video (not found): {path}"
            return SourceKind.UNKNOWN, path, f"Unknown source (not found): {path}"

        abs_path = os.path.abspath(path)

        if ext in IMAGE_EXTENSIONS:
            size_mb = os.path.getsize(abs_path) / (1024 * 1024)
            return (
                SourceKind.IMAGE,
                abs_path,
                f"Static image [{ext.upper().lstrip('.')}] ({size_mb:.1f} MB): {os.path.basename(path)}"
            )

        if ext in VIDEO_EXTENSIONS:
            size_mb = os.path.getsize(abs_path) / (1024 * 1024)
            return (
                SourceKind.VIDEO,
                abs_path,
                f"Video file [{ext.upper().lstrip('.')}] ({size_mb:.1f} MB): {os.path.basename(path)}"
            )

        # Try to auto-detect by probing with cv2
        kind = InputHandler._probe_file_type(abs_path)
        if kind == SourceKind.IMAGE:
            return SourceKind.IMAGE, abs_path, f"Image (auto-detected): {os.path.basename(path)}"
        if kind == SourceKind.VIDEO:
            return SourceKind.VIDEO, abs_path, f"Video (auto-detected): {os.path.basename(path)}"

        return SourceKind.UNKNOWN, abs_path, f"Unrecognised format [{ext}]: {os.path.basename(path)}"

    @staticmethod
    def _resolve_glob(pattern: str) -> Tuple[str, List[str], str]:
        """Resolve a glob pattern to a batch list."""
        matches = sorted(glob.glob(pattern, recursive=True))
        if not matches:
            logger.warning(f"Glob pattern '{pattern}' matched no files.")
            return SourceKind.BATCH_MIXED, [], f"Glob: {pattern} (0 matches)"

        images = [f for f in matches if Path(f).suffix.lower() in IMAGE_EXTENSIONS]
        videos = [f for f in matches if Path(f).suffix.lower() in VIDEO_EXTENSIONS]

        all_valid = images + videos
        kind = (
            SourceKind.BATCH_IMAGES if not videos else
            SourceKind.BATCH_VIDEOS if not images else
            SourceKind.BATCH_MIXED
        )
        return (
            kind,
            [os.path.abspath(f) for f in all_valid],
            f"Glob '{pattern}': {len(images)} image(s), {len(videos)} video(s)"
        )

    @staticmethod
    def _resolve_directory(directory: str) -> Tuple[str, List[str], str]:
        """Scan a directory recursively for all supported media files."""
        all_files: List[str] = []
        for root, _, filenames in os.walk(directory):
            for fname in sorted(filenames):
                fpath = os.path.join(root, fname)
                if Path(fname).suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
                    all_files.append(os.path.abspath(fpath))

        images = [f for f in all_files if Path(f).suffix.lower() in IMAGE_EXTENSIONS]
        videos = [f for f in all_files if Path(f).suffix.lower() in VIDEO_EXTENSIONS]

        if not all_files:
            logger.warning(f"Directory '{directory}' contains no supported media files.")
            return SourceKind.BATCH_MIXED, [], f"Directory: {directory} (empty)"

        kind = (
            SourceKind.BATCH_IMAGES if not videos else
            SourceKind.BATCH_VIDEOS if not images else
            SourceKind.BATCH_MIXED
        )
        return (
            kind,
            all_files,
            f"Directory '{os.path.basename(directory)}': {len(images)} image(s), {len(videos)} video(s)"
        )

    @staticmethod
    def _probe_file_type(path: str) -> str:
        """
        Attempt to auto-detect file type using robust image reading and OpenCV.
        Returns SourceKind.IMAGE, SourceKind.VIDEO, or SourceKind.UNKNOWN.
        """
        try:
            from src.video_pipeline import read_image_robust
            img = read_image_robust(path)
            if img is not None and img.size > 0:
                return SourceKind.IMAGE
            cap = cv2.VideoCapture(path)
            if cap.isOpened():
                ret, _ = cap.read()
                cap.release()
                if ret:
                    return SourceKind.VIDEO
        except Exception:
            pass
        return SourceKind.UNKNOWN

    @staticmethod
    def get_suggested_output_path(source_path: str, output_dir: str, suffix: str = "_annotated") -> str:
        """
        Derives an appropriate output file path for a given input file.

        Args:
            source_path: Path to the input file.
            output_dir: Directory to write output to.
            suffix: Suffix to append before extension.

        Returns:
            Absolute output file path.
        """
        base = os.path.splitext(os.path.basename(source_path))[0]
        ext = os.path.splitext(source_path)[1].lower()

        # Always output as standard formats
        if ext in IMAGE_EXTENSIONS:
            out_ext = ".jpg"
        else:
            out_ext = ".mp4"

        return os.path.abspath(os.path.join(output_dir, f"{base}{suffix}{out_ext}"))

    @staticmethod
    def describe_extensions() -> str:
        """Returns a human-readable summary of all supported extensions."""
        img_exts = ", ".join(sorted(IMAGE_EXTENSIONS))
        vid_exts = ", ".join(sorted(VIDEO_EXTENSIONS))
        return (
            f"Supported image formats: {img_exts}\n"
            f"Supported video formats: {vid_exts}\n"
            f"Supported streams: rtsp://, rtmp://, http://, https://"
        )
