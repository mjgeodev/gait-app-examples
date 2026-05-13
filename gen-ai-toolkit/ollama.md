# Instructions on setting the path location of the ollama downloaded models. 

## Identify the User Running the Ollama Service
To ensure the correct permissions are applied, determine the username of the account running the Ollama service.

```
ps aux | grep ollama    # in most cases, the username would be 'ollama'
```
The username will appear in the first column of the output.

## Create a New Folder for Models
Choose or create a directory for storing the models
```
mkdir -p /path/to/ollama/models
```
Replace /path/to/ollama/models with your desired directory path.

## Change Ownership and Permissions
Grant ownership and full write permissions of the directory to the user running the Ollama service.

```
sudo chown -R ollama:ollama /path/to/ollama/models
sudo chmod -R 755 /path/to/ollama/models
```
Replace ollama_user with the username obtained in Step 1.

## Edit the Ollama Service Configuration
Update the Ollama service configuration to include the OLLAMA_MODELS environment variable.

Open the service file
```
sudo systemctl edit ollama.service
```
Add the following lines under the [Service] section:
```
[Service]
Environment="OLLAMA_MODELS=/path/to/ollama/models"
```
Save and exit the editor.

## Reload and Restart the Ollama Service
Apply the changes by reloading the system configuration and restarting the service.

```
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

## Verify the Configuration
Ensure the service is running without errors:

```
sudo systemctl status ollama
```

## Test the connectivity:

```
curl http://localhost:11434/api/version
```
If the service responds with the version details, the configuration is successful.
