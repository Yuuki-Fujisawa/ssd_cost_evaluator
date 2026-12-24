#!/usr/bin/env python3
# Copyright 2026 Yuuki Fujisawa
#
# Licensed under the BSD 3-Clause License.
# SPDX-License-Identifier: BSD-3-Clause

"""Setuptools configuration for ssd_cost_evaluator."""

from setuptools import find_packages, setup

package_name = 'ssd_cost_evaluator'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Yuuki Fujisawa',
    maintainer_email='yuuki.fujisawa@example.com',
    description='Evaluate external SSD cost performance using capacity price and transfer speed.',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'ssd_evaluator_node = ssd_cost_evaluator.ssd_evaluator_node:main',
        ],
    },
)
