#!/usr/bin/env python3
# Copyright 2026 Yuuki Fujisawa
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#    * Redistributions of source code must retain the above copyright
#      notice, this list of conditions and the following disclaimer.
#
#    * Redistributions in binary form must reproduce the above copyright
#      notice, this list of conditions and the following disclaimer in the
#      documentation and/or other materials provided with the distribution.
#
#    * Neither the name of the Yuuki Fujisawa nor the names of its
#      contributors may be used to endorse or promote products derived from
#      this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

"""Evaluate external SSD candidates by capacity price and transfer speed."""

from dataclasses import dataclass
from typing import Dict, List, Optional

import rclpy

from rcl_interfaces.msg import SetParametersResult
from rclpy.node import Node
from std_msgs.msg import String


@dataclass
class SsdCandidate:
    """Represents an external SSD candidate and its specifications."""

    name: str
    price_yen: float
    capacity_gb: float
    speed_mb_s: float

    @property
    def yen_per_gb(self) -> float:
        """Return price per GB in yen."""
        return self.price_yen / self.capacity_gb

    @property
    def gb_per_thousand_yen(self) -> float:
        """Return capacity (GB) per 1,000 yen."""
        return self.capacity_gb / (self.price_yen / 1000.0)

    @property
    def speed_per_thousand_yen(self) -> float:
        """Return transfer speed (MB/s) per 1,000 yen."""
        return self.speed_mb_s / (self.price_yen / 1000.0)


def parse_ssd_message(raw_text: str) -> Optional[SsdCandidate]:
    """Parse 'name,price_yen,capacity_gb,speed_mb_s' into an SsdCandidate."""
    parts = [p.strip() for p in raw_text.split(',')]
    if len(parts) != 4:
        return None

    name, price_str, cap_str, speed_str = parts
    if not name:
        return None

    try:
        price = float(price_str)
        capacity = float(cap_str)
        speed = float(speed_str)
    except ValueError:
        return None

    if price <= 0.0 or capacity <= 0.0 or speed <= 0.0:
        return None

    return SsdCandidate(
        name=name,
        price_yen=price,
        capacity_gb=capacity,
        speed_mb_s=speed,
    )


def _normalize_scores(values: List[float]) -> List[float]:
    """Normalize a list of positive values to 0.0 - 100.0."""
    if not values:
        return []
    min_val = min(values)
    max_val = max(values)
    if max_val == min_val:
        return [100.0 for _ in values]
    return [((v - min_val) / (max_val - min_val)) * 100.0 for v in values]


def rank_candidates(
    candidates: Dict[str, SsdCandidate],
    capacity_weight: float,
    speed_weight: float,
) -> List[tuple]:
    """Rank candidates by weighted score of capacity efficiency and speed efficiency."""
    if not candidates:
        return []

    items = list(candidates.values())
    cap_effs = [c.gb_per_thousand_yen for c in items]
    spd_effs = [c.speed_per_thousand_yen for c in items]

    cap_scores = _normalize_scores(cap_effs)
    spd_scores = _normalize_scores(spd_effs)

    total_weight = capacity_weight + speed_weight
    if total_weight <= 0.0:
        w_cap, w_spd = 0.5, 0.5
    else:
        w_cap = capacity_weight / total_weight
        w_spd = speed_weight / total_weight

    scored = []
    for candidate, c_score, s_score in zip(items, cap_scores, spd_scores):
        score = (c_score * w_cap) + (s_score * w_spd)
        scored.append((candidate, score))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored


def format_evaluation_summary(
    candidates: Dict[str, SsdCandidate],
    capacity_weight: float,
    speed_weight: float,
) -> str:
    """Format human-readable ranking and highlight best picks."""
    if not candidates:
        return 'No SSD candidates registered yet.'

    ranked = rank_candidates(candidates, capacity_weight, speed_weight)
    cheapest_gb = min(candidates.values(), key=lambda c: c.yen_per_gb)
    fastest = max(candidates.values(), key=lambda c: c.speed_mb_s)

    lines = [
        f'Total candidates: {len(candidates)} | '
        f'Weights (cap={capacity_weight:.2f}, spd={speed_weight:.2f})',
        f'Best overall: {ranked[0][0].name} (score={ranked[0][1]:.1f}) | '
        f'Lowest ¥/GB: {cheapest_gb.name} ({cheapest_gb.yen_per_gb:.1f} ¥/GB) | '
        f'Fastest: {fastest.name} ({fastest.speed_mb_s:.0f} MB/s)',
    ]
    for idx, (cand, score) in enumerate(ranked, start=1):
        lines.append(
            f'{idx}. {cand.name}: score={score:.1f}, '
            f'{cand.yen_per_gb:.1f} ¥/GB, {cand.speed_mb_s:.0f} MB/s, '
            f'{cand.price_yen:.0f}¥/{cand.capacity_gb:.0f}GB'
        )
    return ' | '.join(lines[:2]) + ' || ' + ' / '.join(lines[2:])


class SsdEvaluatorNode(Node):
    """ROS 2 node that collects SSD specs and publishes cost-performance rankings."""

    def __init__(self) -> None:
        """Initialize parameters, topics, and periodic evaluation timer."""
        super().__init__('ssd_evaluator_node')

        self.declare_parameter('capacity_weight', 0.7)
        self.declare_parameter('speed_weight', 0.3)
        self.declare_parameter('publish_period_sec', 2.0)

        self.capacity_weight = float(self.get_parameter('capacity_weight').value)
        self.speed_weight = float(self.get_parameter('speed_weight').value)
        period = float(self.get_parameter('publish_period_sec').value)
        if period <= 0.0:
            period = 2.0

        self.candidates: Dict[str, SsdCandidate] = {}
        self.latest_summary: str = format_evaluation_summary(
            self.candidates, self.capacity_weight, self.speed_weight
        )

        self.add_on_set_parameters_callback(self._on_parameter_change)

        self.subscription = self.create_subscription(
            String,
            '/ssd_candidate',
            self._on_candidate_received,
            10,
        )
        self.publisher = self.create_publisher(
            String,
            '/best_ssd',
            10,
        )
        self.timer = self.create_timer(period, self._publish_summary)

    def _on_parameter_change(self, params) -> SetParametersResult:
        """Validate and apply updated weight parameters."""
        new_cap = self.capacity_weight
        new_spd = self.speed_weight

        for param in params:
            if param.name == 'capacity_weight':
                if param.value < 0.0:
                    return SetParametersResult(
                        successful=False, reason='capacity_weight must be >= 0.0'
                    )
                new_cap = float(param.value)
            elif param.name == 'speed_weight':
                if param.value < 0.0:
                    return SetParametersResult(
                        successful=False, reason='speed_weight must be >= 0.0'
                    )
                new_spd = float(param.value)

        if (new_cap + new_spd) <= 0.0:
            return SetParametersResult(
                successful=False, reason='Sum of weights must be > 0.0'
            )

        self.capacity_weight = new_cap
        self.speed_weight = new_spd
        self._update_and_publish_now()
        return SetParametersResult(successful=True)

    def _on_candidate_received(self, msg: String) -> None:
        """Parse incoming SSD candidate message and update evaluation."""
        candidate = parse_ssd_message(msg.data)
        if candidate is None:
            self.get_logger().warning(
                f"Invalid candidate format: '{msg.data}'. "
                "Expected 'name,price_yen,capacity_gb,speed_mb_s' with positive numbers."
            )
            return

        self.candidates[candidate.name] = candidate
        self.get_logger().info(
            f'Registered SSD: {candidate.name} '
            f'({candidate.price_yen:.0f} yen, {candidate.capacity_gb:.0f} GB, '
            f'{candidate.speed_mb_s:.0f} MB/s)'
        )
        self._update_and_publish_now()

    def _update_and_publish_now(self) -> None:
        """Recompute summary string and publish immediately."""
        self.latest_summary = format_evaluation_summary(
            self.candidates, self.capacity_weight, self.speed_weight
        )
        self._publish_summary()

    def _publish_summary(self) -> None:
        """Publish the latest evaluation summary to /best_ssd."""
        msg = String()
        msg.data = self.latest_summary
        self.publisher.publish(msg)


def main(args=None) -> None:
    """Run the SSD evaluator ROS 2 node."""
    rclpy.init(args=args)
    node = SsdEvaluatorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
