# The Gen Ai Toolkit public doc site

https://esrips.github.io/gen-ai-toolkit

The Gen Ai Toolkit doc site is built with the following open source tools:
- https://github.com/mkdocs/mkdocs
- https://github.com/squidfunk/mkdocs-material
- https://github.com/danielfrg/mkdocs-jupyter

## Contributing for Developers - Edit Locally
### 1. Clone the repo 
```bash 
https://github.com/EsriPS/gen-ai-toolkit.git
cd gen-ai-toolkit
```

### 2. Activate your desired python environment and install packages.
With conda:
```bash
conda activate gen-ai-toolkit
cd docs
pip install -r requirements.txt
```

With uv
```bash
uv venv
source .venv/bin/activate
cd docs
pip install -r requirements.txt
```
**Note:** the requirements.txt is within /docs/requirements.txt

### 3. Start the local dev server with 
```bash
mkdocs serve --livereload
```
**Note:** If seeing long compile times with jupyter notebooks being built consider commenting out the notebooks section in mkdocs.yml file or serve the site with dirty command. Keep in mind dirty command can cause issues if editing the navigation tabs.
```bash 
mkdocs serve --livereload --dirty
```

### 4. Make desired changes to markdown files. 
The server should live refresh changes made.

### 5. Once changes look okay locally, checkout a new branch with 
``` bash
git switch -c yourbranchname
```

Add your changes 
```bash 
git add . 
git commit -m "your doc changes" 
git push -u origin yourbranchname
``` 

### 6. Open a PR on GitHub
No need to run a mkdocs build command locally, Github actions handles this automatically when a PR is merged into main.

## Contributing for Users - Edit on GitHub Web Editor 
### 1. Create a new branch 
On the github repo select `Branches` 

![Branches](docs/images/branches.png)

Select the green New Branch button in the top right

![New Branch](docs/images/newbranch.png)

Enter your branch name and make sure to set source as main. 

![Branch Source](docs/images/branchsource.png)

Select your branch from the list by clicking on the blue text.

![Select Branch](docs/images/selectbranch.png)

You should now be browsing the repo at your new branch and the url in the top should change for example https://github.com/EsriPS/gen-ai-toolkit/tree/mynewdocsbranchhere


### 2. Add or edit a file
Navigate to the `/docs` folder. Navigate to the section you want to edit, then do `Add file->Create new file`. 
![Add File](docs/images/addfile.png)

Or find the file you want to edit and select `Edit->In place`
![Edit File](docs/images/editfile.png)

Add your markdown contents and preview the results

### 2. Committing changes 
After you are satisfied with adding/modifying the markdown file select `Commit Changes`
![Commit](docs/images/commit.png)

**⚠️ Important ⚠️** - Select the option `Commit directly to the <yourbranchnamehere> branch`. 

If you don't see your branch name here, copy your changes locally to a text file so you don't lose them and then go back to step 1 and make sure you have selected your branch or create a new branch. 

![Branch](docs/images/branchcommit.png)

### 3. Update yml file
If adding a new page or new section, edit the `mkdocs.yml` file to add a new section/page. Select `Commit Changes` again. 

### 4. Open a pull request
After modifying all of your desired markdown files in the web editor on your own branch, its time to open a PR so other GAIT developers can review your changes and merge them in for everyone to see! 

Select the Pull Requests tab and then select the green `New pull request` button 

![PR Menu](docs/images/prmenu.png)

Make sure the lefthand branch is set to main and the righthand branch is set to your branch. Then select the green `Create pull request` button 

![PR Branches](docs/images/prcompare.png)

Enter in a title and description and then select the green `Create pull request` button. 

![PR Title](docs/images/prtitle.png)

Contact the GAIT developers to let them know you have a PR ready for feedback for doc changes! 

## Github Actions 
On a push to main - we build the docs with mkdocs and publish directly to github pages on this repo. It is published to https://esrips.github.io/gen-ai-toolkit
 
## TODO: 
- Add more detailed API reference that generates from the gait python package function docstrings 
- Add more sample notebooks 
- Improve Concepts section
- Add more examples to `Gait In Action`
- consider moving to Zensical https://zensical.org/docs/get-started/. Zensical does not have jupyter support at the time of writing this Dec 2025 so I opted for mkdocs which does have support with a plugin. 

## Resources
- Mkdocs example that inspired the GAIT site - https://github.com/Samreay/ChainConsumer
- Zensical example that we could consider in the future - https://github.com/owid/etl
- In the future if we want a dev site and production site I accomplished this previously with github actions. See my stackoverflow post https://stackoverflow.com/a/79851499/7789281 for more details
