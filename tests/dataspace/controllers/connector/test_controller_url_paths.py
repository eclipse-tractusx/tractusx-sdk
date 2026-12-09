#################################################################################
# Eclipse Tractus-X - Software Development KIT
#
# Copyright (c) 2026 LKS Next
# Copyright (c) 2026 Contributors to the Eclipse Foundation
#
# See the NOTICE file(s) distributed with this work for additional
# information regarding copyright ownership.
#
# This program and the accompanying materials are made available under the
# terms of the Apache License, Version 2.0 which is available at
# https://www.apache.org/licenses/LICENSE-2.0.
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the
# License for the specific language govern in permissions and limitations
# under the License.
#
# SPDX-License-Identifier: Apache-2.0
#################################################################################

import re
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock

import tractusx_sdk.dataspace.controllers as controllers_package
from tractusx_sdk.dataspace.adapters.adapter import Adapter
from tractusx_sdk.dataspace.constants import V3, V4_ALPHA
from tractusx_sdk.dataspace.controllers.connector.saturn import DataplaneSelectorController


class TestSaturnDataplaneSelectorController(TestCase):
    def setUp(self):
        self.adapter = Adapter("https://example.com")
        self.adapter.request = Mock()
        self.controller = DataplaneSelectorController(self.adapter)

    def test_get_all_v3_uses_single_slash(self):
        self.controller.get_all_v3()

        self.adapter.request.assert_called_once_with("get", f"{V3}/dataplanes")

    def test_get_all_v4alpha_uses_single_slash(self):
        self.controller.get_all_v4alpha()

        self.adapter.request.assert_called_once_with("get", f"{V4_ALPHA}/dataplanes")


class TestControllerUrlPaths(TestCase):
    # `endpoint_url` always starts with "/", so a "/" before it produces a "//" in the request path.
    # HttpTools.concat_into_url only strips slashes at the ends of each part, so it does not fix this.
    DOUBLE_SLASH_PATTERN = re.compile(r"}/\{self\.endpoint_url}")

    def test_no_slash_before_endpoint_url(self):
        controllers_dir = Path(controllers_package.__file__).parent
        offenders = [
            f"{path.relative_to(controllers_dir)}:{line_number}"
            for path in controllers_dir.rglob("*.py")
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
            if self.DOUBLE_SLASH_PATTERN.search(line)
        ]

        self.assertEqual(offenders, [], "Remove the '/' before {self.endpoint_url}: it already starts with '/'")
