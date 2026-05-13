---
icon: material/aws
---

# AWS Deployment
- There are many AWS container options for deployment. The recommended deployment for AWS is AWS Lightsail.
- This guide assumes Docker is setup and installed. 

### Step 1 - Create AWS Container Registry: 
- Search for `Elastic Container Registry` (ECR) in AWS console
- Click "Create repository", give the repo a name, and make sure its set to a private repo. Leave all other settings default and click "Create"

### Step 2 - AWS CLI: 
- Install the AWS CLI from [here](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- Run `aws configure sso` or use `aws configure` if using an access and secret key - see guide above for more details 
- If you've already configured before but need to refresh the sso session use `aws sso login --profile AWS_123456_Administrator-123456` 
- To get a list of profile names go to `~/.aws/config`

### Step 3 - Docker CLI Login: 
- After logging into AWS CLI, use docker to login to the ECR repo.
- This is a helpful [resource](https://shorts.handsonaws.com/post/using-amazon-ecr-from-cli-with-aws-sso/) if using SSO login with AWS cli 
- Go to ECR and select the repository from the list. Select the orange `View push commands` button at the top right ![ECR Push Command](./images/ecr.png)
- If using an access key (i.e. you used `aws configure`) - run `aws ecr get-login-password --region YOUR_REGION | docker login --username AWS --password-stdin YOUR_ECR_URL`
- If using sso (i.e. you used `aws configure sso`) - run `aws ecr get-login-password --region YOUR_REGION --profile YOUR_SSO_PROFILE | docker login --username AWS --password-stdin YOUR_ECR_URL`
- Example: `aws ecr get-login-password --region us-east-2 --profile AWS_123456_Administrator-123456 | docker login --username AWS --password-stdin 1234576.dkr.ecr.us-east-2.amazonaws.com`

### Step 4 - Docker build and push: 
- Don't forgot to set the correct variables in the .env file for the server before pushing.
- Build the container with `docker build -t 123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest -f fastapi/Dockerfile .`
- **Note:** AWS Lightsail VM instances are amd64. If using a M1 Mac make sure platform is specified - `docker build --platform linux/amd64 -t 123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest -f fastapi/Dockerfile .`
- Or build first and then do a tag after. Ex: `docker tag gait-containers:latest 123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest`
- Run it locally to confirm its working - `docker run -p 8000:8000 -d --name gait-fastapi-container 123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest`
- Push the container with `docker push 12346.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest`
- Note: This will take some time, the GAIT image is several gigabytes because of deep learning/LLM packages.
- After the command is done uploading the image, click on the repo in ECR in the AWS console. If everything worked an image should appear. Ex: `123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest`

### Step 5 - Create Container Service on Lightsail: 
- Search for Lightsail in AWS console 
- Select `Containers` then `Create container service`
![Initialize Light Sail](./images/initlightsail.png)
- Select region, ex: `us-east-2`
- Select container size as $80 `Large - 4GB RAM + 2 CPU` 
- Chose 1 for the scale 
![Create Light Container Service](./images/createcontainerservice.png)
- Don't select `Set up your first deployment` for now. Since we using a private repository for the container we must first create the container service 
- Set the name for the container service and then create. 
![Create Light Container Service 2](./images/createcontainerservice2.png)

### Step 6 - Deploy container on Lightsail: 
- In the Lightsail Console, open the container service.
- Click "Deployments" > "Create your first deployment".
![Create First Deployment](./images/createfirstdeployment.png)
- Enter Container name.
- For image enter the url to the docker container pushed into ECR. Ex: `123456.dkr.ecr.us-east-2.amazonaws.com/gait-containers:v1`
- A popup should appear to authorize if the container is in a private ECR 
![Authorize Private Image 1](./images/authorizeimage1.png)
![Authorize Private Image 2](./images/authorizeimage2.png)
- Expose port 8000 via HTTP (or whatever port is defined in the dockerfile)
![Expose HTTP](./images/exposeHTTP.png)
- At the bottom set the `public endpoint` to be the container defined above. Also set this to port 8000 (or whatever port is defined in the dockerfile).
- Change health check path to `/health`. 
- Click `Show all settings` and set `Health checkout time seconds` to `60`. Set `Health check interval seconds` to `61`. 
![Public Endpoint](./images/publicendpoint.png)
- Click `Save and Deploy`

### Step 7 - Verify Deployment
- It make take a few mins to spin up. Click `Open Log` to make sure its working. 
- Open the lightsail url to confirm things are working as expected after healthy state is achieved. Ex: `https://gait.12356.us-east-2.cs.amazonlightsail.com/docs`

### Custom Domain Name 
If custom domain name is desired over the amazonlightsail.com default domain name - follow the documentation [here](https://docs.aws.amazon.com/en_us/lightsail/latest/userguide/amazon-lightsail-enabling-container-services-custom-domains.html) to add a custom one