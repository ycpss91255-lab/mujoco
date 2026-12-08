# MuJoCo

[English](../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

此開發容器使用 ROS 2 Jazzy 與 MuJoCo 3.12.0。stream 階段運行物理模擬，並透過同一個 HTTP/WebSocket 連接埠提供模型資產及狀態。瀏覽器檢視器以 WASM 載入相同的 MJCF 並繪製接收到的狀態。

## 執行

```bash
./script/checkout_identity.sh isolate
just docker build -t stream
just docker run -t stream -d
just docker exec -t stream mj-up stream
```

`devel` 提供開發 shell，`gui` 透過 X11 開啟 MuJoCo simulate，`headless` 以無介面模式執行物理模擬，`stream` 同時提供資產及狀態串流。

`gui`、`headless` 和 `stream` 容器啟動後先待命。執行上述 exec 指令啟動模擬後，到 `http://127.0.0.1:5174/` 觀看。用 `just docker stop` 移除容器及檢視器。

每個 checkout 可用隔離指令取得專屬的映像與 Compose 專案。同一主機上各實例須使用不同的串流埠、檢視器埠及 ROS 使用的 `ROS_DOMAIN_ID`。複製 `setup.mujoco_sample.toml` 可唯讀掛載 `sim_asset/`，並讓 `MJ_MODEL` 從 `MODEL_PATH` 搜尋模型。ROS 日誌儲存在 `ros/log/`。

## 串流設定

預設使用內附的單擺。可將轉換後的 MJCF 放在 `models/`，並用 `MJ_MODEL` 指定入口檔案。模型依賴檔須位於入口檔的目錄內。

`MJ_WS_PORT` 預設為 9010，`MJ_WS_RATE_HZ` 預設為 60（整數 1–1000）。`MJ_WS_AUTH_KEY` 設定 WebSocket 首則訊息的驗證金鑰，`MJ_ROS=1` 啟用 `/clock` 和 `/joint_states`。檢視器連線至 `ws://SIM_HOST:9010/ws`。

參考[通訊協定](PROTOCOL.md)、[測試](test/TEST.md)、[更新記錄](changelog/CHANGELOG.md)及[組織設定](ORG_SETUP.md)。

複製 `config/host.yaml.example` 至 `config/host.yaml` 以設定瀏覽器連線主機、連接埠、更新速率及驗證金鑰。可在 `.env.local` 覆寫模擬參數。用 `MJ_VIEWER_IMAGE` 指定本機檢視器映像，或用 `MJ_SKIP_STREAM_POST_RUN=1` 跳過檢視器啟動。

## PR 檢查清單

在本機執行 `bash script/ci/record_demo.sh` 錄製成果。開啟 PR 時用 `gh pr create --attach .demo-artifacts/demo.mp4` 附上 MP4，更新 PR 時用 `gh pr edit --attach .demo-artifacts/demo.mp4`。在 PR 內文加入 `./demo.mp4`。參考[錄製說明](test/TEST.md)。
