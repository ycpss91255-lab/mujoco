# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md)

ROS 2 Jazzy と MuJoCo 3.12.0 の開発コンテナです。stream ステージは物理演算を行い、同じ HTTP/WebSocket ポートでモデルのアセットと状態を配信します。ブラウザ側のビューアは WASM で同じ MJCF を読み込み、受信した状態を描画します。

## 実行

```bash
just docker setup apply
just docker build
just docker run -t stream
```

`devel` は開発用シェル、`gui` は X11 経由の MuJoCo simulate、`headless` は画面表示なしの物理演算、`stream` はアセットと状態の配信を提供します。

## 配信設定

既定のモデルは同梱の振り子です。変換済みの MJCF を `models/` に配置し、`MJ_MODEL` で入口ファイルを指定します。依存ファイルは入口ファイルのディレクトリ内に置きます。

`MJ_WS_PORT` の既定値は 9010、`MJ_WS_RATE_HZ` の既定値は 60（1–1000 の整数）です。`MJ_WS_AUTH_KEY` は WebSocket の最初のメッセージで使う認証キーです。`MJ_ROS=1` にすると `/clock` と `/joint_states` を配信します。ビューアの接続先は `ws://SIM_HOST:9010/ws` です。

[プロトコル](PROTOCOL.md)、[テスト](test/TEST.md)、[変更履歴](changelog/CHANGELOG.md)、[組織設定](ORG_SETUP.md)を参照してください。

## PR チェックリスト

`bash script/ci/record_demo.sh` をローカルで実行して結果を録画します。PR を作成するときは `gh pr create --attach .demo-artifacts/demo.mp4`、更新するときは `gh pr edit --attach .demo-artifacts/demo.mp4` で MP4 を添付します。PR 本文に `./demo.mp4` を記載してください。[録画手順](test/TEST.md)を参照してください。
