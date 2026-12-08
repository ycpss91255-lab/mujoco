# ADR 0005 — コンパイル済み MJCF が物理設定を決める

[English](0005-mjcf-physics-options.md) · [繁體中文](0005-mjcf-physics-options.zh-TW.md) · [简体中文](0005-mjcf-physics-options.zh-CN.md) · [日本語](0005-mjcf-physics-options.ja.md)

## 背景

モデルによって必要なタイムステップ、積分器、制約ソルバーが異なります。コンテナ共通の設定を上書きで適用すると、このリポジトリを通して同じ MJCF を読み込んだ場合に挙動が変わります。

## 決定事項

コンパイル済み MJCF の物理設定を使います。モデルを直接実行する場合は、必要に応じてモデルの `<option>` に `timestep`、`integrator`、`solver` を指定します。シーン YAML で実行した結果を再現する場合は、組み立て後の MJCF またはコンパイル済みのオプションを確認します。組み立て処理は親の `MjSpec` を作り、子モデルを追加します。シーン YAML にはシーン全体のソルバー、積分器、タイムステップの設定項目がありません。[MuJoCo XML リファレンス](https://mujoco.readthedocs.io/en/3.12.0/XMLreference.html#option)

## 影響

物理シミュレーションの結果を比較するときは、最終モデル、エンジンのバージョン、適用された設定を記録します。全体の物理設定を明示する必要がある実験では、MJCF を直接指定します。
