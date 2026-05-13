## AWS Deployment: 
-**NOTE:** TODO Figure out elastic beanstalk deployment with eb cli. App runner and lightsail seem to have issues.
- There are many AWS container options for deployment. I went wanted to go with AWS Lightsail container service since its most similar to Azure App Service but I could not get the container service to work. (It has a 60 second timeout but when I run the container locally it takes less than 60 seconds so not sure what is going on there). I also tried AWS App runner but this did not work eiuther

### Step 1 - Create AWS Container Registry: 
- Search for `Elastic Container Registry` (ECR) in AWS console
- Click "Create repository" and make sure its set to a private repo

### Step 2 - AWS CLI: 
- Install the CLI from [here](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- Run `aws configure sso` or use `aws configure` if you have an access key - see guide above for more details 

### Step 3 - Docker CLI Login: 
- Go to ECR and select your repository from the list. Select `View push commands` at the top right. Helpful [link](https://shorts.handsonaws.com/post/using-amazon-ecr-from-cli-with-aws-sso/)
- If using an access key (i.e. you used `aws configure`) - run `aws ecr get-login-password --region YOUR_REGION | docker login --username AWS --password-stdin YOUR_ECR_URL`
- If using sso (i.e. you used `aws configure sso`) - run `aws ecr get-login-password --region YOUR_REGION --profile YOUR_SSO_PROFILE | docker login --username AWS --password-stdin YOUR_ECR_URL`
- Example: `aws ecr get-login-password --region us-east-2 --profile AWS_826281001705_Administrator-826281001705 | docker login --username AWS --password-stdin 826281001705.dkr.ecr.us-east-2.amazonaws.com`

### Step 4 - Docker build and push: 
- Note: Don't forgot to set the correct .env vars for your server before pushing. If using s3 bucket for FEL folder cache be sure to set the proper vars. See more details on `S3 Cache` in `README.md` 
- Build the container with `docker build -t 826281001705.dkr.ecr.us-east-2.amazonaws.com/gait-containers:v1 -f fastapi/Dockerfile .`
- You can also build first and then do a tag after. Ex: `docker tag gait-containers:latest 826281001705.dkr.ecr.us-east-2.amazonaws.com/gait-containers:latest`
- Push the container with `docker push 826281001705.dkr.ecr.us-east-2.amazonaws.com/gait-containers:v1`
- Note: This will take some time, the GAIT image is 9.5GB
- Click on your repository in your container registry in the web ui and you should see your image there if it worked 

### Step 5 - Create App Runner Service: 
- Search for AppRunner in AWS console 
- Select `Create AppRunner service`
- Input the url to your ECR of the image you pushed in the previous step
- I chose `Manual` for deployment trigger but this can be set to `automatic` for automatic redeploys when new docker images are pushed. 
- I chose to `Create a new service role` 
- Select your `Service Name` and machine size - I chose 1 cpu and 4GB of RAM to match the azure deployment
- Set TCP Port to match the dockerfile - in this case port 8000 
- **Important** create a new autoscaling configuration. Set concurrecny to the default `100`. Set min and max instances to `1` and `1`. This is to prevent this scaling down to 0 instance (cold start) and prevent autoscaling up to 25 instances ($$$)
- I set health check timeout to `15 seconds` and interval to `20 seconds`
- `Security`, `Networking`, `Observability`, and `Tags` I left as default
- Click `Create`
- It make take a few mins to spin up and you can click `Open Log` to make sure its working. 
- Go to your url /docs to confirm things are working as expected. Ex: `https://gaitgeoxc.vh92trpj9wrgp.us-east-2.cs.amazonlightsail.com/docs`

### Step 6 - GP Deployment: 
- Point the query existing locations GP Tool to the azure fastAPI server Ex: `https://gaitgeoxc.vh92trpj9wrgp.us-east-2.cs.amazonlightsail.com/` and confirm it runs sucessfully in local ArcGIS Pro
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