"""Local Streamlit UI for DICOM PIQE analysis."""

from __future__ import annotations

import csv
import hashlib
from io import StringIO

import numpy as np
import streamlit as st

from dicom_piqe import analyze_frame, has_voi_transform, read_header


st.set_page_config(page_title="DICOM PIQE解析", page_icon="🩻", layout="wide")
st.title("DICOM画像のPIQE解析")
st.caption("DICOM画像をローカルで読み込み、選択したフレームのPIQEスコアと空間マスクを表示します。")

st.info(
    "画像データはこのPC上で処理し、アプリから外部へ送信・保存しません。"
    "PIQEは一般画像向けの知覚品質指標です。臨床診断や撮影装置の合否判定には使用しないでください。",
    icon="🔒",
)

uploaded = st.file_uploader(
    "DICOMファイルを選択",
    type=["dcm", "dicom"],
    help="非圧縮DICOMはそのまま読み込みます。圧縮形式には追加コーデックが必要な場合があります。",
)

if uploaded is None:
    st.markdown(
        """
        **使い方**

        1. DICOM画像（`.dcm` / `.dicom`）を選択します。
        2. マルチフレーム画像では解析するフレームを選びます。
        3. 表示ウィンドウを選び、「PIQEを計算」を押します。

        PIQEは0〜100のスコアで、**低いほど知覚上の画質が良い**ことを示します。
        """
    )
    st.stop()

file_bytes = uploaded.getvalue()
file_digest = hashlib.sha256(file_bytes).hexdigest()
try:
    header = read_header(file_bytes)
except Exception as exc:
    st.error(f"DICOMヘッダーを読めませんでした: {exc}")
    st.stop()

frame_count = max(1, int(getattr(header, "NumberOfFrames", 1)))
if frame_count > 1:
    selected_frame = st.number_input(
        "解析するフレーム番号（1始まり）",
        min_value=1,
        max_value=frame_count,
        value=1,
        step=1,
    )
else:
    selected_frame = 1

photometric = str(getattr(header, "PhotometricInterpretation", ""))
is_color = int(getattr(header, "SamplesPerPixel", 1)) > 1 or photometric == "PALETTE COLOR"
has_voi = has_voi_transform(header) and not is_color
display_options = ["自動ウィンドウ（1–99パーセンタイル）", "フルレンジ"]
if has_voi:
    display_options.insert(0, "DICOM VOI LUT / Window")
display_mode = st.radio(
    "PIQEに渡す表示変換",
    display_options,
    horizontal=True,
    help="PIQEは表示用の8-bit画像に対して計算します。DICOMのVOI設定があれば通常はそれを使います。",
)

if st.button("PIQEを計算", type="primary"):
    try:
        with st.spinner("DICOMフレームを解析しています…"):
            result = analyze_frame(
                file_bytes,
                frame_index=int(selected_frame) - 1,
                display_mode=display_mode,
            )
        st.session_state["piqe_result"] = result
        st.session_state["piqe_frame"] = int(selected_frame)
        st.session_state["piqe_file_digest"] = file_digest
        st.session_state["piqe_display_mode"] = display_mode
    except Exception as exc:
        st.session_state.pop("piqe_result", None)
        st.error(f"解析できませんでした: {exc}")

result = st.session_state.get("piqe_result")
if st.session_state.get("piqe_file_digest") != file_digest:
    result = None
if st.session_state.get("piqe_display_mode") != display_mode:
    result = None
if result is None:
    if "piqe_result" in st.session_state:
        st.info("画像または表示変換が変わりました。新しい条件でPIQEを計算してください。")
    st.stop()

if st.session_state.get("piqe_frame") != int(selected_frame):
    st.warning("フレーム番号を変更した場合は、もう一度「PIQEを計算」を押してください。")
    st.stop()

st.divider()
score_col, method_col = st.columns([1, 2])
score_col.metric("PIQEスコア", f"{result.score:.2f}", help="0〜100。低いほど知覚上の画質が良い指標です。")
method_col.write(f"**表示変換:** {result.display_method}")
method_col.write(f"**フレーム:** {int(selected_frame)} / {frame_count}")

tab_result, tab_metadata, tab_about = st.tabs(["画像とマスク", "画像メタデータ", "PIQEについて"])
with tab_result:
    st.image(result.display_image, caption="PIQE計算に使用したグレースケール画像", clamp=True, use_container_width=True)

    def overlay_mask(mask: np.ndarray, color: tuple[int, int, int]) -> np.ndarray:
        base = np.repeat(result.display_image[..., None], 3, axis=2).astype(np.float32)
        if mask.shape != result.display_image.shape:
            return base.astype(np.uint8)
        tint = np.asarray(color, dtype=np.float32)
        base[mask] = base[mask] * 0.45 + tint * 0.55
        return np.clip(base, 0, 255).astype(np.uint8)

    mask_cols = st.columns(3)
    masks = [
        ("空間活性領域", result.activity_mask, (0, 210, 255)),
        ("目立つアーティファクト", result.artifact_mask, (255, 145, 0)),
        ("ノイズ領域", result.noise_mask, (255, 40, 70)),
    ]
    for col, (label, mask, color) in zip(mask_cols, masks, strict=True):
        col.image(overlay_mask(mask, color), caption=label, use_container_width=True)
        col.caption(f"画像内割合: {100.0 * float(mask.mean()):.2f}%")

    report = StringIO()
    writer = csv.writer(report)
    writer.writerow(["metric", "value"])
    writer.writerow(["piqe_score", f"{result.score:.4f}"])
    writer.writerow(["frame_number", int(selected_frame)])
    writer.writerow(["display_method", result.display_method])
    for key, value in result.metadata.items():
        writer.writerow([key, value])
    writer.writerow(["activity_mask_percent", f"{100.0 * float(result.activity_mask.mean()):.4f}"])
    writer.writerow(["artifact_mask_percent", f"{100.0 * float(result.artifact_mask.mean()):.4f}"])
    writer.writerow(["noise_mask_percent", f"{100.0 * float(result.noise_mask.mean()):.4f}"])
    st.download_button(
        "解析結果をCSVで保存",
        data=report.getvalue().encode("utf-8-sig"),
        file_name="dicom_piqe_result.csv",
        mime="text/csv",
    )

with tab_metadata:
    st.caption("患者氏名・IDなどの個人識別情報は表示しません。")
    st.dataframe(
        [{"項目": key, "値": value} for key, value in result.metadata.items()],
        hide_index=True,
        use_container_width=True,
    )

with tab_about:
    st.markdown(
        """
        PIQE（Perception-based Image Quality Evaluator）は、参照画像を必要としない
        画質指標です。16×16画素ブロックの空間活性や、目立つアーティファクト・ノイズを
        評価し、0〜100のスコアと領域マスクを返します。スコアが低いほど知覚上の画質が
        良いとされます。

        このアプリはPIQEをDICOMの表示用画像に適用します。結果は選択した表示変換に
        依存し、画像診断や医学的な品質保証を行うものではありません。
        """
    )
