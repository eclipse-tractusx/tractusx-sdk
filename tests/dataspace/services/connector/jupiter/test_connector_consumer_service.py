#################################################################################
# Eclipse Tractus-X - Software Development KIT
#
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
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.
#
# SPDX-License-Identifier: Apache-2.0
#################################################################################

from unittest import mock

import pytest
from requests import Response

from tractusx_sdk.dataspace.managers.connection.base_connection_manager import BaseConnectionManager
from tractusx_sdk.dataspace.services.connector.jupiter.connector_consumer_service import ConnectorConsumerService


@pytest.fixture
def jupiter_consumer():
    with (
        mock.patch("tractusx_sdk.dataspace.adapters.connector.adapter_factory.AdapterFactory"),
        mock.patch("tractusx_sdk.dataspace.controllers.connector.controller_factory.ControllerFactory") as mock_cf,
    ):
        mock_cf.get_dma_controllers_for_version.return_value = {
            "CATALOG": mock.Mock(),
            "EDR": mock.Mock(),
            "CONTRACT_NEGOTIATION": mock.Mock(),
            "TRANSFER_PROCESS": mock.Mock(),
        }
        return ConnectorConsumerService(
            dataspace_version="jupiter",
            base_url="https://consumer.example.org",
            dma_path="/management",
            headers={"X-Api-Key": "secret"},
            connection_manager=mock.Mock(spec=BaseConnectionManager),
        )


@pytest.mark.parametrize(
    ("method_name", "super_method_name", "extra_kwargs"),
    [
        ("do_get_with_bpnl", "do_get", {}),
        ("do_post_with_bpnl", "do_post", {"json": {"k": "v"}}),
        ("do_put_with_bpnl", "do_put", {"data": "payload"}),
    ],
)
@pytest.mark.parametrize("verify", [None, True, False])
def test_jupiter_bpnl_methods_verify_default_and_override(
    jupiter_consumer, method_name, super_method_name, extra_kwargs, verify
):
    expected_verify = True if verify is None else verify
    call_kwargs = dict(extra_kwargs)
    if verify is not None:
        call_kwargs["verify"] = verify

    fake_response = mock.Mock(spec=Response)
    with mock.patch(
        f"tractusx_sdk.dataspace.services.connector.base_connector_consumer.BaseConnectorConsumerService.{super_method_name}",
        return_value=fake_response,
    ) as mock_super:
        result = getattr(jupiter_consumer, method_name)(
            bpnl="BPNL000000000001",
            counter_party_address="https://provider.example.org/dsp",
            filter_expression=[],
            **call_kwargs,
        )

    assert result is fake_response
    assert mock_super.call_args.kwargs["verify"] is expected_verify
    assert mock_super.call_args.kwargs["counter_party_id"] == "BPNL000000000001"
