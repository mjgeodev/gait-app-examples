---
icon: material/rocket-launch
---

# Using GAIT with ArcGIS Pro
GAIT integrates directly with ArcGIS Pro through the **GAITAdmin** toolbox. This toolbox prepares the knowledge base for the Generative AI Toolkit, serving as a bridge between your existing GIS data and AI-powered conversational analysis.

If you haven't already, install GAIT using the **[installation guide](../../installation.md)**.

---

## Add Toolbox to ArcGIS Pro
1. Open ArcGIS Pro.
2. Under `Project → Package Manager → Active Environment`, ensure it is set to your conda environment `gen-ai-toolkit`.
3. Go to **Catalog Pane** → Right-click `Toolboxes`.
4. Select **Add Toolbox**.
5. Navigate to your `gen-ai-toolkit/toolboxes/` folder.
6. Select `GAITAdmin.pyt`.
7. Click **OK**.

You should now see `GAITAdmin` toolbox with a list of tools
![Toolbox](images/toolbox.png){ width="400" }

---

## Running the Toolbox
One of the most important tools in the GAITAdmin toolbox is **Prepare Existing Locations**.  
This tool generates comprehensive metadata, field hints, and embeddings for feature layers.  
The metadata is used throughout the GAIT ecosystem, including in FastAPI. The output of the Prepare Existing Locations is often referred to as the GAIT "Knowledge Base". 

### Prepare Existing Locations:
1. Open the **Prepare Existing Locations** tool.
2. Select the layers you want to include or exclude during metadata generation.
3. Leave other parameters as default — for more details, see the **[GAITAdmin Toolbox Reference](gaitadmin.md)**.
4. Take note of the `Metadata Path` (defaults to your Pro project environment).
5. Once the process finishes, check the `Metadata Path` — you should see several `.json` files in that directory.

![Prepare Existing Locations](images/pel.png){ width="400" }

### Select Existing Locations
1. After running the **Prepare Existing Locations** tool open the **Select Existing Locations** tool. 
2. To confirm the metadata generation worked, ask a simple question about your dataset. 
3. If everything worked you should see the selection on the map update. 
![Select Existing Locations](images/sel.png){ width="1000" }

--- 

## Metadata Hints 
Hints are short text descriptions that can be added to your data to help give the LLM more context for specific columns to reduce hallucination. For example: a state column needs all of its values capitalized - `CALIFORNIA`, so adding a hint `All state names should be fully capitalized` helps prevent the LLM from making the state name `California`

### Enable Metadata Settings in ArcGIS Pro 
1. Open ArcGIS Pro.
2. Open the `Options` menu and look for `Metadata`
3. Set `Metadata Style` to `ISO 19139 Metadata Implementation Specification` and set `Metadata Editor` to `ArcGIS Metadata Editor`
![Metadata Settings](images/metasettings.png){ width="1000" }

### Create Hints 
1. Find your data in the catalog pane, right click and select `Edit Metadata` 
2. Within the metadata editor find the field you want to add a hint for. Add the hint under `Field Description` (Ex: `The number of passengers per trip.`) then select save in the top left. 
![Hint Metadata](images/meta.png){ width="1000" }
3. Rerun the Prepare Existing Locations tool and check the .json file produced. You should now see a hint added under your column name.
![Hint Metadata json](images/metajson.png){ width="1000" }

---

For more details on the other GAITAdmin tools, see the **[GAITAdmin Toolbox Reference](gaitadmin.md)**.
