# DICOM PIQE Viewer

ローカルPCでDICOM画像を表示し、選択したフレームのPIQEスコアと領域マスクを確認するStreamlitアプリです。

## 起動

この作業環境ではPython 3.14.10と依存パッケージを `.venv` に準備済みです。PowerShellでこのフォルダーを開いて起動します。

```powershell
.\.venv\Scripts\python.exe main.py
```

別のPCにクローンした場合は、Python 3.14を用意してから次を実行します。

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[compressed]"
.\.venv\Scripts\python.exe main.py
```

ブラウザーで `http://127.0.0.1:PORT` を開きます。アプリはローカルPCからのみアクセス可能です。DICOMファイルはメモリ上で処理し、アプリから外部へ送信・保存しません。

## 操作

1. `.dcm` または `.dicom` ファイルを選択します。
2. マルチフレーム画像では解析するフレームを選びます。
3. DICOMのVOI LUT / Window、1–99パーセンタイル自動ウィンドウ、またはフルレンジを選びます。
4. **PIQEを計算**を押します。

結果にはPIQEスコア、入力表示画像、空間活性・アーティファクト・ノイズのマスク、CSV出力が含まれます。患者氏名やIDは画面・CSVに表示しません。

## PIQEスコアについて

PIQEは参照画像なしで画像の知覚品質を評価する指標です。スコアは0〜100で、低いほど知覚上の画質が良いことを示します。数値は表示変換やウィンドウ設定によって変わります。

この指標は一般画像の知覚品質を対象とし、臨床診断、病変検出、撮影装置の合否判定のための検証済み基準ではありません。医療上の判断には使用しないでください。

PIQEは [pypiqe](https://pypi.org/project/pypiqe/) を使用し、DICOMの画素データとVOI変換は [pydicom](https://pydicom.github.io/pydicom/stable/) を使用します。

## Windows向けポータブル版の作成

Windows x64上で次を実行すると、Pythonの事前インストールが不要な配布ZIPを `dist/` に作成します。

```powershell
python -m pip install -e ".[compressed]" pyinstaller
python packaging\build_windows.py
```

配布するのは `dist\DICOM-Piqe-Viewer-Windows-x64.zip` です。受け取った人はZIPを展開し、`DICOM PIQE Viewer\DICOM PIQE Viewer.exe` を起動します。初回起動時にブラウザーで `http://127.0.0.1:PORT` が開きます。

このビルド手順はWindows x64用です。macOSやLinux用の実行ファイルは各OS上で別途ビルドする必要があります。

## License

This project is distributed under the [MIT License](LICENSE).
