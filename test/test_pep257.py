#!/usr/bin/env python3
# Copyright 2026 Yuuki Fujisawa
#
# Licensed under the BSD 3-Clause License.
# SPDX-License-Identifier: BSD-3-Clause

"""PEP 257 docstring lint test for ssd_cost_evaluator."""

from ament_pep257.main import main

import pytest


@pytest.mark.pep257
@pytest.mark.linter
def test_pep257():
    """Run ament_pep257 linter on the package."""
    rc = main(argv=['.'])
    assert rc == 0, 'Found code style errors'
