---
icon: material/microsoft-azure
---

# Azure Blob Storage

Required Environment Variables:

- `GAIT_LICENSE_PATH` — the Azure Blob Storage ABFSS path to the GAIT license file, in the format `abfss://<container_name>@<account_name>.dfs.core.windows.net/<path_to_license_file>`.
- `AZURE_CONN_STR` — the Storage Account connection string.

## Prerequisites

This guide assumes the following steps have already been completed:

- A GAIT license file has been obtained and placed on the host where GAIT runs, or in cloud object storage. The license can be obtained from a Gen AI Toolkit team member.
- Gen AI Toolkit has been installed and configured in your environment. Follow the installation guide if you haven't done this yet.

## Install dependency

`adlfs` is required to read from Azure Blob Storage, so install it in your GAIT environment:

```bash
pip install adlfs
```

## Retrieve a connection string

Access Key retrieval steps:

1. Open the Azure Portal: https://portal.azure.com/
2. Navigate to the storage account that contains the container with the license file.
3. In the storage account menu choose "Access keys" (under "Security + networking") or search for "Access keys".

![Find Access Key](images/az_access_key.png){ width="300" }
4. Copy the Connection string listed for key1 (it looks like `DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net`).

![Get Connection String](images/az_connection_string.png){ width="1000" }

## Configure environment variables

Now set the system environment variables on the host where GAIT runs:

- macOS / Linux (bash / zsh)

Modify your shell profile (for example `~/.bashrc` or `~/.zshrc`) to include the Azure Connection String, along with the path to the GAIT license in Azure Blob storage:

```bash
export GAIT_LICENSE_PATH="abfss://<your-container>@<your-account>.dfs.core.windows.net/<path/to/gait.lic>"
export AZURE_CONN_STR="DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net"
```

- Windows PowerShell

Set the system environment variable in an elevated PowerShell prompt:

```powershell
setx GAIT_LICENSE_PATH "abfss://<your-container>@<your-account>.dfs.core.windows.net/<path/to/gait.lic>" /M
setx AZURE_CONN_STR "DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net" /M
```

