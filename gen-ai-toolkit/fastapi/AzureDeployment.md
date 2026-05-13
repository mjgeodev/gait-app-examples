## Azure Deployment: 
- There are many azure container options https://learn.microsoft.com/en-us/azure/container-apps/compare-options
- Azure Container Instances are good for testing a simple container but are pay per second and don't set up a domain name/ssl certs by default 
- Azure Container Apps are serverless where they automatically spin up and down based on demand 
- Azure App Service seems the best fit - good for a simple API endpoint and allows you to setup domain name/ssl certs 
- This is the guide I followed https://bakshiharsh55.medium.com/deploy-python-fastapi-using-azure-container-registry-71c332f88ffb
- Another guide which uses azure cli https://learn.microsoft.com/en-us/azure/developer/python/tutorial-containerize-simple-web-app-for-app-service?tabs=web-app-fastapi

### Step 1 - Create ACR: 
- Azure Container Registry is a private Docker registry that stores images for use in Azure Container based applications 
- Create one by searching for "container registry" in Azure web portal 
- You can also use the azure cli to create one with `az acr create --resource-group web-app-simple-rg --name <container-registry-name> --sku Basic`
- I selected `Tenant Reuse` for Domain name label scope, read more here https://learn.microsoft.com/en-us/azure/container-registry/container-registry-get-started-portal?tabs=azure-cli. `Unsecure` is the default 
- I selected `Basic` for pricing plan 

### Step 2 - Access Key: 
- Grab access key from the ACR in `Settings->Access keys` in azure web portal 
- Enable the admin user and grab the username and password 
- Take note of the url 

### Step 3 - Docker CLI Login: 
- run `docker login [Your Azure Login server URL] -u [Username] -p [Password]` 
- Example: `docker login gaittestcontainers-cafbbmadg0ddbpas.azurecr.io -u GaitTestContainers -p mypassword`

### Step 4 - Docker build and push: 
- Note: Don't forgot to copy *.json files from prepare existing locations output (Pro project path example: `C:\Users\dre11620\Documents\ArcGIS\Projects\GAIT_Testing`) to `fastapi/layers` directory
- `docker build -t [Azure Login server]/[Container name]:[Tag] .`
- Example: `docker build -t gaittestcontainers-cafbbmadg0ddbpas.azurecr.io/gait-fastapi:v2 -f fastapi/Dockerfile .`
- `docker push [Azure Login server]/[Container name]:[Tag]` 
- Example: `docker push gaittestcontainers-cafbbmadg0ddbpas.azurecr.io/gait-fastapi:v2`
- Note: This will take some time, the GAIT image is 9.5GB
- Go to `Repositories` in your container registry in azure web portal and you should see your image there if it worked 

### Step 5 - Create App Service: 
- Go back to your resource group in azure web portal and select `Create` and search for `App Service` 
- Choose `Web App` 
- Choose `Container`, `Linux`
- Set your region, resource group, and instance name 
- Set your pricing plan (there should be a pricing breakdown table). I went with Premium which is 4GB of ram and ~40$ a month 
- Go to `Container` tab and select ACR for `Image Source`
- Select the ACR you created in step 1 and then select `Admin Credentials` or `Managed Idenity` (I chose Admin Credentials)
- Select your docker image you created in step 4
- Go to `Networking` tab and ensure `Enable Public Access` is on 
- Everything else I left default and do `Review and Create`
- After deployment select `Go to resource` and if everything worked you should be able to send requests to the `Default Domain` provided 
- It make take a few mins to spin up and you can check the `Logs` tab to make sure its working 
- Go to your url /docs to confirm things are working as expected. Ex: `https://gaitdemo-chfvf0fkgbhgajeg.westus2-01.azurewebsites.net/docs`

### Step 6 - GP Deployment: 
- Point the query existing locations GP Tool to the azure fastAPI server Ex: `https://gaitdemo-chfvf0fkgbhgajeg.westus2-01.azurewebsites.net/` and confirm it runs sucessfully in local ArcGIS Pro
- If it worked, go to GP history and right click on the successful run. Select `Share as Web tool` 
- Configure all options and set message level to `Info` to see more logging info 
- Analyze the tool to make sure all is good and then select `Publish` 
- Confirm it worked by navigating to `Portal` in Catalog pane and selecting your web tool 
- Run the web tool in Pro and confirm it works 
- Open AGOL 
- Open your hosted feature layer in map viewer 
- Click on `Analysis` on the right side menu
- Select `Browse Custom Web Tools` and choose `QueryExistingLocations`. Run the tool AGOL and confirm it works

## TODO: 
- Automate this with a script like terraform  
- Limit internet access on container with IP rules. Right now its exposed publicly, but ideally would be whitelisted only for Enterprise server IP. 