#!/usr/bin/env python3
# Copyright 2026 Yuuki Fujisawa
#
# Licensed under the BSD 3-Clause License.
# SPDX-License-Identifier: BSD-3-Clause

"""Flake8 lint test for ssd_cost_evaluator."""

from ament_flake8.main import main

import pytest


@pytest.mark.flake8
@pytest.mark.linter
def test_flake8():
    """Run ament_flake8 linter on the package."""
    rc = main(argv=['--config', 'setup.cfg', '.'])
    assert rc == 0, 'Found code style errors'
