# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

MuJoCo 3.12.0 の開発コンテナです。stream ステージは物理演算を行い、同じ HTTP/WebSocket ポートでモデルのアセットと状態を配信します。ブラウザ側のビューアは WASM で同じ MJCF を読み込み、受信した状態を描画します。

<a id="prerequisites"></a>
## 前提条件

ホストに Git、Bash、Python 3、`just`、Compose プラグイン付きの Docker Engine、`curl` をインストールしてください。ストリームとチェックアウトのスモークテスト、ブラウザーの描画テスト、ビューアー録画にはホストの `curl` が必要です。

60 fps を目指す場合は、ハードウェアアクセラレーション対応の WebGL を有効にしたブラウザーを使用してください。ソフトウェア WebGL では描画フレームレートが下がる場合があります。

<a id="release-image"></a>
## リリースイメージ

`v0.1.0-rc1` 以降、リリースタグごとに `stream` イメージを `ghcr.io/ycpss91255-lab/mujoco:<tag>` に公開します。ビルドを固定するには、GitHub リリースノートの完全なイメージ参照を Dockerfile の `FROM` にコピーするか、直接取得してください。下記の `<digest>` は `sha256:` に続く 64 桁の十六進数に置き換えてください。

```sh
docker pull 'ghcr.io/ycpss91255-lab/mujoco@sha256:<digest>'
```

<a id="run"></a>
## 実行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

ストリームイメージは完全な Git コミット SHA を OCI ラベル `org.opencontainers.image.revision` と環境変数 `MUJOCO_REVISION` に記録します。`docker build --target stream` を直接使う場合は、`--build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)"` を渡してください。SHA が未指定または無効な形式の場合、ビルドは失敗します。ラベルと環境変数に記録されるのは `HEAD` のコミットであり、未コミットの変更は反映されません。

`devel` は開発用シェル、`gui` は X11 経由の MuJoCo simulate、`headless` は画面表示なしの物理演算、`stream` はアセットと状態の配信を提供します。

`gui`、`headless`、`stream` のコンテナは起動後に待機します。上の exec コマンドでシミュレーションを開始し、`http://127.0.0.1:5174/` を開きます。`just docker stop` でコンテナとビューアを削除します。

チェックアウトごとに独立したイメージと Compose プロジェクトを作成できます。同じホストで複数起動する場合は、ストリームとビューアのポート、および ROS の `ROS_DOMAIN_ID` を分けます。`setup.mujoco_sample.toml` で `sim_asset/` を読み取り専用でマウントし、`MJ_MODEL` を `MODEL_PATH` から検索できます。ROS のログは `ros/log/` に保存されます。

<a id="scenes-and-drivers"></a>
## シーンとドライバー

```bash
just docker run -t headless -d
just run scene example/models/pendulum/pendulum.xml
# With a detached stream container:
MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
```

対応するステージを先にビルドします。`--driver path.py` には `MjDriver` のサブクラスを一つ定義します。その `MODEL` がコマンドライン引数より優先されます。`setup(model, data)`、`main()`、`shutdown()` は必要に応じて実装し、配信ループはイベントループに制御を返します。SIGINT と SIGTERM は `_should_quit` を設定します。

シーン YAML は絶対パス、`MODEL_PATH` または YAML からの相対パス、`package://pkg/path.xml` に対応します。位置の単位はメートル、RPY の単位は度です。オブジェクトには `count`、`spacing`、`mobility` を指定できます。`variant` は `model.<variant>.xml` を選択します。センサーは MJCF に記述します。生成された MJCF と依存ファイルは一時ディレクトリに保存します。

<a id="python-output"></a>
## Python 出力

`MJ_OUTPUT_MODE=python` は Python コールバックを使用します。`self.output.register(callback, ("rgb", "joint_state"))` で出力を購読します。コンテナ起動前に `.env.local` で `MJ_IO_PLUGIN=module:function` を設定します。プラグインは `setup` の前に `model, data, config` を受け取ります。

加速度計とジャイロの両方を持つサイトは IMU データを出力します。同じサイトに `framequat` がない場合、`orientation` は `None` になります。ROS ブリッジは REP-145 に従い、`orientation_covariance[0] = -1` を設定して姿勢が不明であることを示すべきです。

床のパレットを押すには、[mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) レイヤーで `MJ_IO_PLUGIN=mujoco_ros_io:setup` を指定して倉庫シーンを起動し、別の端末から `/cmd_vel` に前進速度を送ります。 [`warehouse_pushback.yaml`](../example/README.ja.md#warehouse-pushback)

[倉庫のセンサー実測値とコマンド](../example/README.ja.md#warehouse-sensors)

```text
ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46
```

プラグインを指定せずに `MJ_ROS` を未設定または `0` にすると ROS なしで動作します。`MJ_ROS=1` では起動できません。

<a id="stream-configuration"></a>
## 配信設定

既定のモデルは同梱の振り子です。変換済みの MJCF を `models/` に配置し、`MJ_MODEL` で入口ファイルを指定します。依存ファイルは入口ファイルのディレクトリ内に置きます。

| 変数 | 既定値 | 説明 |
| --- | --- | --- |
| `MJ_MODEL` | 同梱の振り子 | MJCF のエントリーファイル |
| `MODEL_PATH` | 空 | MJCF と Scene YAML のアセットを検索するディレクトリ（コロン区切り） |
| `MJ_STREAM` | stream ステージでは `1`、それ以外では `0` | `1` にすると `just run scene` が状態を配信 |
| `MJ_OUTPUT_MODE` | `python` | Python コールバックの出力モード。指定できる値は `python` |
| `MJ_WS_BIND` | IPv4 ループバック | HTTP と WebSocket の待ち受けアドレス。`network.public_ip` を設定すると、バックグラウンド起動時のフックが全 IPv4 インターフェース（`all`）を選択します。この変数に IPv4 アドレスまたは `all` を指定すると優先されます。 |
| `MJ_WS_PORT` | `9010` | HTTP と WebSocket のポート |
| `MJ_WS_RATE_HZ` | `60` | クライアントごとの最大フレームレート（1–1000 の整数） |
| `MJ_WS_AUTH_KEY` | 空 | WebSocket の最初のメッセージで使う認証キー（任意） |
| `MJ_IO_PLUGIN` | 空 | 任意の Python I/O プラグイン (`module:function`) |
| `MJ_WS_HOST` | `127.0.0.1` | `network.public_ip` が未設定の場合にブラウザーが接続するシミュレーターのホスト |
| `SERVE_PORT` | `5174` | ビューアの HTTP ポート |
| `MJ_VIEWER_IMAGE` | `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea` | 実行フックで使うビューアイメージを上書き |
| `MJ_SKIP_STREAM_POST_RUN` | `0` | `1` にするとバックグラウンド配信の起動後フックを省略 |
| `MJ_ALLOW_SHARED_IDENTITY` | `0` | `1` にするとチェックアウトの識別チェックを無効化 |

ビューアの接続先は `ws://SIM_HOST:9010/ws` です。

[プロトコル](PROTOCOL.md)、[テスト](test/TEST.md)、[変更履歴](changelog/CHANGELOG.md)、[組織設定](ORG_SETUP.md)を参照してください。

`config/host.yaml.example` を `config/host.yaml` にコピーし、ブラウザ接続先、ポート、更新頻度、認証キーを設定します。`.env.local` でシミュレーションの設定を上書きできます。`MJ_VIEWER_IMAGE` でローカルのビューアイメージを指定し、`MJ_SKIP_STREAM_POST_RUN=1` でビューアの起動を省略できます。

### 配信のセキュリティ

`MJ_WS_AUTH_KEY` は `/ws` の WebSocket のみを保護します。配信ポートに接続できる人は誰でも、キーなしで `/model/manifest.json` と `/model/{path}` を HTTP で取得できます。

`MJ_WS_BIND=all` または `network.public_ip` で LAN に公開する前に、ファイアウォールでアクセスを制限するか、信頼できるインターフェースだけで待ち受けてください。`MJ_WS_HOST` にループバック以外のアドレスを指定する場合は、`MJ_WS_BIND` または `network.public_ip` も設定してください。省略すると、ビューアは LAN アドレスに接続しようとしますが、配信側はループバックでしか待ち受けません。

ビューアのコンテナはホストのネットワークを使うため、既定では `SERVE_PORT`（`5174`）で全インターフェースからの接続を受け付けます。配信するのはビューアの静的ファイルのみです。JavaScript に設定したキーが含まれるため、このポートへのアクセスも制限してください。

<a id="upstream-distribution"></a>
## MuJoCo 公式配布版との違い

MuJoCo 3.12.0 の公式リリースには物理エンジンとネイティブツールが含まれ、上流では Python バインディングも公開されています。このリポジトリではバージョンを固定した上流 Python パッケージを Ubuntu 24.04 コンテナにインストールします。さらに `mj-up` ランチャー、シーンの組み立てとドライバーのライフサイクル、HTTP/WebSocket による状態配信、独立したブラウザービューアーを提供します。GUI ステージは MuJoCo 3.12.0に含まれる `simulate` を起動します。Python ステージは pip パッケージの `mujoco==3.12.0` を使います。[公式リリース](https://github.com/google-deepmind/mujoco/releases/tag/3.12.0)

ビルドとパッケージの定義 ([Dockerfile](../Dockerfile), [requirements.txt](../requirements.txt)).

<a id="stopping-a-workload"></a>
## ワークロードの停止

`just docker exec -t stream mj-up stream` で起動した場合は、同じ端末で Ctrl-C を押します。TTY が `mj-up` を中断し、コンテナは動作を続けます。`headless` と `gui` も同じ手順で停止できます。

`just run scene` を起動した対話端末で Ctrl-C を押します。端末の監視プロセスがドライバーに SIGTERM を転送します。標準ループは終了してリソースを解放し、バックグラウンドのコンテナは次のシーンに使えます。カスタムループは `_should_quit` を確認して戻る必要があります。非対話端末からワークロードを起動した場合やチェックアウト全体を停止する場合は、そのチェックアウトで `just docker stop` を実行します。ビューアーを含むコンテナが削除されます。

<a id="caches"></a>
## キャッシュ

| キャッシュ | 保存先 | 消去方法 |
| --- | --- | --- |
| Docker ビルドレイヤー | ホスト上の Docker builder のストレージ | `just docker prune --builder` は、既定の `until=24h` フィルターに該当する未使用のビルドキャッシュを削除します。対象は Docker デーモン全体で、他のチェックアウトのキャッシュも含みます。`just docker prune --builder --dry-run` で事前確認できます。 |
| Python バイトコード | インポートしたモジュールと同じ場所の `__pycache__/`。バインドマウント内のモジュールも含みます。 | ワークロードを停止してから、チェックアウト内に生成された `__pycache__/` ディレクトリを削除します。 |
| pytest の状態 | pytest のルートにある `.pytest_cache/`。通常はチェックアウト内です。 | pytest に `--cache-clear` を指定するか、このディレクトリを削除します。 |

イメージのビルド時、Python パッケージは `--no-cache-dir` でインストールされます。シーン YAML の組み立てに使う一時ディレクトリ `mj-scene-*` はドライバーの正常終了時に削除されます。

| 永続マウント | ホスト | コンテナ | 用途と消去方法 |
| --- | --- | --- | --- |
| ROS ログ（永続バインドマウント） | `${WS_PATH}/ros/log` | `~/.ros/log` | コンテナ削除後も ROS ノードのログはホストに残ります。ワークロードの停止後、ホスト側の古いログファイルを削除できます。 |

<a id="physics"></a>
## 物理シミュレーション

[物理シミュレーションの背景](CONTEXT.ja.md)に用語とモデル設定、実行タイミングに関する決定をまとめています。

物理実験は [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) を参照してください。[再現手順](https://github.com/ycpss91255-lab/mujoco_physics_test/blob/main/doc/experiments/REPRODUCE.md)にはドライバー、入力、確認項目を記載しています。

<a id="related-repositories"></a>
## 関連リポジトリ

| リポジトリ | 用途 |
| --- | --- |
| [mujoco_web_viewer](https://github.com/ycpss91255-lab/mujoco_web_viewer) | MuJoCo の状態ストリーム用ブラウザービューアー。 |
| [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) | シミュレーション時刻、関節、センサー用の ROS 2 インターフェース。 |
| [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) | 再現可能な MuJoCo の物理実験。 |

<a id="container-permissions"></a>
## コンテナの権限

コンテナはホストと同じ UID の非 root ユーザーで実行されます。特権モードは既定で無効です。`setup.local.toml` に必要なデバイスと権限だけを追加します。特権モードが必要な場合は `[security]` で `privileged = true` を設定します。

```toml
[[devices.bindings]]
path = "/dev/video0:/dev/video0"

[[security.cap_add]]
cap = "NET_ADMIN"
```

<a id="smoke-tests"></a>
## スモークテスト

ストリームのテストでは WebSocket の状態、モデル資産、認証を確認します。`script/ci/ros_example.sh` は `mujoco_ros_io v0.1.0-rc4` で ROS トピックを確認します。ヘッドレステストではシミュレーション時間の進行と Ctrl-C による停止を確認します。

```bash
bash script/ci/stream_smoke.sh
bash script/ci/headless_smoke.sh --check-frozen
```

<a id="testing-toolkit"></a>
## テストツール

テストイメージのビルド時に ShellCheck、Hadolint、Bats が実行されます。pytest はイメージ内の MuJoCo と Python 環境で実行します。ブラウザーと ROS のテストについては[テストガイド](test/TEST.md)を参照してください。

```bash
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
```

<a id="pr-checklist"></a>
## PR チェックリスト

`bash script/ci/record_demo.sh` をローカルで実行して結果を録画します。PR を作成するときは `gh pr create --attach .demo-artifacts/demo.mp4`、更新するときは `gh pr edit --attach .demo-artifacts/demo.mp4` で MP4 を添付します。PR 本文に `./demo.mp4` を記載してください。[録画手順](test/TEST.md)を参照してください。
