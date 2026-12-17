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

"""Provides for interacting with the Geometry service."""

import logging
from pathlib import Path
import tempfile
from typing import TYPE_CHECKING, Optional
import uuid

from grpc import Channel

from ansys.geometry.core._grpc._version import GeometryApiProtos
from ansys.geometry.core.connection.backend import ApiVersions, BackendType
from ansys.geometry.core.connection.client import GrpcClient
import ansys.geometry.core.connection.defaults as pygeom_defaults
from ansys.geometry.core.connection.transport import _handle_transport_mode
from ansys.geometry.core.errors import GeometryRuntimeError
from ansys.geometry.core.misc.auxiliary import prepare_file_for_server_upload
from ansys.geometry.core.misc.checks import (
    check_type,
    min_backend_version,
    not_supported_on_headless,
)
from ansys.geometry.core.misc.options import ImportOptions, ImportOptionsDefinitions
from ansys.geometry.core.selection_builder.selection_builder import SelectionBuilder
from ansys.geometry.core.tools.measurement_tools import MeasurementTools
from ansys.geometry.core.tools.prepare_tools import PrepareTools
from ansys.geometry.core.tools.rayfire_tools import RayfireTools
from ansys.geometry.core.tools.repair_tools import RepairTools
from ansys.geometry.core.tools.unsupported import UnsupportedCommands
from ansys.geometry.core.typing import Real

if TYPE_CHECKING:  # pragma: no cover
    from ansys.platform.instancemanagement import Instance

    from ansys.geometry.core.connection.docker_instance import LocalDockerInstance
    from ansys.geometry.core.connection.product_instance import ProductInstance
    from ansys.geometry.core.designer.design import Design
    from ansys.geometry.core.designer.geometry_commands import GeometryCommands


class Modeler:
    """Provides for interacting with an open session of the Geometry service.

    Parameters
    ----------
    host : str,  default: DEFAULT_HOST
        Host where the server is running.
    port : str | int, default: DEFAULT_PORT
        Port number where the server is running.
    channel : ~grpc.Channel, default: None
        gRPC channel for server communication.
    remote_instance : ansys.platform.instancemanagement.Instance, default: None
        Corresponding remote instance when the Geometry service
        is launched using `PyPIM <https://github.com/ansys/pypim>`_. This instance
        is deleted when the :func:`GrpcClient.close <ansys.geometry.core.client.GrpcClient.close>`
        method is called.
    docker_instance : LocalDockerInstance, default: None
        Corresponding local Docker instance when the Geometry service is launched using the
        :func:`launch_docker_modeler<ansys.geometry.core.connection.launcher.launch_docker_modeler>`
        method. This instance is deleted when the
        :func:`GrpcClient.close <ansys.geometry.core.client.GrpcClient.close>`
        method is called.
    product_instance : ProductInstance, default: None
        Corresponding local product instance when the product (Discovery or SpaceClaim)
        is launched through the ``launch_modeler_with_geometry_service()``,
        ``launch_modeler_with_discovery()`` or the ``launch_modeler_with_spaceclaim()``
        interface. This instance will be deleted
        when the :func:`GrpcClient.close <ansys.geometry.core.client.GrpcClient.close >`
        method is called.
    timeout : Real, default: 120
        Time in seconds for trying to achieve the connection.
    logging_level : int, default: INFO
        Logging level to apply to the client.
    logging_file : str, Path, default: None
        File to output the log to, if requested.
    proto_version : str | None, default: None
        Protocol version to use for communication with the server. If None, v0 is used.
        Available versions are "v0", "v1", etc.
    transport_mode : str | None
        Transport mode selected. Needed if ``channel`` is not provided.
        Options are: "insecure", "uds", "wnua", "mtls".
    uds_dir : Path | str | None
        Directory to use for Unix Domain Sockets (UDS) transport mode.
        By default `None` and thus it will use the "~/.conn" folder.
    uds_id : str | None
        Optional ID to use for the UDS socket filename.
        By default `None` and thus it will use "aposdas_socket.sock".
        Otherwise, the socket filename will be "aposdas_socket-<uds_id>.sock".
    certs_dir : Path | str | None
        Directory to use for TLS certificates.
        By default `None` and thus search for the "ANSYS_GRPC_CERTIFICATES" environment variable.
        If not found, it will use the "certs" folder assuming it is in the current working
        directory.
    _skip_transport_check : bool, default: False
        Whether to skip the transport mode check. Skip when calling from launcher.
    """

    def __init__(
        self,
        host: str = pygeom_defaults.DEFAULT_HOST,
        port: str | int = pygeom_defaults.DEFAULT_PORT,
        channel: Channel | None = None,
        remote_instance: Optional["Instance"] = None,
        docker_instance: Optional["LocalDockerInstance"] = None,
        product_instance: Optional["ProductInstance"] = None,
        timeout: Real = 120,
        logging_level: int = logging.INFO,
        logging_file: Path | str | None = None,
        proto_version: str | None = None,
        transport_mode: str | None = None,
        uds_dir: Path | str | None = None,
        uds_id: str | None = None,
        certs_dir: Path | str | None = None,
        _skip_transport_check: bool = False,
    ):
        """Initialize the ``Modeler`` class."""
        from ansys.geometry.core.designer.geometry_commands import GeometryCommands

        if channel is None or not _skip_transport_check:
            _, transport_values = _handle_transport_mode(
                host=host,
                transport_mode=transport_mode,
                uds_dir=uds_dir,
                uds_id=uds_id,
                certs_dir=certs_dir,
            )
            transport_mode = transport_values["transport_mode"]
            uds_id = transport_values["uds_id"]
            uds_dir = (
                Path(transport_values["uds_dir"])
                if transport_values["uds_dir"] is not None
                else None
            )
            certs_dir = (
                Path(transport_values["certs_dir"]).resolve().as_posix()
                if transport_values["certs_dir"] is not None
                else None
            )

        self._grpc_client = GrpcClient(
            host=host,
            port=port,
            channel=channel,
            remote_instance=remote_instance,
            docker_instance=docker_instance,
            product_instance=product_instance,
            timeout=timeout,
            logging_level=logging_level,
            logging_file=logging_file,
            proto_version=proto_version,
            transport_mode=transport_mode,
            uds_dir=uds_dir,
            uds_id=uds_id,
            certs_dir=certs_dir,
        )

        # Single design for the Modeler
        self._design: Optional["Design"] = None

        # Enabling tools/commands for all: repair and prepare tools, geometry commands
        self._measurement_tools = MeasurementTools(self._grpc_client, _internal_use=True)
        self._repair_tools = RepairTools(self._grpc_client, self, _internal_use=True)
        self._prepare_tools = PrepareTools(self._grpc_client, _internal_use=True)
        self._geometry_commands = GeometryCommands(self._grpc_client, _internal_use=True)
        self._unsupported = UnsupportedCommands(self._grpc_client, self, _internal_use=True)
        self._rayfire_tools = RayfireTools(self._grpc_client, self, _internal_use=True)

    @property
    def client(self) -> GrpcClient:
        """``Modeler`` instance client."""
        return self._grpc_client

    @property
    def design(self) -> "Design":
        """Retrieve the design within the modeler workspace."""
        return self._design

    def create_design(self, name: str) -> "Design":
        """Initialize a new design with the connected client.

        Parameters
        ----------
        name : str
            Name for the new design.

        Returns
        -------
        Design
            Design object created on the server.
        """
        from ansys.geometry.core.designer.design import Design

        check_type(name, str)

        # If a previous design was available... inform the user that it will be deleted
        # when creating a new design.
        if self._design is not None and self._design.is_active:
            self.client.log.warning("Closing previous design before creating a new one.")
            self._design.close()

        # Create the new design
        design = Design(name, self)

        # Update the design stored in the modeler
        self._design = design

        return self._design

    def get_active_design(self, sync_with_backend: bool = True) -> "Design":
        """Get the active design on the modeler object.

        Parameters
        ----------
        sync_with_backend : bool, default: True
            Whether to sync the active design with the remote service. If set to False,
            the active design may be out-of-sync with the remote service. This is useful
            when the active design is known to be up-to-date.

        Returns
        -------
        Design
            Design object already existing on the modeler.
        """
        if self._design is not None and self._design.is_active:
            # Check if sync_with_backend is requested
            if sync_with_backend:
                self._design._update_design_inplace()
            return self._design
        else:
            self.client.log.info("No active design available.")

        return None

    def read_existing_design(self) -> "Design":
        """Read the existing design on the service with the connected client.

        Returns
        -------
        Design
            Design object already existing on the server.
        """
        from ansys.geometry.core.designer.design import Design

        # Simply deactivate the existing design in case it is active...
        # - If it is the same design, it will be re-read (but we should not close it on the server)
        # - If it is a different design, it was closed previously (via open_file or create_design)
        if self._design is not None and self._design.is_active:
            self._design._is_active = False

        self._design = Design("", self, read_existing_design=True)

        return self._design

    def close(self, close_design: bool = True) -> None:
        """Access the client's close method.

        Parameters
        ----------
        close_design : bool, default: True
            Whether to close the design before closing the client.
        """
        # Close design (if requested)
        if close_design and self._design is not None:
            self._design.close()

        # Close the client
        self.client.close()

    def exit(self, close_design: bool = True) -> None:
        """Access the client's close method.

        Parameters
        ----------
        close_design : bool, default: True
            Whether to close the design before closing the client.

        Notes
        -----
        This method is calling the same method as
        :func:`close() <ansys.geometry.core.modeler.Modeler.close>`.
        """
        self.close(close_design=close_design)

    @not_supported_on_headless
    @min_backend_version(27, 1, 0)
    def undo(self, steps: int | None = None) -> None:
        """Undo operations performed in the current application session.

        Parameters
        ----------
        steps : int, default: None
            Number of operations to undo. If ``None``, the backend default is used.

        Returns
        -------
        None

        Raises
        ------
        GeometryRuntimeError
            If the undo operation fails.
        NotImplementedError
            If the selected API protocol does not support undo.

        Notes
        -----
        This method is available starting on Ansys release 27R2.
        """
        response = self._grpc_client.services.admin.undo(steps=steps)
        if response.get("success"):
            self.get_active_design()

    @not_supported_on_headless
    @min_backend_version(27, 1, 0)
    def redo(self, steps: int | None = None) -> None:
        """Redo operations that were previously undone in the current application session.

        Parameters
        ----------
        steps : int, default: None
            Number of operations to redo. If ``None``, the backend default is used.

        Returns
        -------
        None

        Raises
        ------
        GeometryRuntimeError
            If the redo operation fails.
        NotImplementedError
            If the selected API protocol does not support redo.

        Notes
        -----
        This method is available starting on Ansys release 27R2.
        """
        response = self._grpc_client.services.admin.redo(steps=steps)
        if response.get("success"):
            self.get_active_design()

    def _upload_file(
        self,
        file_path: str,
        open_file: bool = False,
        import_options: ImportOptions = ImportOptions(),
    ) -> str:
        """Upload a file from the client to the server.

        Parameters
        ----------
        file_path : str
            Path of the file to upload. The extension of the file must be included.
        open_file : bool, default: False
            Whether to open the file in the Geometry service.
        import_options : ImportOptions
            Import options that toggle certain features when opening a file.

        Returns
        -------
        file_path : str
            Full path of the file uploaded to the server.

        Warnings
        --------
        This method is not supported with protos v1 and beyond. Use 'modeler.open_file()' to open
        files or 'design.insert_file()' to insert files into an existing design.

        Notes
        -----
        This method creates a file on the server that has the same name and extension
        as the file on the client.
        """
        from pathlib import Path

        fp_path = Path(file_path).resolve()

        if not fp_path.exists():
            raise ValueError(f"Could not find file: {file_path}")
        if fp_path.is_dir():
            raise ValueError("File path must lead to a file, not a directory.")

        file_name = fp_path.name

        with fp_path.open(mode="rb") as file:
            data = file.read()

        response = self.client.services.designs.upload_file(
            data=data,
            file_name=file_name,
            open_file=open_file,
            import_options=import_options,
        )

        return response.get("file_path")

    def _upload_file_stream(
        self,
        file_path: str,
        open_file: bool = False,
        import_options: ImportOptions = ImportOptions(),
    ) -> str:
        """Upload a file from the client to the server via streaming.

        Parameters
        ----------
        file_path : str
            Path of the file to upload. The extension of the file must be included.
        open_file : bool, default: False
            Whether to open the file in the Geometry service.
        import_options : ImportOptions
            Import options that toggle certain features when opening a file.

        Returns
        -------
        file_path : str
            Full path of the file uploaded to the server.

        Warnings
        --------
        This method is not supported with protos v1 and beyond. Use 'modeler.open_file()' to open
        files or 'design.insert_file()' to insert files into an existing design.

        Notes
        -----
        This method creates a file on the server that has the same name and extension
        as the file on the client.
        """
        from pathlib import Path

        fp_path = Path(file_path).resolve()

        if not fp_path.exists():
            raise ValueError(f"Could not find file: {file_path}")
        if fp_path.is_dir():
            raise ValueError("File path must lead to a file, not a directory.")

        response = self.client.services.designs.upload_file_stream(
            file_path=fp_path, open_file=open_file, import_options=import_options
        )

        return response.get("file_path")

    def open_file(
        self,
        file_path: str | Path,
        upload_to_server: bool = True,
        import_options: ImportOptions = ImportOptions(),
        import_options_definitions: ImportOptionsDefinitions = ImportOptionsDefinitions(),
    ) -> "Design":
        """Open a file.

        This method imports a design into the service. On Windows and Linux, ``.scdocx``, ``.dsco``,
        ``.pmdb`` (beginning in 27.1), and reader formats are supported. Please see notes for
        supported reader formats.

        If the file is a shattered assembly with external references, the whole containing folder
        will need to be uploaded. Ensure proper folder structure in order to prevent the uploading
        of unnecessary files.

        Parameters
        ----------
        file_path : str, ~pathlib.Path
            Path of the file to open. The extension of the file must be included.
        upload_to_server : bool
            True if the service is running on a remote machine. If service is running on the local
            machine, set to False, as there is no reason to upload the file.
        import_options : ImportOptions
            Import options that toggle certain features when opening a file.

        Returns
        -------
        Design
            Newly imported design.

        Notes
        -----
        Format and latest supported version
            * AutoCAD 2025
            * CATIA V5 2025
            * CATIA V6 2024
            * Creo Parametric 12.4
            * IGES 5.3
            * Inventor 2026
            * JT 10.10
            * NX 2506
            * Rhino 8
            * Solid Edge 2025
            * SOLIDWORKS 2025
            * STEP AP242
        """
        # Check if file exists
        if not Path(file_path).exists():
            raise GeometryRuntimeError(f"File {file_path} does not exist.")

        # Use str format of Path object here
        file_path = str(file_path) if isinstance(file_path, Path) else file_path

        # Close the existing design if it is active
        if self._design is not None and self._design.is_active:
            self._design.close()

        # Check for PMDB file and make sure backend supports it
        if file_path.endswith(".pmdb") and (
            self.client.backend_version < (27, 1, 0)
            or self.client.services.version == GeometryApiProtos.V0
        ):
            raise GeometryRuntimeError(
                "PMDB import requires a minimum Ansys release version of 27.1 "
                "and is not implemented in this protofile version."
            )

        # Warn the user if importing as lightweight
        if import_options.import_as_lightweight:
            self.client.log.warning(
                "Importing as lightweight bodies. "
                "Some geometry operations are not supported with lightweight bodies."
            )

        # Format-specific logic - upload the whole containing folder for assemblies. If backend's
        # version is > 26.1.0 we're going to upload the file no matter what, as streaming is
        # supported.
        if upload_to_server and self.client.services.version == GeometryApiProtos.V0:
            fp_path = Path(file_path)
            file_size_kb = fp_path.stat().st_size
            if any(
                ext in str(file_path).lower()
                for ext in [".catproduct", ".asm", ".solution", ".sldasm"]
            ):
                dir = fp_path.parent
                for file in dir.iterdir():
                    full_path = file.resolve()
                    if full_path != fp_path:
                        if full_path.stat().st_size < pygeom_defaults.MAX_MESSAGE_LENGTH:
                            self._upload_file(full_path)
                        elif self.client.backend_version >= (25, 2, 0):
                            self._upload_file_stream(full_path)
                        else:  # pragma: no cover
                            raise RuntimeError(
                                "File is too large to upload."
                                " Service versions above 25R2 support streaming."
                            )

            if file_size_kb < pygeom_defaults.MAX_MESSAGE_LENGTH:
                self._upload_file(file_path, True, import_options)
            elif self.client.backend_version >= (25, 2, 0):
                self._upload_file_stream(file_path, True, import_options)
            else:  # pragma: no cover
                raise RuntimeError(
                    "File is too large to upload. Service versions above 25R2 support streaming."
                )
        elif self.client.services.version == GeometryApiProtos.V0:
            self.client.services.designs.open(
                filepath=file_path,
                import_options=import_options,
            )
        else:
            # Zip file and pass filepath to service to open
            fp_path = Path(file_path).resolve()

            try:
                temp_zip_path = prepare_file_for_server_upload(fp_path)

                # Pass the zip file path to the service
                self.client.services.designs.open(
                    filepath=temp_zip_path,
                    original_file_name=fp_path.name,
                    import_options=import_options,
                    import_options_definitions=import_options_definitions,
                    open_mode="new",
                )

            finally:
                # Clean up the temporary zip file
                if temp_zip_path.exists():
                    temp_zip_path.unlink()

        return self.read_existing_design()

    def __repr__(self) -> str:
        """Represent the modeler as a string."""
        lines = []
        lines.append(f"Ansys Geometry Modeler ({hex(id(self))})")
        lines.append("")
        lines.append(str(self.client))
        return "\n".join(lines)

    def run_script_file(
        self,
        file_path: str | Path,
        script_args: dict[str, str] | None = None,
        import_design: bool = False,
        api_version: int | str | ApiVersions | None = None,
    ) -> tuple[dict[str, str], Optional["Design"]]:
        """Run a Discovery script file.

        .. note::

            If arguments are passed to the script, they must be in the form of a dictionary.
            On the server side, the script will receive the arguments as a dictionary of strings,
            under the variable name ``argsDict``. For example, if the script is called with the
            arguments ``run_discovery_script_file(..., script_args = {"length": "20"}, ...)``,
            the script will receive the dictionary ``argsDict`` with the key-value pair
            ``{"length": "20"}``.

        .. note::

            If an output is expected from the script, it will be returned as a dictionary of
            strings. The keys and values of the dictionary are the variables and their values
            that the script returns. However, it is necessary that the script creates a
            dictionary called ``result`` with the variables and their values that are expected
            to be returned. For example, if the script is expected to return the number of bodies
            in the design, the script should create a dictionary called ``result`` with the
            key-value pair ``{"numBodies": numBodies}``, where ``numBodies`` is the number of
            bodies in the design.

        The implied API version of the script should match the API version of the running
        Geometry Service. DMS API versions 24.1 and later are supported. DMS is a
        Windows-based modeling service that has been containerized to ease distribution,
        execution, and remotability operations.

        Parameters
        ----------
        file_path : str | ~pathlib.Path
            Path of the file. The extension of the file must be included.
        script_args : dict[str, str], optional.
            Arguments to pass to the script. By default, ``None``.
        import_design : bool, optional.
            Whether to refresh the current design from the service. When the script
            is expected to modify the existing design, set this to ``True`` to retrieve
            up-to-date design data. When this is set to ``False`` (default) and the
            script modifies the current design, the design may be out-of-sync. By default,
            ``False``.
        api_version : int | str | ApiVersions, optional
            The scripting API version to use. For example, version 24.1 can be passed as
            an integer 241, a string "241" or using the
            ``ansys.geometry.core.connection.backend.ApiVersions`` enum class.
            By default, ``None``. When specified, the service will attempt to run the script with
            the specified API version. If the API version is not supported, the service will raise
            an error. If you are using Discovery or SpaceClaim, the product will determine the API
            version to use, so there is no need to specify this parameter.

        Returns
        -------
        dict[str, str]
            Values returned from the script.
        Design, optional
            Up-to-date current design. This is only returned if ``import_design=True``.

        Raises
        ------
        GeometryRuntimeError
            If the Discovery script fails to run. Otherwise, assume that the script
            ran successfully.

        Notes
        -----
            The Ansys Geometry Service only supports scripts that are of the
            same version as the running service. Any ``api_version`` input will
            be ignored.
        """
        # Use str format of Path object here
        file_path = str(file_path) if isinstance(file_path, Path) else file_path

        # Check if API version is specified... if so, validate it
        if api_version is not None:
            if BackendType.is_headless_service(self.client.backend_type):
                self.client.log.warning(
                    "The Ansys Geometry Service only supports "
                    "scripts that are of its same API version."
                )
                self.client.log.warning("Ignoring specified API version.")
                api_version = None
            else:  # pragma: no cover
                # Testing is only performed on Windows Service...
                # but this method has been tested independently
                api_version = ApiVersions.parse_input(api_version)

        # Prepare the script path
        self.client.log.debug(f"Running Discovery script file at {file_path}...")
        if self.client.services.version == GeometryApiProtos.V0:
            serv_path = self._upload_file(file_path)
            response = self.client.services.commands_script.run_script_file(
                script_path=serv_path,
                script_args=script_args,
                api_version=api_version.value if api_version is not None else None,
            )
        else:
            file_path = Path(file_path).resolve()
            serv_path = prepare_file_for_server_upload(file_path)
            response = self.client.services.commands_script.run_script_file(
                script_path=serv_path,
                original_path=file_path.name,
                script_args=script_args,
                api_version=api_version.value if api_version is not None else None,
            )

        if not response.get("success"):
            raise GeometryRuntimeError(response.get("message"))

        self.client.log.debug(f"Script result message: {response.get('message')}")

        if import_design:
            return response.get("values"), self.read_existing_design()
        else:
            return response.get("values"), None

    def run_script(
        self,
        script: str,
        script_args: dict[str, str] | None = None,
        import_design: bool = False,
        api_version: int | str | ApiVersions | None = None,
    ) -> tuple[dict[str, str], Optional["Design"]]:
        """Run a Python script provided as a string.

        The script is written to a temporary ``.py`` file and executed using
        :meth:`run_script_file`.

        Parameters
        ----------
        script : str
            Python script source code.
        script_args : dict[str, str], optional
            Arguments to pass to the script. The script receives them in a
            dictionary named ``argsDict``. By default, ``None``.
        import_design : bool, optional
            Whether to refresh the current design from the service. By default,
            ``False``.
        api_version : int | str | ApiVersions, optional
            The scripting API version to use. By default, ``None``.

        Returns
        -------
        dict[str, str]
            Values returned from the script.
        Design, optional
            Up-to-date current design. This is only returned if
            ``import_design=True``.

        Raises
        ------
        GeometryRuntimeError
            If the script fails to run.
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            script_path = Path(temp_dir) / f"script_{uuid.uuid4()}.py"
            script_path.write_text(script, encoding="utf-8")
            upload_archive = Path(tempfile.gettempdir()) / f"{script_path.stem}.zip"
            try:
                return self.run_script_file(
                    file_path=script_path,
                    script_args=script_args,
                    import_design=import_design,
                    api_version=api_version,
                )
            finally:
                upload_archive.unlink(missing_ok=True)

    @property
    def repair_tools(self) -> RepairTools:
        """Access to repair tools."""
        return self._repair_tools

    @property
    def prepare_tools(self) -> PrepareTools:
        """Access to prepare tools."""
        return self._prepare_tools

    @property
    @min_backend_version(24, 2, 0)
    def measurement_tools(self) -> MeasurementTools:
        """Access to measurement tools.

        Notes
        -----
        This property is only available starting on Ansys release 24R2.
        """
        return self._measurement_tools

    @property
    def geometry_commands(self) -> "GeometryCommands":
        """Access to geometry commands."""
        return self._geometry_commands

    @property
    def unsupported(self) -> "UnsupportedCommands":
        """Access to unsupported commands."""
        return self._unsupported

    @property
    @min_backend_version(27, 1, 0)
    def rayfire_tools(self) -> "RayfireTools":
        """Access to rayfire tools.

        Notes
        -----
        This property is only available starting on Ansys release 26R1.
        """
        return self._rayfire_tools

    @min_backend_version(25, 1, 0)
    def get_service_logs(
        self,
        all_logs: bool = False,
        dump_to_file: bool = False,
        logs_folder: str | Path | None = None,
    ) -> str | dict[str, str] | Path:
        """Get the service logs.

        Parameters
        ----------
        all_logs : bool, default: False
            Flag indicating whether all logs should be retrieved. By default,
            only the current logs are retrieved.
        dump_to_file : bool, default: False
            Flag indicating whether the logs should be dumped to a file.
            By default, the logs are not dumped to a file.
        logs_folder : str,  Path or None, default: None
            Name of the folder where the logs should be dumped. This parameter
            is only used if the ``dump_to_file`` parameter is set to ``True``.

        Returns
        -------
        str
            Service logs as a string. This is returned if the ``dump_to_file`` parameter
            is set to ``False``.
        dict[str, str]
            Dictionary containing the logs. The keys are the logs names,
            and the values are the logs as strings. This is returned if the ``all_logs``
            parameter is set to ``True`` and the ``dump_to_file`` parameter
            is set to ``False``.
        Path
            Path to the folder containing the logs (if the ``all_logs``
            parameter is set to ``True``) or the path to the log file (if only
            the current logs are retrieved). The ``dump_to_file`` parameter
            must be set to ``True``.

        Notes
        -----
        This property is only available starting on Ansys release 25R1.
        """
        return self.client._get_service_logs(
            all_logs=all_logs, dump_to_file=dump_to_file, logs_folder=logs_folder
        )

    @min_backend_version(27, 1, 0)
    def create_selection_builder(self) -> SelectionBuilder:
        """Create a selection builder.

        Returns
        -------
        SelectionBuilder
            A selection builder object for creating custom selections.

        Notes
        -----
        This method is only available starting on Ansys release 27R1.
        """
        if self._design is None or not self._design.is_active:
            raise GeometryRuntimeError(
                "No active design available. Please create or open a design before "
                "creating a selection builder."
            )

        return SelectionBuilder(self._design, self._grpc_client)
