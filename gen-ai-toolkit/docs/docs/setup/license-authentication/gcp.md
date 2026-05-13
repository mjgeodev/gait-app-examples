---
icon: material/google-cloud
---

# GCP (Google Cloud Storage)

Required Environment Variables:

- `GAIT_LICENSE_PATH` — the GCS path to the GAIT license file, in the format `gs://<bucket_name>/<path_to_license_file>`.
- `GOOGLE_APPLICATION_CREDENTIALS` — the path to a service account JSON key file with permissions to read the license file from GCS.

## Prerequisites

This guide assumes the following steps have already been completed:

- A GAIT license file has been obtained and placed on the host where GAIT runs, or in cloud object storage. The license can be obtained from a Gen AI Toolkit team member.
- Gen AI Toolkit has been installed and configured in your environment. Follow the installation guide if you haven't done this yet.

## Install dependency

`gcsfs` is required to read from GCS, so install it in your GAIT environment:

```bash
pip install gcsfs
```

## Create a service account key

1. In the [Google Cloud Console](https://console.cloud.google.com/), navigate to **IAM & Admin** → **Service Accounts**.
2. Select or create a service account with `Storage Object Viewer` permission for the bucket containing the license file.
3. Click the service account, go to the **Keys** tab, and click **Add Key** → **Create new key**.
4. Choose **JSON** and click **Create**. A `.json` key file will be downloaded to your machine.
5. Move the key file to a secure location on the host where GAIT runs.

## Configure environment variables

Now set the system environment variables on the host where GAIT runs:

- macOS / Linux (bash / zsh)

Modify your shell profile (for example `~/.bashrc` or `~/.zshrc`) to include the path to the key file, along with the path to the GAIT license in GCS:

```bash
export GAIT_LICENSE_PATH="gs://<your_path_to>/<your_gait_license>.lic"
export GOOGLE_APPLICATION_CREDENTIALS="</path/to/service-account>.json"
```

- Windows PowerShell

Set the system environment variable in an elevated PowerShell prompt:

```powershell
setx GAIT_LICENSE_PATH "gs://<your_path_to>/<your_gait_license>.lic" /M
setx GOOGLE_APPLICATION_CREDENTIALS "C:<\path\to\service-account>.json" /M
```

