# ssd_cost_evaluator

SSDの価格（円）・容量（GB）・シーケンシャル転送速度（MB/s）をもとにコストパフォーマンスを評価し、設定した重み（重要度）に応じたおすすめ候補と1GBあたりの単価（¥/GB）を配信する ROS 2 Python パッケージです。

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

~~~bash
$ mkdir -p ~/ssd_ws/src
$ cd ~/ssd_ws/src
$ git clone https://github.com/Yuuki-Fujisawa/ssd_cost_evaluator.git
$ cd ~/ssd_ws
$ source /opt/ros/jazzy/setup.bash
$ colcon build --packages-select ssd_cost_evaluator
~~~

## 使い方

### 1. ノードを起動する

~~~bash
$ source /opt/ros/jazzy/setup.bash
$ source ~/ssd_ws/install/setup.bash
$ ros2 run ssd_cost_evaluator ssd_evaluator_node
~~~

### 2. SSD候補データを送信して評価結果を確認する

別のターミナルを開き、`/ssd_candidate` に `"名前,価格(円),容量(GB),速度(MB/s)"` の形式でデータを送信し、`/best_ssd` を購読します。

~~~bash
$ source /opt/ros/jazzy/setup.bash
$ source ~/ssd_ws/install/setup.bash
$ ros2 topic pub --once /ssd_candidate std_msgs/msg/String "{data: 'WD_MyPassport_2TB,59999,2000,1050'}"
$ ros2 topic pub --once /ssd_candidate std_msgs/msg/String "{data: 'SanDisk_Extreme_2TB,57556,2000,1050'}"
$ ros2 topic pub --once /ssd_candidate std_msgs/msg/String "{data: 'Kingston_XS2000_4TB,134800,4000,2000'}"
$ ros2 topic echo /best_ssd --once
~~~

#### 実行結果の例

`/best_ssd` からは、登録済み候補数、現在の重み、最優秀候補、最安単価、最速候補、および順位付きの全候補情報が配信されます。

~~~text
data: 'Total candidates: 3 | Weights (cap=0.70, spd=0.30) | Best overall: SanDisk_Extreme_2TB (score=100.0) | Lowest ¥/GB: SanDisk_Extreme_2TB (28.8 ¥/GB) | Fastest: Kingston_XS2000_4TB (2000 MB/s) || 1. SanDisk_Extreme_2TB: score=100.0, 28.8 ¥/GB, 1050 MB/s, 57556¥/2000GB / 2. WD_MyPassport_2TB: score=73.9, 30.0 ¥/GB, 1050 MB/s, 59999¥/2000GB / 3. Kingston_XS2000_4TB: score=0.0, 33.7 ¥/GB, 2000 MB/s, 134800¥/4000GB'
~~~

#### 実行結果の読み方

- **Total candidates**：現在評価対象として登録されているSSDの台数です。
- **Weights (`cap`, `spd`)**：容量効率と速度効率の重み設定です（既定値は `cap=0.70`, `spd=0.30`）。
- **Best overall**：現在の重みで算出した総合スコアが最も高い候補です。スコアは候補群の中での相対評価として `0.0`〜`100.0` の範囲で算出されます。
- **Lowest ¥/GB**：1GBあたりの価格が最も低い候補と、その単価（円/GB）です。
- **Fastest**：シーケンシャル転送速度が最も高い候補と、その速度（MB/s）です。
- **`||` 以降の一覧**：総合スコア順に並んだ全候補の詳細（`順位. 名前: score=..., ¥/GB, 転送速度, 価格¥/容量GB`）で、各候補は ` / ` で区切られます。

### 3. 重みパラメータを変更して再評価する

容量や速度の重視度合いを変更すると、評価スコアとおすすめ結果が更新されます。

~~~bash
$ ros2 param set /ssd_evaluator_node speed_weight 0.8
$ ros2 param set /ssd_evaluator_node capacity_weight 0.2
$ ros2 topic echo /best_ssd --once
~~~

## テスト

ローカル環境でユニットテストおよびコードスタイルチェックを実行する場合は、ワークスペースルートで次を実行します。

~~~bash
$ cd ~/ssd_ws
$ source /opt/ros/jazzy/setup.bash
$ source install/setup.bash
$ colcon test --packages-select ssd_cost_evaluator
$ colcon test-result --verbose
~~~

リポジトリの `.github/workflows/` に設定した GitHub Actions ワークフローでも、プッシュやプルリクエスト時にビルドおよびテストが自動実行されます。

## 著作権表示とライセンス

- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Yuuki Fujisawa

本ソフトウェアは 3条項BSDライセンスのもとで公開されています。詳細はリポジトリルートの `LICENSE` ファイルをご確認ください。
