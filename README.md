# ssd_cost_evaluator

SSDの価格（円）・容量（GB）・シーケンシャル転送速度（MB/s）をもとにコストパフォーマンスを評価し、設定した重みに応じたおすすめ候補と1GBあたりの単価（¥/GB）を配信する ROS 2 Python パッケージです。

## 概要

「容量重視で安く買うか」「速度重視で買うか」といった比較を、ROS 2 のトピック通信とパラメータ変更を通じて行うノード（`ssd_evaluator_node`）を提供します。他者がそのままクローン・ビルド・実行して利用できる構成になっています。

- **ノード名**：`ssd_evaluator_node`
- **サブスクライブするトピック（`/ssd_candidate`）**：SSD候補データ（`std_msgs/msg/String`）を受信します。
- **パブリッシュするトピック（`/best_ssd`）**：評価結果・おすすめ候補・単価情報（`std_msgs/msg/String`）を配信します。
- **パラメータ**：容量の重み（`capacity_weight`）や速度の重み（`speed_weight`）を実行中に動的に変更できます。

## 必要環境・前提

- OS: Ubuntu 24.04
- ROS 2: Jazzy Jalisco
- `colcon` および ROS 2 ビルド・テストツール（`ament_python`, `ament_flake8`, `ament_pep257`, `ament_copyright`, `python3-pytest`）

## インストールとビルド

ワークスペース（例: `~/ssd_ws`）にリポジトリを配置し、`colcon` でビルドします。

```bash
$ mkdir -p ~/ssd_ws/src
$ cd ~/ssd_ws/src
$ git clone [https://github.com/Yuuki-Fujisawa/ssd_cost_evaluator.git](https://github.com/Yuuki-Fujisawa/ssd_cost_evaluator.git)
$ cd ~/ssd_ws
$ source /opt/ros/jazzy/setup.bash
$ colcon build --packages-select ssd_cost_evaluator
```

## 使い方

### 1. ノードを起動する

```bash
$ source /opt/ros/jazzy/setup.bash
$ source ~/ssd_ws/install/setup.bash
$ ros2 run ssd_cost_evaluator ssd_evaluator_node
```

### 2. SSD候補データを送信して評価結果を確認する

別のターミナルを開き、`/ssd_candidate` に `"名前,価格(円),容量(GB),速度(MB/s)"` の形式でデータを送信し、`/best_ssd` を購読します。

```bash
$ source /opt/ros/jazzy/setup.bash
$ source ~/ssd_ws/install/setup.bash
$ ros2 topic pub --once /ssd_candidate std_msgs/msg/String "{data: 'Drive_2TB,14800,2000,1000'}"
$ ros2 topic pub --once /ssd_candidate std_msgs/msg/String "{data: 'Fast_1TB,13500,1000,2000'}"
$ ros2 topic echo /best_ssd --once
```

### 3. 重みパラメータを変更して再評価する

容量や速度の重視度合いを変更すると、評価スコアとおすすめ結果が更新されます。

```bash
$ ros2 param set /ssd_evaluator_node speed_weight 0.8
$ ros2 param set /ssd_evaluator_node capacity_weight 0.2
$ ros2 topic echo /best_ssd --once
```

## テスト

ローカル環境でユニットテストおよびコードスタイルチェックを実行する場合は、ワークスペースルートで次を実行します。

```bash
$ cd ~/ssd_ws
$ source /opt/ros/jazzy/setup.bash
$ source install/setup.bash
$ colcon test --packages-select ssd_cost_evaluator
$ colcon test-result --verbose
```

リポジトリの `.github/workflows/` に設定した GitHub Actions ワークフローでも、プッシュやプルリクエスト時にビルドおよびテストが自動実行されます。

## 著作権表示とライセンス

- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Yuuki Fujisawa

本ソフトウェアは 3条項BSDライセンスのもとで公開されています。詳細はリポジトリルートの `LICENSE` ファイルをご確認ください。
