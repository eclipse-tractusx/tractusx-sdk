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
# distributed under the License is distributed on an "AS IS" BASIS
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the
# License for the specific language govern in permissions and limitations
# under the License.
#
# SPDX-License-Identifier: Apache-2.0
#################################################################################
## This code was partially generated using artificial intelligence (AI) (Tool: Claude Code, Model: Claude Opus 5.6).

import unittest

from sqlalchemy import JSON, String, create_engine, inspect
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, select

from tractusx_sdk.dataspace.managers.connection.database.postgres_memory_connection_manager import PostgresMemoryConnectionManager
from tractusx_sdk.dataspace.models.connection.database.edr_base import EDRBase


class TestMultipleEDRTables(unittest.TestCase):
    """
    Several EDR tables have to work side by side in the same process.

    Uses an in-memory SQLite database so no real Postgres is required.
    """

    def setUp(self):
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.addCleanup(self.engine.dispose)

    def _add(self, manager: PostgresMemoryConnectionManager, transfer_id: str) -> None:
        manager.add_connection(
            counter_party_id="BPNL000000000065",
            counter_party_address="https://provider.example.com/api",
            query_checksum="qchk",
            policy_checksum="pchk",
            connection_entry={
                "@id": transfer_id,
                "@type": "edr:EndpointDataReference",
                "@context": {"edr": "https://w3id.org/edc/v0.0.1/ns/"},
                "providerId": "BPNL000000000065",
                "transferProcessId": transfer_id,
            },
        )
        manager.stop()

    def _stored_ids(self, manager: PostgresMemoryConnectionManager) -> list[str]:
        with Session(self.engine) as session:
            return [row.transfer_id for row in session.exec(select(manager.EDRConnection)).all()]

    def test_managers_with_different_table_names_keep_their_data_separate(self):
        first = PostgresMemoryConnectionManager(self.engine, table_name="edr_separate_a")
        second = PostgresMemoryConnectionManager(self.engine, table_name="edr_separate_b")

        self._add(first, "tp-a")
        self._add(second, "tp-b")

        self.assertEqual(self._stored_ids(first), ["tp-a"])
        self.assertEqual(self._stored_ids(second), ["tp-b"])

    def test_managers_can_share_a_table_name(self):
        first = PostgresMemoryConnectionManager(self.engine, table_name="edr_shared")
        self._add(first, "tp-a")

        second = PostgresMemoryConnectionManager(self.engine, table_name="edr_shared")

        self.assertEqual(self._stored_ids(second), ["tp-a"])
        self.assertEqual(second.open_connections[second.edrs_key], 1)

    def test_tables_do_not_share_columns(self):
        class FirstEDR(EDRBase, table=True):
            __tablename__ = "edr_columns_a"

        class SecondEDR(EDRBase, table=True):
            __tablename__ = "edr_columns_b"

        for column in FirstEDR.__table__.columns:
            with self.subTest(column=column.name):
                self.assertIsNot(column, SecondEDR.__table__.columns[column.name])

    def test_table_layout_is_unchanged(self):
        """Tables created by earlier versions have to match the model."""
        PostgresMemoryConnectionManager(self.engine, table_name="edr_layout")

        columns = {column["name"]: column for column in inspect(self.engine).get_columns("edr_layout")}

        self.assertEqual(
            {name: column["nullable"] for name, column in columns.items()},
            {
                "transfer_id": False,
                "counter_party_id": False,
                "counter_party_address": False,
                "query_checksum": False,
                "policy_checksum": False,
                "edr_data": True,
                "edr_hash": True,
            },
        )
        self.assertIsInstance(columns["edr_data"]["type"], JSON)
        self.assertIsInstance(columns["edr_hash"]["type"], String)


if __name__ == "__main__":
    unittest.main()
