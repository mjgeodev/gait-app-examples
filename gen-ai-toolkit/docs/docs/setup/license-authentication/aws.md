---
icon: material/aws
---

# AWS (S3)

Required Environment Variables:

- `GAIT_LICENSE_PATH` — the S3 path to the GAIT license file, in the format `s3://<bucket_name>/<path_to_license_file>`.
- `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` — access keys for an IAM user with S3 read permission.

## Prerequisites

This guide assumes the following steps have already been completed:

- A GAIT license file has been obtained and placed on the host where GAIT runs, or in cloud object storage. The license can be obtained from a Gen AI Toolkit team member.
- Gen AI Toolkit has been installed and configured in your environment. Follow the installation guide if you haven't done this yet.

## Install dependency

`s3fs` is required to read from S3, so install it in your GAIT environment:

```bash
pip install s3fs
```

## Create access keys

Access-Key retrieval Steps:

1. Open the AWS Management Console: https://console.aws.amazon.com/
2. Go to the IAM service (search for "IAM").
3. In the left menu pick "Users" → "Add user".
4. Give the user a name (for example `gait-license-reader`) and enable "Programmatic access".

![AWS User Name](images/aws_username.png){ width="1000" }
5. On the "Permissions" step choose "Attach policies directly" and add `AmazonS3ReadOnlyAccess`, or create a custom policy that allows `s3:GetObject` for the specific bucket and attach it.

![S3 Read Only Policy](images/s3_read_only.png){ width="1000" }
6. Finish creating the user.
7. Navigate to the user that was just created and go to the "Security credentials" tab. Click "Create access key"

![Create Access Key](images/aws_access_key.png){ width="1000" }
8. Follow the instructions to create an Access Key. Copy the Access Key ID and Secret Access Key.

## Configure environment variables

Now set the system environment variables on the host where GAIT runs:

- macOS / Linux (bash / zsh)

Modify your shell profile (for example `~/.bashrc` or `~/.zshrc`) to include the AWS access keys (or rely on an IAM role), along with the S3 path to the GAIT license file:

```bash
export GAIT_LICENSE_PATH="s3://<your-bucket>/<path/to/gait.lic>"
export AWS_ACCESS_KEY_ID="<your_access_key_id>"
export AWS_SECRET_ACCESS_KEY="<your_secret_access_key>"
```

- Windows PowerShell

Set the system environment variable in an elevated PowerShell prompt:

```powershell
setx GAIT_LICENSE_PATH "s3://<your-bucket>/<path/to/gait.lic>" /M
setx AWS_ACCESS_KEY_ID "<your_access_key_id>" /M
setx AWS_SECRET_ACCESS_KEY "<your_secret_access_key>" /M
```

