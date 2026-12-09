"""DICOM frame preparation and PIQE calculation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Any

import numpy as np
import pydicom
from pydicom.pixels import apply_color_lut, apply_modality_lut, apply_voi_lut
from pypiqe import piqe


@dataclass(frozen=True)
class PreparedFrame:
    display_image: np.ndarray
    score: float
    activity_mask: np.ndarray
    artifact_mask: np.ndarray
    noise_mask: np.ndarray
    metadata: dict[str, str | int]
    display_method: str


def read_header(file_bytes: bytes) -> pydicom.dataset.FileDataset:
    """Read DICOM metadata without decoding or retaining its pixel data."""
    return pydicom.dcmread(BytesIO(file_bytes), stop_before_pixels=True)


def _uint8_window(
    image: np.ndarray,
    *,
    percentiles: tuple[float, float] | None = None,
) -> np.ndarray:
    values = np.asarray(image, dtype=np.float64)
    finite = np.isfinite(values)
    if not finite.any():
        raise ValueError("画素データに有限値がありません。")

    finite_values = values[finite]
    if percentiles is None:
        low = float(finite_values.min())
        high = float(finite_values.max())
    else:
        low, high = (float(v) for v in np.percentile(finite_values, percentiles))

    if high <= low:
        return np.zeros(values.shape, dtype=np.uint8)

    scaled = np.clip((values - low) * (255.0 / (high - low)), 0.0, 255.0)
    scaled[~finite] = 0
    return np.rint(scaled).astype(np.uint8)


def _frame_pixels(dataset: pydicom.dataset.FileDataset, frame_index: int) -> np.ndarray:
    pixel_array = np.asarray(dataset.pixel_array)
    frame_count = int(getattr(dataset, "NumberOfFrames", 1))
    samples_per_pixel = int(getattr(dataset, "SamplesPerPixel", 1))

    if frame_index < 0 or frame_index >= frame_count:
        raise ValueError("指定したフレーム番号がDICOMの範囲外です。")

    if frame_count > 1:
        if pixel_array.ndim < 3 or pixel_array.shape[0] != frame_count:
            raise ValueError("マルチフレームDICOMの画素配列を解釈できません。")
        pixel_array = pixel_array[frame_index]

    if samples_per_pixel == 1 and str(getattr(dataset, "PhotometricInterpretation", "")) == "PALETTE COLOR":
        pixel_array = apply_color_lut(pixel_array, dataset)

    return np.asarray(pixel_array)


def _display_image(
    dataset: pydicom.dataset.FileDataset,
    pixels: np.ndarray,
    display_mode: str,
) -> tuple[np.ndarray, str]:
    photometric = str(getattr(dataset, "PhotometricInterpretation", ""))
    samples_per_pixel = int(getattr(dataset, "SamplesPerPixel", 1))
    is_color = samples_per_pixel > 1 or photometric == "PALETTE COLOR"

    if is_color:
        if pixels.ndim != 3 or pixels.shape[-1] < 3:
            raise ValueError("カラーDICOMの画素配列はRGBとして解釈できません。")
        rgb = _uint8_window(pixels[..., :3])
        gray = np.rint(
            rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
        ).astype(np.uint8)
        return gray, "カラーを輝度画像に変換（フルレンジ）"

    if pixels.ndim != 2:
        raise ValueError("PIQEには2次元のグレースケール画像が必要です。")

    modality_pixels = np.asarray(apply_modality_lut(pixels, dataset), dtype=np.float64)
    has_voi = "VOILUTSequence" in dataset or (
        "WindowCenter" in dataset and "WindowWidth" in dataset
    )

    if display_mode == "DICOM VOI LUT / Window" and has_voi:
        try:
            display = _uint8_window(apply_voi_lut(modality_pixels, dataset, index=0))
            method = "DICOM VOI LUT / Window"
        except (ValueError, TypeError, IndexError):
            display = _uint8_window(modality_pixels, percentiles=(1, 99))
            method = "自動ウィンドウ（1–99パーセンタイル、VOI適用不可のため）"
    elif display_mode == "フルレンジ":
        display = _uint8_window(modality_pixels)
        method = "フルレンジ"
    else:
        display = _uint8_window(modality_pixels, percentiles=(1, 99))
        method = "自動ウィンドウ（1–99パーセンタイル）"

    if photometric == "MONOCHROME1":
        display = 255 - display
        method += "、MONOCHROME1反転"

    return display, method


def analyze_frame(
    file_bytes: bytes,
    *,
    frame_index: int = 0,
    display_mode: str = "DICOM VOI LUT / Window",
) -> PreparedFrame:
    """Decode, display-normalize, and calculate PIQE for one DICOM frame."""
    dataset = pydicom.dcmread(BytesIO(file_bytes), force=False)
    if "PixelData" not in dataset:
        raise ValueError("このDICOMには画像のPixel Dataがありません。")

    pixels = _frame_pixels(dataset, frame_index)
    display_image, method = _display_image(dataset, pixels, display_mode)
    rows, columns = display_image.shape
    if rows < 16 or columns < 16:
        raise ValueError("PIQE解析には縦横それぞれ16ピクセル以上が必要です。")
    if rows * columns > 20_000_000:
        raise ValueError("画像が大きすぎます（上限: 2,000万画素）。")

    if int(display_image.max(initial=0)) == 0:
        score = 100.0
        activity = np.zeros(display_image.shape, dtype=bool)
        artifacts = np.zeros(display_image.shape, dtype=bool)
        noise = np.zeros(display_image.shape, dtype=bool)
    else:
        score, activity, artifacts, noise = piqe(display_image)
        score = float(score)
        if not np.isfinite(score):
            raise ValueError("PIQEの計算結果が有限値になりませんでした。")

    transfer_syntax = "不明"
    if getattr(dataset, "file_meta", None) is not None:
        transfer_syntax = str(
            getattr(dataset.file_meta, "TransferSyntaxUID", "不明")
        )

    metadata: dict[str, str | int] = {
        "Rows": rows,
        "Columns": columns,
        "Frames": int(getattr(dataset, "NumberOfFrames", 1)),
        "Modality": str(getattr(dataset, "Modality", "不明")),
        "Photometric interpretation": str(
            getattr(dataset, "PhotometricInterpretation", "不明")
        ),
        "Bits stored": int(getattr(dataset, "BitsStored", 0)),
        "Transfer syntax": transfer_syntax,
    }

    return PreparedFrame(
        display_image=display_image,
        score=score,
        activity_mask=np.asarray(activity, dtype=bool)[:rows, :columns],
        artifact_mask=np.asarray(artifacts, dtype=bool)[:rows, :columns],
        noise_mask=np.asarray(noise, dtype=bool)[:rows, :columns],
        metadata=metadata,
        display_method=method,
    )


def has_voi_transform(dataset: Any) -> bool:
    return "VOILUTSequence" in dataset or (
        "WindowCenter" in dataset and "WindowWidth" in dataset
    )
