# Shorts TOP5 Generator

![CI](https://github.com/xgyazzz/shorts-top5-generator/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Automated-007808?logo=ffmpeg&logoColor=white)

YouTube Shorts で伸びている **「TOP5 ランキング量産テンプレ型（9:16 縦長）」** の動画を、コマンド一発で自動生成する Python + FFmpeg ツールです。

---

## 解決する課題（Why）

TOP5 ランキング形式のショート動画は、1本作るだけでも以下のような定型作業が毎回発生し、手作業の編集ソフトだと1本あたり2〜3時間ほどかかります。

- 横長映像の縦長（9:16）ズームクロップと位置調整
- 5位〜1位それぞれの上部見出し・王冠付き順位リスト・実況テロップの配置
- 衝撃の瞬間を切り出したスローモーション・リプレイ演出
- AIナレーションの生成、切り替え効果音（SE）、BGMの音量バランス調整

これらをすべて **JSON設定 or フォルダ投入だけで全自動レンダリング** できるようにしたのが本プロジェクトです。

---

## 主な機能

- **TOP5 縦長レイアウト自動合成（1080×1920 / 30fps）**
  - 上部黒帯の固定見出し（白＋黄色強調）
  - 左上の王冠付き 1〜5 順位リスト（5位から順にラベルが解放・ハイライト）
  - 下部の実況テロップ（背景の黒箱を排した太黒縁取り＋ドロップシャドウ仕様）
- **0.5倍速スローモーション・リプレイ対応**
  - 指定した見どころ区間をスロー再生し、右上の `● REPLAY 0.5x` バッジ・専用テロップ・リプレイ効果音を自動付与
- **自動ハイライト切り出し（`auto_build.py`）**
  - `my_clips/` に動画ファイルを5本入れるだけで、1fps フレーム差分から最も動きが大きい瞬間を自動検出して約10秒ずつ切り出し
- **テーマ別プリセット対応**
  - `--theme default`（衝撃の瞬間 TOP5）
  - `--theme aori`（ヤバいあおり運転 TOP5）
  - `--theme kamikaihi`（奇跡の神回避 TOP5）
- **音声・BGMの全自動合成**
  - Microsoft Edge-TTS による自然な日本語ナレーション（ネットワーク障害時は Windows SAPI5 へ自動フォールバック）
  - 順位切り替えSE・1位SE・リプレイSE・緊張感のあるダークパルスBGMをプログラムで自動生成（プロジェクト直下に `bgm.mp3` を置けば任意のBGMに差し替え可能）

---

## こだわりの設計ポイント

1. **映像を邪魔しない高透過オーバーレイ設計**
   - 字幕の後ろに大きな黒い箱を置かず、太い黒縁取り＋ドロップシャドウで視認性と映像の見やすさを両立。順位リストやリプレイバッジも高透過に抑えています。
2. **Pillow 透過PNG + FFmpeg 合成によるズレゼロの日本語レイアウト**
   - 環境依存で崩れやすい FFmpeg `drawtext` を使わず、Pillow で 1080×1920 の透過PNGを高精細レンダリングして合成しています。
3. **モジュール分離とCIテスト**
   - `src/renderer.py`（描画）・`src/audio.py`（音声/BGM/TTS）・`src/builder.py`（動画結合）・`src/auto_highlight.py`（動き検出）を分離し、GitHub Actions 上で `pytest` を自動実行しています。

---

## 技術スタック

- **言語**：Python 3.11+
- **動画処理**：FFmpeg（`imageio-ffmpeg` 同梱バイナリ使用のため別途インストール不要）
- **画像・テロップ描画**：Pillow（PIL）
- **音声合成**：Edge-TTS（`ja-JP-KeitaNeural` 等） / Windows SAPI5 フォールバック
- **テスト・CI**：pytest / GitHub Actions

---

## ローカルでのセットアップ・使い方

### 1. インストール

```bash
git clone https://github.com/xgyazzz/shorts-top5-generator.git
cd shorts-top5-generator
pip install -r requirements.txt
```

### 2. フォルダ投入で自動生成する（一番かんたん）

`my_clips/` フォルダに好きな動画ファイル（`.mp4` / `.webm` / `.mov` 等）を5本入れ（ファイル名昇順で5位→1位）、テーマを選んで実行します。

```bash
# 通常版（衝撃の瞬間 TOP5）
python auto_build.py

# あおり運転 TOP5 テーマ
python auto_build.py --theme aori -o out_aori.mp4

# 奇跡の神回避 TOP5 テーマ
python auto_build.py --theme kamikaihi -o out_kamikaihi.mp4
```

### 3. JSON設定で秒数・クロップ・テロップを細かく指定する

`templates/` にあるひな型（`theme_aori_top5.json` / `theme_kamikaihi_top5.json` / `demo_wikimedia.json`）をコピーして編集し、以下を実行します。

```bash
python build_top5.py templates/theme_aori_top5.json -o out_custom.mp4
```

### 4. テストの実行

```bash
pytest -v
```

---

## ライセンス・利用上の注意

本ツールを使って作成した動画を公開する場合は、使用する動画素材・BGMの著作権および各プラットフォームの利用規約を遵守してください。
