"""
Centralized Video Pipeline and Frame Geometry Transformation Utility.

Manages 3-tier resolution decoupling:
1. Original Resolution: Native camera / video stream resolution for archival and saving.
2. Inference Resolution: Normalized, letterboxed frame for deep learning models.
3. Display Resolution: Screen-adaptive canvas preserving exact aspect ratios without distortion.

Provides coordinate bidirectional mapping between inference space and original frame space.
"""

from typing import Tuple, List, Dict, Any, Optional, Union
import cv2
import numpy as np


# Try registering HEIF/HEIC support for modern smartphone camera photos
try:
    import pi_heif
    pi_heif.register_heif_opener()
except Exception:
    pass


class FrameTransformationMeta:
    """
    Stores scaling factor and padding offsets from letterbox transformation.
    Allows exact inversion of bounding boxes and polygon coordinates back to original frame space.
    """
    def __init__(
        self,
        orig_w: int,
        orig_h: int,
        target_w: int,
        target_h: int,
        scale: float,
        pad_x: int,
        pad_y: int
    ):
        self.orig_w = orig_w
        self.orig_h = orig_h
        self.target_w = target_w
        self.target_h = target_h
        self.scale = scale
        self.pad_x = pad_x
        self.pad_y = pad_y

    def __repr__(self) -> str:
        return (f"FrameTransformationMeta(orig={self.orig_w}x{self.orig_h}, "
                f"target={self.target_w}x{self.target_h}, scale={self.scale:.4f}, "
                f"pad=({self.pad_x}, {self.pad_y}))")


def letterbox_frame(
    frame: np.ndarray,
    target_size: Union[int, Tuple[int, int]] = 640,
    fill_color: Tuple[int, int, int] = (114, 114, 114),
    auto_stride: int = 32
) -> Tuple[np.ndarray, FrameTransformationMeta]:
    """
    Resizes and pads an image with letterbox borders to a target size while preserving aspect ratio.

    Args:
        frame: OpenCV BGR NumPy array (H, W, 3).
        target_size: Integer (e.g. 640) or (target_w, target_h).
        fill_color: BGR border fill color (default 114 neutral gray).
        auto_stride: Multiple of stride for convolutional models (default 32).

    Returns:
        Tuple of (letterboxed_frame, transformation_meta)
    """
    h, w = frame.shape[:2]
    if isinstance(target_size, int):
        target_w, target_h = target_size, target_size
    else:
        target_w, target_h = target_size

    # Calculate uniform scale factor
    scale = min(float(target_w) / float(w), float(target_h) / float(h))
    new_unpad_w = int(round(w * scale))
    new_unpad_h = int(round(h * scale))

    # Calculate padding offsets
    dw = target_w - new_unpad_w
    dh = target_h - new_unpad_h

    # Divide padding evenly across sides
    pad_left = int(round(dw / 2.0 - 0.1))
    pad_right = dw - pad_left
    pad_top = int(round(dh / 2.0 - 0.1))
    pad_bottom = dh - pad_top

    # Resize image preserving aspect ratio
    if (w, h) != (new_unpad_w, new_unpad_h):
        resized = cv2.resize(frame, (new_unpad_w, new_unpad_h), interpolation=cv2.INTER_LINEAR)
    else:
        resized = frame

    # Add border padding
    letterboxed = cv2.copyMakeBorder(
        resized, pad_top, pad_bottom, pad_left, pad_right,
        cv2.BORDER_CONSTANT, value=fill_color
    )

    meta = FrameTransformationMeta(
        orig_w=w,
        orig_h=h,
        target_w=target_w,
        target_h=target_h,
        scale=scale,
        pad_x=pad_left,
        pad_y=pad_top
    )
    return letterboxed, meta


def restore_coordinates(
    coords: Union[List[float], Tuple[float, float]],
    meta: FrameTransformationMeta
) -> Tuple[float, float]:
    """
    Transforms a single (x, y) point from letterboxed inference space back to native frame space.

    Args:
        coords: (x, y) in letterboxed image.
        meta: FrameTransformationMeta from letterbox_frame().

    Returns:
        (orig_x, orig_y) clipped to original frame boundaries.
    """
    x, y = coords[:2]
    orig_x = (x - meta.pad_x) / meta.scale
    orig_y = (y - meta.pad_y) / meta.scale

    orig_x = max(0.0, min(float(meta.orig_w - 1), orig_x))
    orig_y = max(0.0, min(float(meta.orig_h - 1), orig_y))
    return orig_x, orig_y


def transform_detection_boxes(
    boxes: List[List[float]],
    meta: FrameTransformationMeta
) -> List[List[float]]:
    """
    Transforms bounding boxes [x1, y1, x2, y2] from letterboxed space to original frame space.

    Args:
        boxes: List of bounding boxes.
        meta: FrameTransformationMeta.

    Returns:
        List of [x1, y1, x2, y2] mapped to original dimensions.
    """
    transformed = []
    for box in boxes:
        x1, y1 = restore_coordinates((box[0], box[1]), meta)
        x2, y2 = restore_coordinates((box[2], box[3]), meta)
        transformed.append([round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)])
    return transformed


def resize_preserve_aspect(
    frame: np.ndarray,
    max_dim: int = 1280
) -> Tuple[np.ndarray, float]:
    """
    Scales a frame down proportionally so its largest dimension is at most max_dim.
    Never upscales. Does not pad.

    Args:
        frame: OpenCV BGR NumPy array.
        max_dim: Maximum allowed width or height in pixels.

    Returns:
        Tuple of (resized_frame, scale_factor)
    """
    h, w = frame.shape[:2]
    major = max(w, h)
    if major <= max_dim:
        return frame, 1.0

    scale = float(max_dim) / float(major)
    target_w = int(round(w * scale))
    target_h = int(round(h * scale))
    resized = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)
    return resized, scale


def fit_frame_to_display(
    frame: np.ndarray,
    max_display_w: int = 1440,
    max_display_h: int = 850
) -> Tuple[np.ndarray, float]:
    """
    Scales frame to fit within user screen dimensions while strictly preserving aspect ratio.
    Works seamlessly for landscape (e.g. 16:9, 21:9), 4K UHD, square, and portrait (e.g. 9:16) videos.

    Args:
        frame: OpenCV BGR frame.
        max_display_w: Maximum screen width available.
        max_display_h: Maximum screen height available.

    Returns:
        Tuple of (display_frame, scale_factor)
    """
    h, w = frame.shape[:2]
    scale_w = float(max_display_w) / float(w)
    scale_h = float(max_display_h) / float(h)
    scale = min(1.0, scale_w, scale_h)

    if scale >= 0.999:
        return frame, 1.0

    disp_w = int(round(w * scale))
    disp_h = int(round(h * scale))
    disp_frame = cv2.resize(frame, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
    return disp_frame, scale


def get_video_properties(cap: cv2.VideoCapture) -> Dict[str, Any]:
    """
    Extracts complete technical metadata from an OpenCV VideoCapture stream.
    Safely handles corrupt headers, streams with unknown lengths, and unusual aspect ratios.

    Args:
        cap: Opened cv2.VideoCapture instance.

    Returns:
        Dictionary of video properties.
    """
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0.0 or fps != fps or np.isnan(fps):
        fps = 30.0

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames < 0:
        total_frames = 0  # Stream or live camera with unknown count

    # Determine orientation and aspect ratio
    aspect_ratio = round(float(w) / float(max(1, h)), 3)
    if aspect_ratio >= 1.2:
        orientation = "LANDSCAPE"
    elif aspect_ratio <= 0.85:
        orientation = "PORTRAIT"
    else:
        orientation = "SQUARE"

    # Read FourCC code
    fourcc_int = int(cap.get(cv2.CAP_PROP_FOURCC))
    fourcc_str = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)])

    return {
        "width": w,
        "height": h,
        "fps": round(fps, 2),
        "total_frames": total_frames,
        "aspect_ratio": aspect_ratio,
        "orientation": orientation,
        "fourcc": fourcc_str
    }


def create_robust_video_writer(
    output_path: str,
    fps: float,
    width: int,
    height: int
) -> Tuple[Optional[cv2.VideoWriter], str]:
    """
    Creates an OpenCV VideoWriter with automatic codec fallback cascade:
    1. 'avc1' (H.264 - universally playable in modern web browsers and Windows)
    2. 'mp4v' (Standard MPEG-4 Part 2)
    3. 'XVID' (Fallback AVI compatible)

    Args:
        output_path: Target video file path.
        fps: Target framerate.
        width: Frame width.
        height: Frame height.

    Returns:
        Tuple of (cv2.VideoWriter or None, chosen_codec_string)
    """
    codecs_to_try = [
        ("avc1", cv2.VideoWriter_fourcc(*"avc1")),
        ("mp4v", cv2.VideoWriter_fourcc(*"mp4v")),
        ("XVID", cv2.VideoWriter_fourcc(*"XVID"))
    ]

    for name, fourcc in codecs_to_try:
        try:
            writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            if writer.isOpened():
                return writer, name
        except Exception:
            continue

    return None, "FAILED"


def read_image_robust(image_path: str) -> Optional[np.ndarray]:
    """
    Robust image loader that:
    1. Supports arbitrary Unicode/non-ASCII file paths on Windows (using binary buffer decoding).
    2. Automatically corrects EXIF orientation (e.g. mobile smartphone camera captures).
    3. Handles RGBA/grayscale by normalizing to BGR 3-channel format.
    4. Gracefully falls back to cv2.imdecode and cv2.imread.

    Args:
        image_path: File path to image.

    Returns:
        np.ndarray in BGR format (H, W, 3) or None if unreadable.
    """
    if not image_path:
        return None

    # Method 1: PIL with EXIF transposition (handles mobile orientation & Unicode paths)
    try:
        from PIL import Image, ImageOps
        with Image.open(image_path) as pil_img:
            # Auto-orient based on EXIF tag 274
            pil_img = ImageOps.exif_transpose(pil_img)
            # Convert to RGB if palette, grayscale, or RGBA
            if pil_img.mode != "RGB":
                pil_img = pil_img.convert("RGB")
            rgb_arr = np.array(pil_img)
            bgr_arr = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
            return bgr_arr
    except Exception:
        pass

    # Method 2: Binary buffer read with cv2.imdecode (bypasses Windows C++ ANSI fopen bug)
    try:
        from pathlib import Path
        raw_bytes = Path(image_path).read_bytes()
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is not None and frame.size > 0:
            return frame
    except Exception:
        pass

    # Method 3: Standard cv2.imread fallback
    try:
        frame = cv2.imread(image_path, cv2.IMREAD_COLOR)
        if frame is not None and frame.size > 0:
            return frame
    except Exception:
        pass

    return None

