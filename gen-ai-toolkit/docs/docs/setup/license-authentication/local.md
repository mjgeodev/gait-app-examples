---
icon: material/desktop-classic
---

# Local file

If you have the license file on the same machine where GAIT runs, set the `GAIT_LICENSE_PATH` environment variable to point to the license file location.

Required Environment Variables:

- `GAIT_LICENSE_PATH` — the file path to the GAIT license file on the local machine.

## Prerequisites

This guide assumes the following steps have already been completed:

- A GAIT license file has been obtained and placed on the host where GAIT runs, or in cloud object storage. The license can be obtained from a Gen AI Toolkit team member.

## Configure environment variables

- macOS / Linux (bash / zsh)

Modify your shell profile (for example `~/.bashrc` or `~/.zshrc`) to include:

```bash
export GAIT_LICENSE_PATH="/path/to/gait.lic"
```

- Windows PowerShell

Set the system environment variable in an elevated PowerShell prompt:

```powershell
setx GAIT_LICENSE_PATH "C:\path\to\gait.lic" /M
```

