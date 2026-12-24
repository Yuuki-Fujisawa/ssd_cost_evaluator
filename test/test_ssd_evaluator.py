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

"""Unit and integration tests for ssd_evaluator_node."""

import pytest

import rclpy

from ssd_cost_evaluator.ssd_evaluator_node import (
    SsdCandidate,
    SsdEvaluatorNode,
    format_evaluation_summary,
    parse_ssd_message,
    rank_candidates,
)

from std_msgs.msg import String


def test_parse_ssd_message_valid():
    """Verify valid CSV candidate strings parse into SsdCandidate."""
    cand = parse_ssd_message('  DriveA , 12000 , 1000 , 1050  ')
    assert cand is not None
    assert cand.name == 'DriveA'
    assert cand.price_yen == 12000.0
    assert cand.capacity_gb == 1000.0
    assert cand.speed_mb_s == 1050.0
    assert cand.yen_per_gb == pytest.approx(12.0)


@pytest.mark.parametrize(
    'bad_input',
    [
        '',
        'OnlyThree,1000,500',
        ',1000,500,500',
        'DriveA,abc,500,500',
        'DriveA,0,500,500',
        'DriveA,1000,-100,500',
        'DriveA,1000,500,0',
    ],
)
def test_parse_ssd_message_invalid(bad_input):
    """Verify malformed or non-positive candidate inputs return None."""
    assert parse_ssd_message(bad_input) is None


def test_rank_candidates_weight_switching():
    """Verify ranking order changes according to capacity and speed weights."""
    candidates = {
        'BulkDrive': SsdCandidate('BulkDrive', 10000.0, 2000.0, 500.0),
        'FastDrive': SsdCandidate('FastDrive', 14000.0, 1000.0, 2000.0),
    }

    # Capacity-oriented: BulkDrive should rank first
    cap_ranked = rank_candidates(candidates, capacity_weight=0.9, speed_weight=0.1)
    assert cap_ranked[0][0].name == 'BulkDrive'

    # Speed-oriented: FastDrive should rank first
    spd_ranked = rank_candidates(candidates, capacity_weight=0.1, speed_weight=0.9)
    assert spd_ranked[0][0].name == 'FastDrive'


def test_format_evaluation_summary_contains_best_picks():
    """Verify summary string includes best overall, lowest yen/GB, and fastest SSD."""
    candidates = {
        'A': SsdCandidate('A', 8000.0, 1000.0, 600.0),
        'B': SsdCandidate('B', 15000.0, 1000.0, 2000.0),
    }
    summary = format_evaluation_summary(candidates, 0.5, 0.5)
    assert 'Best overall:' in summary
    assert 'Lowest ¥/GB: A' in summary
    assert 'Fastest: B' in summary


def test_ros_node_pub_sub_and_param_update():
    """Verify topic pub/sub and candidate registration on SsdEvaluatorNode."""
    rclpy.init()
    try:
        node = SsdEvaluatorNode()
        received = []
        sub = node.create_subscription(
            String, '/best_ssd', lambda msg: received.append(msg.data), 10
        )
        pub = node.create_publisher(String, '/ssd_candidate', 10)

        msg1 = String()
        msg1.data = 'CheapCap,10000,2000,500'
        pub.publish(msg1)

        msg2 = String()
        msg2.data = 'HighSpeed,12000,1000,2000'
        pub.publish(msg2)

        for _ in range(10):
            rclpy.spin_once(node, timeout_sec=0.05)

        assert len(node.candidates) == 2
        assert len(received) >= 1

        node.destroy_subscription(sub)
        node.destroy_publisher(pub)
        node.destroy_node()
    finally:
        rclpy.shutdown()
