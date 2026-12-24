#!/usr/bin/env python3
# Copyright 2026 Yuuki Fujisawa
#
# Licensed under the BSD 3-Clause License.
# SPDX-License-Identifier: BSD-3-Clause

"""Copyright lint test for ssd_cost_evaluator."""

from ament_copyright.main import main

import pytest


@pytest.mark.copyright
@pytest.mark.linter
def test_copyright():
    """Run ament_copyright linter on the package."""
    rc = main(argv=['.', 'test'])
    assert rc == 0, 'Found errors'
