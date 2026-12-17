# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Module containing the admin service implementation for v0."""

import warnings

import grpc
import semver

from ansys.geometry.core.errors import protect_grpc

from ..base.admin import GRPCAdminService
from .conversions import (
    build_grpc_id,
    from_grpc_backend_type_to_backend_type,
    serialize_tracker_command_response,
)


class GRPCAdminServiceV0(GRPCAdminService):
    """Admin service for gRPC communication with the Geometry server.

    This class provides methods to interact with the Geometry server's
    admin service. It is specifically designed for the v0 version of the
    Geometry API.

    Parameters
    ----------
    channel : grpc.Channel
        The gRPC channel to the server.
    """

    @protect_grpc
    def __init__(self, channel: grpc.Channel):  # noqa: D102
        from ansys.api.dbu.v0.admin_pb2_grpc import AdminStub
        from ansys.api.geometry.v0.commands_pb2_grpc import CommandsStub

        self.stub = AdminStub(channel)
        self.commands_stub = CommandsStub(channel)

    @protect_grpc
    def get_backend(self, **kwargs) -> dict:  # noqa: D102
        # TODO: Remove this context and filter once the protobuf UserWarning is downgraded to INFO
        # https://github.com/grpc/grpc/issues/37609
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", "Protobuf gencode version", UserWarning, "google.protobuf.runtime_version"
            )
            from google.protobuf.empty_pb2 import Empty

        # Create the request - assumes all inputs are valid and of the proper type
        request = Empty()

        # Call the gRPC service
        response = self.stub.GetBackend(request=request)

        # COMPATIBILITY HACK: retrieve the backend version -- for versions after 24R1
        if hasattr(response, "version"):
            ver = response.version
            backend_version = semver.Version(ver.major_release, ver.minor_release, ver.service_pack)
            api_server_build_info = f"{ver.build_number}" if ver.build_number != 0 else "N/A"
            product_build_info = (
                response.backend_version_info.strip() if response.backend_version_info else "N/A"
            )
        else:
            # If the version is not available, set a default version
            backend_version = semver.Version(24, 1, 0)
            api_server_build_info = "N/A"
            product_build_info = "N/A"

        # Convert the response to a dictionary
        return {
            "backend": from_grpc_backend_type_to_backend_type(response.type),
            "version": backend_version,
            "api_server_build_info": api_server_build_info,
            "product_build_info": product_build_info,
            "additional_info": {k: v for k, v in response.additional_build_info.items()},
        }

    @protect_grpc
    def get_logs(self, **kwargs) -> dict:  # noqa: D102
        from ansys.api.dbu.v0.admin_pb2 import LogsRequest, LogsTarget, PeriodType

        # Create the request - assumes all inputs are valid and of the proper type
        request = LogsRequest(
            target=LogsTarget.CLIENT,
            period_type=PeriodType.CURRENT if not kwargs["all_logs"] else PeriodType.ALL,
            null_path=None,
            null_period=None,
        )

        # Call the gRPC service
        logs_generator = self.stub.GetLogs(request)
        logs: dict[str, str] = {}

        # Convert the response to a dictionary
        for chunk in logs_generator:
            if chunk.log_name not in logs:
                logs[chunk.log_name] = ""
            logs[chunk.log_name] += chunk.log_chunk.decode()

        return {"logs": logs}

    @protect_grpc
    def get_service_status(self, **kwargs) -> dict:  # noqa: D102
        from google.protobuf.empty_pb2 import Empty

        # Create the request - assumes all inputs are valid and of the proper type
        request = Empty()

        # Call the gRPC service
        response = self.stub.Health(request=request)

        # Convert the response to a dictionary
        return {"healthy": True if response.message == "I am healthy!" else False}

    @protect_grpc
    def get_tracker(self, **kwargs) -> dict:  # noqa: D102
        from ansys.api.geometry.v0.commands_pb2 import GetTrackerRequest

        # Create the request - assumes all inputs are valid and of the proper type
        request = GetTrackerRequest(design_id=build_grpc_id(kwargs["design_id"]))

        # Call the gRPC service
        response = self.commands_stub.GetTracker(request=request)

        # Convert the response to a dictionary
        return {"design_id": response.tracker.design_id.id}

    @protect_grpc
    def get_tracker_changes(self, **kwargs) -> dict:  # noqa: D102
        from ansys.api.geometry.v0.commands_pb2 import GetTrackerChangesRequest

        # Create the request - assumes all inputs are valid and of the proper type
        request = GetTrackerChangesRequest(design_id=build_grpc_id(kwargs["design_id"]))

        # Call the gRPC service
        response = self.commands_stub.GetTrackerChanges(request=request)

        # Convert the response to a dictionary
        return serialize_tracker_command_response(response.changes)

    @protect_grpc
    def set_automatic_tracking_state(self, **kwargs) -> dict:  # noqa: D102
        from ansys.api.geometry.v0.commands_pb2 import SetAutomaticTrackingStateRequest
        from ansys.api.geometry.v0.models_pb2 import AutomaticTrackingState

        # Create the request - assumes all inputs are valid and of the proper type
        request = SetAutomaticTrackingStateRequest(
            state=AutomaticTrackingState.ON if kwargs["enabled"] else AutomaticTrackingState.OFF,
        )

        # Call the gRPC service
        response = self.commands_stub.SetAutomaticTrackingState(request=request)

        # Convert the response to a dictionary
        return {"success": response.success}

    @protect_grpc
    def undo(self, **kwargs) -> dict:  # noqa: D102
        raise NotImplementedError(
            f"Method '{self.__class__.__name__}.undo' is not implemented in this protofile version."
        )

    @protect_grpc
    def redo(self, **kwargs) -> dict:  # noqa: D102
        raise NotImplementedError(
            f"Method '{self.__class__.__name__}.redo' is not implemented in this protofile version."
        )

    @protect_grpc
    def close(self, **kwargs) -> dict:  # noqa: D102
        raise NotImplementedError(
            f"Method '{self.__class__.__name__}.close' is not "
            "implemented in this protofile version."
        )
