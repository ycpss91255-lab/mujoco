# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md)

ROS 2 Jazzy と MuJoCo 3.12.0 の開発コンテナです。stream ステージは物理演算を行い、同じ HTTP/WebSocket ポートでモデルのアセットと状態を配信します。ブラウザ側のビューアは WASM で同じ MJCF を読み込み、受信した状態を描画します。

## 実行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

`devel` は開発用シェル、`gui` は X11 経由の MuJoCo simulate、`headless` は画面表示なしの物理演算、`stream` はアセットと状態の配信を提供します。

`gui`、`headless`、`stream` のコンテナは起動後に待機します。上の exec コマンドでシミュレーションを開始し、`http://127.0.0.1:5174/` を開きます。`just docker stop` でコンテナとビューアを削除します。

チェックアウトごとに独立したイメージと Compose プロジェクトを作成できます。同じホストで複数起動する場合は、ストリームとビューアのポート、および ROS の `ROS_DOMAIN_ID` を分けます。`setup.mujoco_sample.toml` で `sim_asset/` を読み取り専用でマウントし、`MJ_MODEL` を `MODEL_PATH` から検索できます。ROS のログは `ros/log/` に保存されます。

## 配信設定

既定のモデルは同梱の振り子です。変換済みの MJCF を `models/` に配置し、`MJ_MODEL` で入口ファイルを指定します。依存ファイルは入口ファイルのディレクトリ内に置きます。

`MJ_WS_PORT` の既定値は 9010、`MJ_WS_RATE_HZ` の既定値は 60（1–1000 の整数）です。`MJ_WS_AUTH_KEY` は WebSocket の最初のメッセージで使う認証キーです。`MJ_ROS=1` にすると `/clock` と `/joint_states` を配信します。ビューアの接続先は `ws://SIM_HOST:9010/ws` です。

[プロトコル](PROTOCOL.md)、[テスト](test/TEST.md)、[変更履歴](changelog/CHANGELOG.md)、[組織設定](ORG_SETUP.md)を参照してください。

`config/host.yaml.example` を `config/host.yaml` にコピーし、ブラウザ接続先、ポート、更新頻度、認証キーを設定します。`.env.local` でシミュレーションの設定を上書きできます。`MJ_VIEWER_IMAGE` でローカルのビューアイメージを指定し、`MJ_SKIP_STREAM_POST_RUN=1` でビューアの起動を省略できます。

## PR チェックリスト

`bash script/ci/record_demo.sh` をローカルで実行して結果を録画します。PR を作成するときは `gh pr create --attach .demo-artifacts/demo.mp4`、更新するときは `gh pr edit --attach .demo-artifacts/demo.mp4` で MP4 を添付します。PR 本文に `./demo.mp4` を記載してください。[録画手順](test/TEST.md)を参照してください。
