---
icon: material/microsoft-azure
---

# Azure Deployment
- There are many azure container [options](https://learn.microsoft.com/en-us/azure/container-apps/compare-options)
- We recommend Azure App Service for deploying the toolkit 
- This guide assumes Docker is setup and installed. 

### Step 1 - Create ACR: 
- Azure Container Registry is a private Docker registry that stores images for use in Azure Container based applications 
- Create one by searching for "container registry" in Azure web portal marketplace
- You can also use the azure cli to create one with `az acr create --resource-group web-app-simple-rg --name <container-registry-name> --sku Basic`
![ACR](./images/acr.png)
- Choose the resource group for the registry and give it a name 
- Choose a region for the registry 
- Select `Tenant Reuse` for Domain name label scope, read more info [here](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-get-started-portal?tabs=azure-cli).
- Select `Basic` for pricing plan 
![ACR Settings](./images/acrsettings.png)

### Step 2 - Access Key: 
- Grab access key from the ACR in `Settings->Access keys` in azure web portal 
- Enable the admin user and take note of the username and password 
- Take note of the url 
![ACR Key](./images/acrkey.png)

### Step 3 - Docker CLI Login: 
- Open a terminal where the toolkit is installed run `docker login [Your Azure Login server URL] -u [Username] -p [Password]` using the username, password, and url from step 2.
- Example: `docker login gaittestcontainers-123456.azurecr.io -u myuser -p mypassword`

### Step 4 - Docker build and push: 
- Don't forgot to set the correct variables in the .env file for your server before pushing.
- Build the container with `docker build -t [Azure Login server]/[Container name]:[Tag] .`
- Example: `docker build -t gaittestcontainers-12345.azurecr.io/gait-containers:latest -f fastapi/Dockerfile .`
- You can also build first and then do a tag after. Ex: `docker tag gait-containers:latest gaittestcontainers-12345.azurecr.io/gait-containers:latest`
- Run it locally to confirm its working - `docker run -p 8000:8000 -d --name gait-fastapi-container gaittestcontainers-12345.azurecr.io/gait-containers:latest`
- Push the container with `docker push [Azure Login server]/[Container name]:[Tag]` 
- Example: `docker push gaittestcontainers-123456.azurecr.io/gait-containers:latest`
- Note: This will take some time, the GAIT image is several gigabytes because of deep learning/LLM packages.
- Go to `Repositories` in your container registry in azure web portal and you should see your image there if it worked 
![ACR Key](./images/acrpush.png)

### Step 5 - Create App Service: 
- Search for `App Service` in Azure marketplace
- Choose `Web App` and select `Create`
![App Service](./images/appservice.png)
- Choose a resource group and an app name
- Choose `Container` and `Linux` for "Operating System" 
- Choose the region the ACR was created in 
- Create a new pricing plan and select `Premium V3 P0V3` 4GB memory and 1 VCPU 
![App Service Setup](./images/servicesetup.png)
- Go to `Container` tab and select ACR for `Image Source`
- Select the ACR you created in step 1 and then select `Admin Credentials`
- Select your docker image you created in step 4
- Set port to `8000`
![App Service Container Setup](./images/servicecontainer.png)
- Go to `Networking` tab and ensure `Enable Public Access` is on 
![App Service Network Setup](./images/servicenetwork.png)
- Leave everything else default or customize as desired. 
- Select `Review and Create`

### Step 6 - Verify Deployment
- After deployment select `Go to resource`. It make take a few mins to spin up and but check the `Logs` tab to see FastAPI output
- Go to the `default domain` url to confirm things are working as expected. Ex: `https://gaitdemo-124456.westus2-01.azurewebsites.net/docs`