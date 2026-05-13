# -*- coding: utf-8 -*-

import os
import sys

# Add the directory containing this pyt file to sys.path for relative imports
sys.path.insert(0, os.path.dirname(__file__))

# https://devtopia.esri.com/ArcGISPro/Python/wiki/Custom-Python-Registry-Keys-and-Environment-Variables
# sys.path.insert(
#     0,
#     os.path.join(
#         os.environ["APPDATA"],
#         "python",
#         f"python{sys.version_info[0]}{sys.version_info[1]}",
#         "site-packages")
# )

import importlib
import transformers
import litellm
from litellm.caching.caching import Cache

import felembeddings
import feltoolbase
import fel0tool
import fel1tool
import fel2tool
import felupdate
import felselect
import felprompt
import configtool
import settingstool
import cimtool
import credentialtool
import felprepare
import hideupdatetool
import setdefinitionquery
import createsubtypes
import summ_stat_tool
import summ_within_tool
import routestool

importlib.reload(felembeddings)
importlib.reload(feltoolbase)
importlib.reload(fel0tool)
importlib.reload(fel1tool)
importlib.reload(fel2tool)
importlib.reload(felprepare)
importlib.reload(felupdate)
importlib.reload(felselect)
importlib.reload(felprompt)
importlib.reload(configtool)
importlib.reload(settingstool)
importlib.reload(cimtool)
importlib.reload(credentialtool)
importlib.reload(hideupdatetool)
importlib.reload(setdefinitionquery)
importlib.reload(createsubtypes)
importlib.reload(summ_stat_tool)
importlib.reload(summ_within_tool)
importlib.reload(routestool)

from fel0tool import FEL0Tool
from fel1tool import FEL1Tool
from fel2tool import FEL2Tool
from felupdate import FELUpdate
from felselect import FELSelect
# from felprompt import FELPrompt
from configtool import ConfigTool
from settingstool import SettingsTool
# from cimtool import CIMTool
# from credentialtool import CredentialTool
from felprepare import FELPrepare
from hideupdatetool import HideUpdateTool
from setdefinitionquery import SetDefinitionQuery
# from createsubtypes import CreateSubtypes
from summ_stat_tool import SummStatTool
from summ_within_tool import SummWithinTool
from routestool import RoutesTool

# litellm._turn_on_debug()
litellm.cache = Cache()
transformers.logging.set_verbosity_error()


class Toolbox:
    def __init__(
            self,
    ):
        self.label = "GAIT Toolkit"
        self.alias = "GAITToolkit"
        self.tools = [
            FELPrepare,
            FELSelect,
            ConfigTool,
            SettingsTool,
            FEL0Tool,
            FEL1Tool,
            FEL2Tool,
            FELUpdate,
            # FELPrompt,
            # CIMTool,
            # CredentialTool,
            SummStatTool,
            SummWithinTool,
            RoutesTool,
            HideUpdateTool,
            SetDefinitionQuery,
            # CreateSubtypes,
        ]
