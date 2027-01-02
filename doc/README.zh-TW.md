# MuJoCo

[English](../README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

此開發容器使用 MuJoCo 3.12.0。stream 階段運行物理模擬，並透過同一個 HTTP/WebSocket 連接埠提供模型資產及狀態。瀏覽器檢視器以 WASM 載入相同的 MJCF 並繪製接收到的狀態。

<a id="prerequisites"></a>
## 先決條件

請在主機安裝 Git、Bash、Python 3、`just`、含 Compose 外掛的 Docker Engine，以及 `curl`。串流及 checkout 冒煙測試、瀏覽器視覺測試和檢視器錄影都會使用主機上的 `curl`。

若要達到 60 fps，請使用啟用硬體加速 WebGL 的瀏覽器。軟體 WebGL 的畫面更新率可能較低。

<a id="release-image"></a>
## 發行映像

自 `v0.1.0-rc1` 起，每個發行標籤都會將 `stream` 映像發布至 `ghcr.io/ycpss91255-lab/mujoco:<tag>`。若要固定版本，請將 GitHub 發行說明中的完整映像參照複製到 Dockerfile 的 `FROM`，或直接拉取映像。請將下方的 `<digest>` 換成 `sha256:` 後的 64 位十六進位數字。

```sh
docker pull 'ghcr.io/ycpss91255-lab/mujoco@sha256:<digest>'
```

<a id="run"></a>
## 執行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

串流映像會將完整的 Git commit SHA 寫入 OCI 標籤 `org.opencontainers.image.revision` 與環境變數 `MUJOCO_REVISION`。直接使用 `docker build --target stream` 時，請傳入 `--build-arg "MUJOCO_REVISION=$(git rev-parse HEAD)"`。若未提供 SHA 或格式錯誤，建置會失敗。標籤與環境變數記錄的是 `HEAD` 所指的提交，不反映未提交的變更。

`devel` 提供開發 shell，`gui` 透過 X11 開啟 MuJoCo simulate，`headless` 以無介面模式執行物理模擬，`stream` 同時提供資產及狀態串流。

`gui`、`headless` 和 `stream` 容器啟動後先待命。執行上述 exec 指令啟動模擬後，到 `http://127.0.0.1:5174/` 觀看。用 `just docker stop` 移除容器及檢視器。

每個 checkout 可用隔離指令取得專屬的映像與 Compose 專案。同一主機上各實例須使用不同的串流埠、檢視器埠及 ROS 使用的 `ROS_DOMAIN_ID`。複製 `setup.mujoco_sample.toml` 可唯讀掛載 `sim_asset/`，並讓 `MJ_MODEL` 從 `MODEL_PATH` 搜尋模型。ROS 日誌儲存在 `ros/log/`。

<a id="scenes-and-drivers"></a>
## 場景與驅動程式

```bash
just docker run -t headless -d
just run scene example/models/pendulum/pendulum.xml
# With a detached stream container:
MJ_SCENE_STAGE=stream just run scene example/camera_bot.yaml
```

先建置對應的階段。`--driver path.py` 可載入一個 `MjDriver` 子類別，其 `MODEL` 優先於命令列路徑。可覆寫 `setup(model, data)`、`main()` 與 `shutdown()`。串流迴圈需讓出事件迴圈。SIGINT 與 SIGTERM 會設定 `_should_quit`。

場景 YAML 可使用絕對路徑、相對於 `MODEL_PATH` 或 YAML 的路徑，以及 `package://pkg/path.xml`。位置以公尺表示，RPY 以度表示。物件支援 `count`、`spacing`、`mobility`。以 `variant` 選擇 `model.<variant>.xml`。感測器由 MJCF 定義。組裝後的 MJCF 與資源會放在暫存目錄中。

<a id="python-output"></a>
## Python 輸出

`MJ_OUTPUT_MODE=python` 使用 Python 回呼。透過 `self.output.register(callback, ("rgb", "joint_state"))` 訂閱輸出。在啟動容器前於 `.env.local` 設定 `MJ_IO_PLUGIN=module:function`。外掛在 `setup` 前接收 `model, data, config`。

同時具有加速度計和陀螺儀的站點會輸出 IMU 資料。若同一站點沒有 `framequat`，則 `orientation` 為 `None`。ROS 橋接器應依照 REP-145 設定 `orientation_covariance[0] = -1`，表示姿態未知。

若要推動地上的棧板，請在 [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) 映像層設定 `MJ_IO_PLUGIN=mujoco_ros_io:setup` 並啟動倉庫場景，再從另一個終端透過 `/cmd_vel` 傳送前進速度。 [`warehouse_pushback.yaml`](../example/README.zh-TW.md#warehouse-pushback)

[倉庫感測器實測結果與指令](../example/README.zh-TW.md#warehouse-sensors)

```text
ghcr.io/ycpss91255-lab/mujoco_ros_io:v0.1.0-rc4@sha256:e632734beba5f4e9790d2978c7c4e1675c8cffe6441c6cbb4c12eb50daafea46
```

未指定外掛時，留空不設 `MJ_ROS` 或設為 `0` 即可不使用 ROS。`MJ_ROS=1` 會阻止啟動。

<a id="stream-configuration"></a>
## 串流設定

預設使用內附的單擺。可將轉換後的 MJCF 放在 `models/`，並用 `MJ_MODEL` 指定入口檔案。模型依賴檔須位於入口檔的目錄內。

| 變數 | 預設值 | 說明 |
| --- | --- | --- |
| `MJ_MODEL` | 內附的單擺 | MJCF 入口檔 |
| `MODEL_PATH` | 空白 | 以冒號分隔的 MJCF 和 Scene YAML 資產搜尋路徑 |
| `MJ_STREAM` | stream 階段為 `1`，其他階段為 `0` | 設為 `1` 時，`just run scene` 會提供狀態串流 |
| `MJ_OUTPUT_MODE` | `python` | Python 回呼輸出模式，支援值為 `python` |
| `MJ_WS_BIND` | IPv4 回送位址 | HTTP 與 WebSocket 監聽位址。設定 `network.public_ip` 後，背景啟動鉤子會監聽所有 IPv4 介面（`all`）。可用此變數指定 IPv4 位址或 `all` 覆寫此設定。 |
| `MJ_WS_PORT` | `9010` | HTTP 與 WebSocket 連接埠 |
| `MJ_WS_RATE_HZ` | `60` | 每個用戶端的最高影格率（1–1000 的整數） |
| `MJ_WS_AUTH_KEY` | 空白 | 選用的 WebSocket 首則訊息驗證金鑰 |
| `MJ_IO_PLUGIN` | 空白 | 選用的 Python I/O 外掛 (`module:function`) |
| `MJ_WS_HOST` | `127.0.0.1` | 未設定 `network.public_ip` 時，供瀏覽器連線的模擬器主機 |
| `SERVE_PORT` | `5174` | 檢視器的 HTTP 連接埠 |
| `MJ_VIEWER_IMAGE` | `ghcr.io/ycpss91255-lab/mujoco_web_viewer:0.1.0-rc3@sha256:7ab6b1b863ecccc97e6f3695c753064ae93136b2c20997b7438e2b4f376e92ea` | 覆寫執行掛鉤使用的檢視器映像 |
| `MJ_SKIP_STREAM_POST_RUN` | `0` | 設為 `1` 可略過背景串流啟動後的掛鉤 |
| `MJ_ALLOW_SHARED_IDENTITY` | `0` | 設為 `1` 可停用工作副本的識別檢查 |

檢視器連線至 `ws://SIM_HOST:9010/ws`。

參考[通訊協定](PROTOCOL.md)、[測試](test/TEST.md)、[更新記錄](changelog/CHANGELOG.md)及[組織設定](ORG_SETUP.md)。

複製 `config/host.yaml.example` 至 `config/host.yaml` 以設定瀏覽器連線主機、連接埠、更新速率及驗證金鑰。可在 `.env.local` 覆寫模擬參數。用 `MJ_VIEWER_IMAGE` 指定本機檢視器映像，或用 `MJ_SKIP_STREAM_POST_RUN=1` 跳過檢視器啟動。

### 串流安全

`MJ_WS_AUTH_KEY` 僅保護 `/ws` 的 WebSocket 連線。任何能連上串流連接埠的人都不需要金鑰，即可透過 HTTP 下載 `/model/manifest.json` 和 `/model/{path}`。

使用 `MJ_WS_BIND=all` 或 `network.public_ip` 向區域網路開放串流前，請用防火牆限制存取，或只繫結至可信任的網路介面。如果 `MJ_WS_HOST` 指向非回送位址，還需設定 `MJ_WS_BIND` 或 `network.public_ip`。否則，檢視器會連到區域網路位址，但串流服務只監聽回送位址。

檢視器容器使用主機網路，因此預設會在所有網路介面上監聽 `SERVE_PORT`（預設值為 `5174`）。此連接埠僅提供檢視器的靜態檔案。由於 JavaScript 包含設定的金鑰，請一併限制此連接埠的存取權限。

<a id="upstream-distribution"></a>
## 與 MuJoCo 官方發行版的差異

MuJoCo 3.12.0 官方發行版提供物理引擎與原生工具，上游也發布 Python 繫結。此儲存庫在 Ubuntu 24.04 容器中安裝固定版本的上游 Python 套件，並提供 `mj-up` 啟動器、場景組裝與驅動程式生命週期，以及透過 HTTP/WebSocket 傳送狀態的串流與獨立的瀏覽器檢視器。GUI 階段啟動 MuJoCo 3.12.0 的 `simulate`。Python 階段使用 pip 套件 `mujoco==3.12.0`。[官方發行版](https://github.com/google-deepmind/mujoco/releases/tag/3.12.0)

建置與套件定義 ([Dockerfile](../Dockerfile), [requirements.txt](../requirements.txt)).

<a id="stopping-a-workload"></a>
## 停止工作負載

若以 `just docker exec -t stream mj-up stream` 啟動工作負載，請在同一終端機按 Ctrl-C。TTY 會中斷 `mj-up`，容器繼續執行。`headless` 與 `gui` 也可用相同方式停止。

在啟動 `just run scene` 的互動式終端機按 Ctrl-C。終端監督程序會將 SIGTERM 傳給驅動程式，預設迴圈會退出並清理資源，背景容器可繼續執行其他場景。自訂迴圈必須檢查 `_should_quit` 並返回。如果工作負載在非互動式終端機啟動，或需要停止整個 checkout，請在該 checkout 執行 `just docker stop`，以移除其容器及檢視器。

<a id="caches"></a>
## 快取

| 快取 | 位置 | 清除方式 |
| --- | --- | --- |
| Docker 建置層 | 主機上的 Docker builder 儲存空間 | 執行 `just docker prune --builder` 刪除符合預設 `until=24h` 篩選條件的未使用建置快取。此命令作用於整個 Docker daemon，包含其他 checkout 的快取。使用 `just docker prune --builder --dry-run` 預覽。 |
| Python 位元組碼 | 匯入模組旁的 `__pycache__/`，也包含綁定掛載中的模組 | 停止工作負載後，刪除 checkout 中產生的 `__pycache__/` 目錄。 |
| pytest 狀態 | pytest 根目錄的 `.pytest_cache/`，通常位於 checkout | 執行 pytest 時加上 `--cache-clear`，或刪除該目錄。 |

建置映像時，Python 套件以 `--no-cache-dir` 安裝。場景 YAML 組裝使用 `mj-scene-*` 暫存目錄，驅動程式正常關閉時會移除。

| 持久掛載 | 主機 | 容器 | 用途與清理方式 |
| --- | --- | --- | --- |
| ROS 日誌（持久繫結掛載） | `${WS_PATH}/ros/log` | `~/.ros/log` | 容器移除後，ROS 節點日誌仍保存在主機上。停止工作負載後，可由主機目錄刪除舊日誌檔案。 |

<a id="physics"></a>
## 物理模擬

[物理模擬背景](CONTEXT.zh-TW.md)說明術語，以及模型選項和執行時序的決策。

物理實驗請參閱 [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test)。[重現指南](https://github.com/ycpss91255-lab/mujoco_physics_test/blob/main/doc/experiments/REPRODUCE.md)列出驅動程式、輸入與檢查項目。

<a id="related-repositories"></a>
## 相關儲存庫

| 儲存庫 | 用途 |
| --- | --- |
| [mujoco_web_viewer](https://github.com/ycpss91255-lab/mujoco_web_viewer) | MuJoCo 狀態串流的瀏覽器檢視器。 |
| [mujoco_ros_io](https://github.com/ycpss91255-lab/mujoco_ros_io) | 用於模擬時間、關節及感測器的 ROS 2 介面。 |
| [mujoco_physics_test](https://github.com/ycpss91255-lab/mujoco_physics_test) | 可重現的 MuJoCo 物理實驗。 |

<a id="container-permissions"></a>
## 容器權限

容器以與主機相同的 UID 執行。預設停用特權模式。需要額外裝置或權限時，在 `setup.local.toml` 只加入所需設定。若工作負載需要特權模式，在 `[security]` 設定 `privileged = true`。

```toml
[[devices.bindings]]
path = "/dev/video0:/dev/video0"

[[security.cap_add]]
cap = "NET_ADMIN"
```

<a id="smoke-tests"></a>
## 冒煙測試

串流測試檢查 WebSocket 狀態、模型資產和驗證。`script/ci/ros_example.sh` 使用 `mujoco_ros_io v0.1.0-rc4` 檢查 ROS 主題。無介面測試檢查模擬時間是否前進，以及 Ctrl-C 是否停止工作負載。

```bash
bash script/ci/stream_smoke.sh
bash script/ci/headless_smoke.sh --check-frozen
```

<a id="testing-toolkit"></a>
## 測試工具

建置測試映像時會執行 ShellCheck、Hadolint 和 Bats。使用映像內的 MuJoCo 與 Python 環境執行 pytest。瀏覽器與 ROS 測試請參閱[測試指南](test/TEST.md)。

```bash
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
```

<a id="pr-checklist"></a>
## PR 檢查清單

在本機執行 `bash script/ci/record_demo.sh` 錄製成果。開啟 PR 時用 `gh pr create --attach .demo-artifacts/demo.mp4` 附上 MP4，更新 PR 時用 `gh pr edit --attach .demo-artifacts/demo.mp4`。在 PR 內文加入 `./demo.mp4`。參考[錄製說明](test/TEST.md)。
