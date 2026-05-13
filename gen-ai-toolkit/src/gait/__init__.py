import warnings
from typing import TYPE_CHECKING

# Suppress Pydantic serializer warnings from LiteLLM's internal logging.
# LiteLLM's telemetry processing (in litellm_core_utils/litellm_logging.py) calls
# model_dump() on OpenAI response objects without mode="python", which triggers
# Pydantic serializer warnings about unexpected field counts. This is harmless -
# the serialization works correctly. Note: Our code now uses mode="python" for
# all serialization, but we can't control what LiteLLM does internally.
warnings.filterwarnings("ignore", message=".*Pydantic serializer warnings.*", category=UserWarning)

if TYPE_CHECKING:
    # Import all types for type checking but avoid runtime imports
    from .agency import Agency
    from .agent import Agent, AgentResponse
    from .encoder import Encoder, EncoderLocal, EncoderLitellm, EncoderFastembed
    from .u_agent import UAgent
    from .vss import VSS, VSSNumpy
    from .actions import Actions
    from .chat import (
        ChatAgent,
        ChatDataFEL,
        ChatDataFEL1,
        ChatDataFEL2,
        ChatDataFeatureSet,
        ChatDataNume,
        ChatDataOID,
        ChatDataRecordSet,
        ChatDataSummStat,
        ChatDataSummWithin,
        ChatDataTable,
        ChatDataText,
        ChatEnd,
        ChatFlow,
        ChatFlow2,
        ChatLayerWhere,
        ChatNode0,
        ChatNode1,
        ChatNode2,
        ChatNodeFEL1,
        ChatNodeFEL2,
        ChatResponse,
        ChatRouter,
    )
    from .field_statistic import FieldStatistic
    from .dialog import (
        Dialog,
        DialogInMemory,
        DialogManager,
        DialogManagerInMemory,
        DialogSlidingWindow,
        DialogSummarizing,
    )
    from .fel import (
        Column,
        FEL,
        FEL0,
        FEL1,
        FEL1ToDuckDB,
        FEL1ToSQL,
        FEL2,
        FEL2ToDuckDB,
        FEL2ToSQL,
        FELFlow,
        FELFlow2,
        FELFlowBase,
        FELNode,
        FELNode0,
        FELNode1,
        FELNode2,
        FELTextMeta,
        FELToDuckDB,
        FELToSQL,
        Layer,
        Layers,
        TextMeta,
    )
    from .flow import (
        CNode,
        Flow,
        FlowState,
        Node,
        NodeNoop,
        PNode,
        flow_to_mermaid,
        flow_to_nodes_edges,
        FlowRepr,
        NodeRepr,
        EdgeRepr,
    )
    from .license import (
        LicenseError,
        LicenseManager,
        requires_license,
    )
    from .mao import MAO, MAO2
    from .mcp_agent import MCPAgent
    from .mcp_server import (
        MCPServer,
        MCPServerFake,
        MCPServerSSE,
        MCPServerStdio,
        MCPServerStreamableHTTP,
    )
    from .monad import Empty, Option, Some, empty, option, safe, some
    from .observer import (
        Observer,
        ObserverBase,
        ObserverNoop,
    )
    from .observer_console import ObserverConsole
    from .observer_langfuse import ObserverLangfuse
    from .observer_logging import ObserverLogging
    from .observer_loguru import ObserverLoguru
    from .operator import Supervisor, SupervisorLLM, Operator, OperatorLLM
    from .params_factory import ParamsCallable, ParamsFactory, KVFactory, ParamsPPrint
    from .fastapi import ResponseMessage
    from .fastapi import ResponseFELOID
    from .fastapi import ResponseFELGeo
    from .fastapi import FELOID
    from .fastapi import FELOIDArcpy
    from .fastapi import FELOIDDuckDB
    from .fastapi import FELGeo
    from .fastapi import FELGeoArcpy
    from .fastapi import FELGeoDuckDB
    from .router import (
        Route,
        RouteScore,
        RouterEncoder,
        RouterEncoderFastembed,
        RouterEncoderLiteLLM,
        RouterEncoderLocal,
        RouterIndex,
        RouterIndexLocal,
        Routes,
        SemanticRouter,
    )
    from .feedback import (
        Feedback,
        FeedbackManager,
        FeedbackCSV,
        FeedbackJSON,
        FeedbackSQL,
        FEEDBACK_PROVIDERS,
        FEEDBACK_PREFIXES,
    )
    from .kbase import KBase
    from .kb_manager import KBEntry, KBManager, KBModel
    from .task import TaskInfo, TaskStatus, TaskManager, TaskManagerInMemory
    from .scratchpad import (
        Scratchpad,
        ScratchpadInMemory,
    )
    from .stop_words import (
        OperatorReplacer,
        StopWords,
        StopWordsNLTK,
        StopWordsNoop,
        StopWordsSimple,
    )
    from .skill import Skill
    from .summ_stat import (
        SummaryStatisticModel,
        SummaryStatisticCollection,
        SummaryStatisticTextMeta,
        SummaryStatisticText,
        SummaryStatisticJSON,
        SummaryStatisticGenerator,
        SummaryStatisticDuckdb,
        SummStatArcpy,
        SummStatSumm,
    )
    from .summ_within import (
        SummarizeWithinModel,
        SummarizeWithinCollection,
        SummarizeWithinTextMeta,
        SummarizeWithinText,
        SummarizeWithinJSON,
        SummarizeWithinGenerator,
        SummarizeWithinDuckdb,
        SummarizeWithinArcpy,
    )
    from .subtypes import LayerNameCode, LayerSubtypes, NameCode
    from .token import AzureADToken, TokenManagerABC, TokenManagerNoop, TokenManagerURL

    from .types import MessageRole, MessageType
    from .utils import (
        a_message,
        function_to_tool,
        get_search_distance,
        generate_small_uuid,
        get_filesystem,
        i_message,
        image_to_url,
        pydantic_to_tool,
        s_message,
        t_message,
        u_message,
    )

# Alphabetically organized public API
__all__ = [
    # Core Components
    "Agency",
    "Agent",
    "AgentResponse",
    "UAgent",
    # Encoder
    "Encoder",
    "EncoderLocal",
    "EncoderLitellm",
    "EncoderFastembed",
    # VSS
    "VSS",
    "VSSNumpy",
    "Dialog",
    "DialogInMemory",
    "DialogSlidingWindow",
    "DialogSummarizing",
    "DialogManager",
    "DialogManagerInMemory",
    # Monad Types
    "Empty",
    "Option",
    "Some",
    # FEL Components
    "Column",
    "ColumnType",
    "FEL",
    "FEL0",
    "FEL1",
    "FEL1ToDuckDB",
    "FEL1ToSQL",
    "FEL2",
    "FEL2ToDuckDB",
    "FEL2ToSQL",
    "FELFlow",
    "FELFlow2",
    "FELFlowBase",
    "FELNode",
    "FELNode0",
    "FELNode1",
    "FELNode2",
    "FELTextMeta",
    "FELToDuckDB",
    "FELToSQL",
    # Feedback Components
    "Feedback",
    "FeedbackCSV",
    "FeedbackManager",
    "FEEDBACK_PROVIDERS",
    "FEEDBACK_PREFIXES",
    # Flow Components
    "CNode",
    "Flow",
    "FlowState",
    "Node",
    "NodeNoop",
    "PNode",
    "FlowRepr",
    "NodeRepr",
    "EdgeRepr",
    "flow_to_mermaid",
    "flow_to_nodes_edges",
    "Graph",
    "Graphs",
    # Data Types
    "Layer",
    "Layers",
    "MessageRole",
    "MessageType",
    # Services
    "MAO",
    "MAO2",
    "MCPAgent",
    "MCPServer",
    "MCPServerFake",
    "MCPServerSSE",
    "MCPServerStdio",
    "MCPServerStreamableHTTP",
    # Observers
    "Observer",
    "ObserverBase",
    "ObserverConsole",
    "ObserverLangfuse",
    "ObserverLogging",
    "ObserverLoguru",
    "ObserverNoop",
    # Operators
    "Operator",
    "OperatorLLM",
    "Supervisor",
    "SupervisorLLM",
    # ParamsFactory
    "ParamsCallable",
    "ParamsFactory",
    "KVFactory",
    "ParamsPPrint",
    # Storage
    "Scratchpad",
    "ScratchpadInMemory",
    # Metadata
    "TextMeta",
    # Subtypes
    "LayerNameCode",
    "LayerSubtypes",
    "NameCode",
    # KBase
    "KBase",
    "KBEntry",
    "KBManager",
    "KBModel",
    # Task
    "TaskInfo",
    "TaskManager",
    "TaskManagerInMemory",
    "TaskStatus",
    # StopWords
    "OperatorReplacer",
    "StopWords",
    "StopWordsNoop",
    "StopWordsNLTK",
    "StopWordsSimple",
    # Token Management
    "AzureADToken",
    "TokenManagerABC",
    "TokenManagerNoop",
    "TokenManagerURL",
    # Utility Functions (alphabetical)
    "a_message",
    "empty",
    "function_to_tool",
    "get_search_distance",
    "generate_small_uuid",
    "get_filesystem",
    # "get_query_definition",
    "i_message",
    "image_to_url",
    # "is_sql_valid",
    "option",
    "pydantic_to_tool",
    "s_message",
    "safe",
    "some",
    "t_message",
    "u_message",
    # Router
    "Route",
    "RouteScore",
    "SemanticRouter",
    "RouterEncoder",
    "RouterEncoderLocal",
    "RouterEncoderFastembed",
    "RouterEncoderLiteLLM",
    "RouterEncoder",
    "RouterIndex",
    "RouterIndexLocal",
    "Routes",
    # FastAPI
    "ResponseMessage",
    "ResponseFELOID",
    "ResponseFELGeo",
    "FELOID",
    "FELOIDArcpy",
    "FELOIDDuckDB",
    "FELGeo",
    "FELGeoArcpy",
    "FELGeoDuckDB",
    # Skill
    "Skill",
    "Skills",
    # Summary Statistics
    "ChatDataSummStat",
    "FieldStatistic",
    "SummaryStatisticModel",
    "SummaryStatisticCollection",
    "SummaryStatisticTextMeta",
    "SummaryStatisticText",
    "SummaryStatisticJSON",
    "SummaryStatisticGenerator",
    "SummaryStatisticDuckdb",
    "SummStatArcpy",
    "SummStatSumm",
    # Summarize Within
    "SummarizeWithinModel",
    "SummarizeWithinCollection",
    "SummarizeWithinTextMeta",
    "SummarizeWithinText",
    "SummarizeWithinJSON",
    "SummarizeWithinGenerator",
    "SummarizeWithinDuckdb",
    "SummarizeWithinArcpy",
    "Actions",
    # Chat
    "ChatAgent",
    "ChatDataFEL",
    "ChatDataFEL1",
    "ChatDataFEL2",
    "ChatDataFeatureSet",
    "ChatDataRecordSet",
    "ChatDataNume",
    "ChatDataOID",
    "ChatDataSummWithin",
    "ChatDataTable",
    "ChatDataText",
    "ChatEnd",
    "ChatFlow",
    "ChatFlow2",
    "ChatLayerWhere",
    "ChatNode0",
    "ChatNode1",
    "ChatNode2",
    "ChatNodeFEL1",
    "ChatNodeFEL2",
    "ChatResponse",
    "ChatRouter",
    # License
    "LicenseError",
    "LicenseManager",
    "requires_license",
]

# Lazy import mapping for performance optimization
_LAZY_IMPORTS = {
    # Agency
    "Agency": ("agency", "Agency"),
    # Agent
    "Agent": ("agent", "Agent"),
    "AgentResponse": ("agent", "AgentResponse"),
    "UAgent": ("u_agent", "UAgent"),
    # Encoder
    "Encoder": ("encoder", "Encoder"),
    "EncoderLocal": ("encoder", "EncoderLocal"),
    "EncoderLitellm": ("encoder", "EncoderLitellm"),
    "EncoderFastembed": ("encoder", "EncoderFastembed"),
    # VSS
    "VSS": ("vss", "VSS"),
    "VSSNumpy": ("vss", "VSSNumpy"),
    # Actions
    "Actions": ("actions", "Actions"),
    # Chat - Lazy loaded to avoid heavy FEL dependency chain
    "ChatAgent": ("chat.chat_agent", "ChatAgent"),
    "ChatDataFEL": ("chat.chat_response", "ChatDataFEL"),
    "ChatDataFeatureSet": ("chat.chat_response", "ChatDataFeatureSet"),
    "ChatDataRecordSet": ("chat.chat_response", "ChatDataRecordSet"),
    "ChatDataNume": ("chat.chat_response", "ChatDataNume"),
    "ChatDataOID": ("chat.chat_response", "ChatDataOID"),
    "ChatDataTable": ("chat.chat_response", "ChatDataTable"),
    "ChatDataText": ("chat.chat_response", "ChatDataText"),
    "ChatDataFEL1": ("chat.chat_data_fel1", "ChatDataFEL1"),
    "ChatDataFEL2": ("chat.chat_data_fel2", "ChatDataFEL2"),
    "ChatDataSummStat": ("chat.chat_response", "ChatDataSummStat"),
    "ChatDataSummWithin": ("chat.chat_data_summ_within", "ChatDataSummWithin"),
    "ChatEnd": ("chat.chat_end", "ChatEnd"),
    "ChatFlow": ("chat.chat_flow", "ChatFlow"),
    "ChatFlow2": ("chat.chat_flow", "ChatFlow2"),
    "ChatLayerWhere": ("chat.chat_layer_where", "ChatLayerWhere"),
    "ChatNode0": ("chat.chat_node0", "ChatNode0"),
    "ChatNode1": ("chat.chat_node1", "ChatNode1"),
    "ChatNode2": ("chat.chat_node2", "ChatNode2"),
    "ChatNodeFEL1": ("chat.chat_node_fel1", "ChatNodeFEL1"),
    "ChatNodeFEL2": ("chat.chat_node_fel2", "ChatNodeFEL2"),
    "ChatResponse": ("chat.chat_response", "ChatResponse"),
    "ChatRouter": ("chat.chat_router", "ChatRouter"),
    "FieldStatistic": ("field_statistic", "FieldStatistic"),
    # Dialog
    "Dialog": ("dialog", "Dialog"),
    "DialogInMemory": ("dialog", "DialogInMemory"),
    "DialogSlidingWindow": ("dialog", "DialogSlidingWindow"),
    "DialogSummarizing": ("dialog", "DialogSummarizing"),
    "DialogManager": ("dialog", "DialogManager"),
    "DialogManagerInMemory": ("dialog", "DialogManagerInMemory"),
    # FEL
    "Column": ("fel.fel_column", "Column"),
    "ColumnType": ("fel.fel_column", "ColumnType"),
    "FEL": ("fel.fel_fel", "FEL"),
    "FEL0": ("fel.fel_base", "FEL0"),
    "FEL1": ("fel.fel_base", "FEL1"),
    "FEL1ToDuckDB": ("fel.fel1_to_duckdb", "FEL1ToDuckDB"),
    "FEL1ToSQL": ("fel.fel1_to_sql", "FEL1ToSQL"),
    "FEL2": ("fel.fel_base", "FEL2"),
    "FEL2ToDuckDB": ("fel.fel2_to_duckdb", "FEL2ToDuckDB"),
    "FEL2ToSQL": ("fel.fel2_to_sql", "FEL2ToSQL"),
    "FELFlow": ("fel.fel_flow", "FELFlow"),
    "FELFlow2": ("fel.fel_flow", "FELFlow2"),
    "FELFlowBase": ("fel.fel_flow", "FELFlowBase"),
    "FELNode": ("fel.fel_node", "FELNode"),
    "FELNode0": ("fel.fel_node", "FELNode0"),
    "FELNode1": ("fel.fel_node", "FELNode1"),
    "FELNode2": ("fel.fel_node", "FELNode2"),
    "FELTextMeta": ("fel.fel_text_meta", "FELTextMeta"),
    "FELToDuckDB": ("fel.fel_to_duckdb", "FELToDuckDB"),
    "FELToSQL": ("fel.fel_to_sql", "FELToSQL"),
    "Layer": ("fel.fel_layer", "Layer"),
    "Layers": ("fel.fel_layers", "Layers"),
    "TextMeta": ("fel.fel_base", "TextMeta"),
    # Graph
    "Graph": ("graph", "Graph"),
    "Graphs": ("graphs", "Graphs"),
    # KBase
    "KBase": ("kbase", "KBase"),
    "KBEntry": ("kb_manager", "KBEntry"),
    "KBManager": ("kb_manager", "KBManager"),
    "KBModel": ("kb_manager", "KBModel"),
    # Subtypes
    "LayerNameCode": ("subtypes", "LayerNameCode"),
    "LayerSubtypes": ("subtypes", "LayerSubtypes"),
    "NameCode": ("subtypes", "NameCode"),
    # Task
    "TaskInfo": ("task", "TaskInfo"),
    "TaskManager": ("task", "TaskManager"),
    "TaskManagerInMemory": ("task", "TaskManagerInMemory"),
    "TaskStatus": ("task", "TaskStatus"),
    # Feedback
    "Feedback": ("feedback", "Feedback"),
    "FeedbackCSV": ("feedback", "FeedbackCSV"),
    "FeedbackJSON": ("feedback", "FeedbackJSON"),
    "FeedbackManager": ("feedback", "FeedbackManager"),
    "FeedbackSQL": ("feedback", "FeedbackSQL"),
    "FEEDBACK_PROVIDERS": ("feedback", "FEEDBACK_PROVIDERS"),
    "FEEDBACK_PREFIXES": ("feedback", "FEEDBACK_PREFIXES"),
    # Flow
    "CNode": ("flow.flow_cnode", "CNode"),
    "Flow": ("flow.flow_base", "Flow"),
    "FlowState": ("flow.flow_base", "FlowState"),
    "Node": ("flow.flow_base", "Node"),
    "NodeNoop": ("flow.flow_base", "NodeNoop"),
    "PNode": ("flow.flow_pnode", "PNode"),
    "FlowRepr": ("flow.flow_repr", "FlowRepr"),
    "NodeRepr": ("flow.flow_repr", "NodeRepr"),
    "EdgeRepr": ("flow.flow_repr", "EdgeRepr"),
    "flow_to_mermaid": ("flow.flow_to", "flow_to_mermaid"),
    "flow_to_nodes_edges": ("flow.flow_to", "flow_to_nodes_edges"),
    # License
    "LicenseError": ("license", "LicenseError"),
    "LicenseManager": ("license", "LicenseManager"),
    "requires_license": ("license", "requires_license"),
    # MAO
    "MAO": ("mao", "MAO"),
    "MAO2": ("mao", "MAO2"),
    # MCP
    "MCPAgent": ("mcp_agent", "MCPAgent"),
    "MCPServer": ("mcp_server", "MCPServer"),
    "MCPServerFake": ("mcp_server", "MCPServerFake"),
    "MCPServerSSE": ("mcp_server", "MCPServerSSE"),
    "MCPServerStdio": ("mcp_server", "MCPServerStdio"),
    "MCPServerStreamableHTTP": ("mcp_server", "MCPServerStreamableHTTP"),
    # Monad
    "Empty": ("monad", "Empty"),
    "Option": ("monad", "Option"),
    "Some": ("monad", "Some"),
    "empty": ("monad", "empty"),
    "option": ("monad", "option"),
    "safe": ("monad", "safe"),
    "some": ("monad", "some"),
    # Observer
    "Observer": ("observer", "Observer"),
    "ObserverBase": ("observer", "ObserverBase"),
    "ObserverConsole": ("observer_console", "ObserverConsole"),
    "ObserverLangfuse": ("observer_langfuse", "ObserverLangfuse"),
    "ObserverLogging": ("observer_logging", "ObserverLogging"),
    "ObserverLoguru": ("observer_loguru", "ObserverLoguru"),
    "ObserverNoop": ("observer", "ObserverNoop"),
    # Operator
    "Operator": ("operator", "Operator"),
    "OperatorLLM": ("operator", "OperatorLLM"),
    "Supervisor": ("operator", "Supervisor"),
    "SupervisorLLM": ("operator", "SupervisorLLM"),
    # Router
    "Route": ("router.route", "Route"),
    "RouteScore": ("router.route_score", "RouteScore"),
    "RouterEncoder": ("router.router_encoder", "RouterEncoder"),
    "RouterEncoderLocal": ("router.router_encoder", "RouterEncoderLocal"),
    "RouterEncoderFastembed": (
        "router.router_encoder_fastembed",
        "RouterEncoderFastembed",
    ),
    "RouterEncoderLiteLLM": ("router.router_encoder_litellm", "RouterEncoderLiteLLM"),
    "RouterIndex": ("router.router_index", "RouterIndex"),
    "RouterIndexLocal": ("router.router_index", "RouterIndexLocal"),
    "Routes": ("router.routes", "Routes"),
    # FastAPI
    "ResponseMessage": ("fastapi.response_message", "ResponseMessage"),
    "ResponseFELOID": ("fastapi.response_fel_oid", "ResponseFELOID"),
    "ResponseFELGeo": ("fastapi.response_fel_geo", "ResponseFELGeo"),
    "FELOID": ("fastapi.fel_oid", "FELOID"),
    "FELOIDArcpy": ("fastapi.fel_oid_arcpy", "FELOIDArcpy"),
    "FELOIDDuckDB": ("fastapi.fel_oid_duckdb", "FELOIDDuckDB"),
    "FELGeo": ("fastapi.fel_geo", "FELGeo"),
    "FELGeoArcpy": ("fastapi.fel_geo_arcpy", "FELGeoArcpy"),
    "FELGeoDuckDB": ("fastapi.fel_geo_duckdb", "FELGeoDuckDB"),
    # Router
    "SemanticRouter": ("router.semantic_router", "SemanticRouter"),
    # Scratchpad
    "Scratchpad": ("scratchpad", "Scratchpad"),
    "ScratchpadInMemory": ("scratchpad", "ScratchpadInMemory"),
    # StopWords
    "OperatorReplacer": ("stop_words", "OperatorReplacer"),
    "StopWords": ("stop_words", "StopWords"),
    "StopWordsNoop": ("stop_words", "StopWordsNoop"),
    "StopWordsNLTK": ("stop_words", "StopWordsNLTK"),
    "StopWordsSimple": ("stop_words", "StopWordsSimple"),
    # ParamsFactory
    "ParamsCallable": ("params_factory", "ParamsCallable"),
    "ParamsFactory": ("params_factory", "ParamsFactory"),
    "KVFactory": ("params_factory", "KVFactory"),
    "ParamsPPrint": ("params_factory", "ParamsPPrint"),
    # Skill
    "Skill": ("skill", "Skill"),
    "Skills": ("skills", "Skills"),
    # Summary Statistics
    "SummaryStatisticModel": ("summ_stat", "SummaryStatisticModel"),
    "SummaryStatisticCollection": ("summ_stat", "SummaryStatisticCollection"),
    "SummaryStatisticTextMeta": ("summ_stat", "SummaryStatisticTextMeta"),
    "SummaryStatisticText": ("summ_stat", "SummaryStatisticText"),
    "SummaryStatisticJSON": ("summ_stat", "SummaryStatisticJSON"),
    "SummaryStatisticGenerator": ("summ_stat", "SummaryStatisticGenerator"),
    "SummaryStatisticDuckdb": ("summ_stat", "SummaryStatisticDuckdb"),
    "SummStatArcpy": ("summ_stat", "SummStatArcpy"),
    "SummStatSumm": ("summ_stat", "SummStatSumm"),
    # Summarize Within
    "SummarizeWithinModel": ("summ_within", "SummarizeWithinModel"),
    "SummarizeWithinCollection": ("summ_within", "SummarizeWithinCollection"),
    "SummarizeWithinTextMeta": ("summ_within", "SummarizeWithinTextMeta"),
    "SummarizeWithinText": ("summ_within", "SummarizeWithinText"),
    "SummarizeWithinJSON": ("summ_within", "SummarizeWithinJSON"),
    "SummarizeWithinGenerator": ("summ_within", "SummarizeWithinGenerator"),
    "SummarizeWithinDuckdb": ("summ_within", "SummarizeWithinDuckdb"),
    "SummarizeWithinArcpy": ("summ_within", "SummarizeWithinArcpy"),
    # Token
    "AzureADToken": ("token", "AzureADToken"),
    "TokenManagerABC": ("token", "TokenManagerABC"),
    "TokenManagerNoop": ("token", "TokenManagerNoop"),
    "TokenManagerURL": ("token", "TokenManagerURL"),
    # Types
    "MessageRole": ("types", "MessageRole"),
    "MessageType": ("types", "MessageType"),
    # Utils
    "a_message": ("utils", "a_message"),
    "function_to_tool": ("utils", "function_to_tool"),
    "get_search_distance": ("utils", "get_search_distance"),
    "generate_small_uuid": ("utils", "generate_small_uuid"),
    "get_filesystem": ("utils", "get_filesystem"),
    "i_message": ("utils", "i_message"),
    "image_to_url": ("utils", "image_to_url"),
    "pydantic_to_tool": ("utils", "pydantic_to_tool"),
    "s_message": ("utils", "s_message"),
    "t_message": ("utils", "t_message"),
    "u_message": ("utils", "u_message"),
}


def __getattr__(
    name: str,
):
    """Lazy import mechanism for performance optimization."""
    if name in _LAZY_IMPORTS:
        module_name, attr_name = _LAZY_IMPORTS[name]
        try:
            from importlib import import_module

            module = import_module(f".{module_name}", package=__name__)
            attr = getattr(module, attr_name)
            # Cache the imported attribute to avoid repeated imports
            globals()[name] = attr
            return attr
        except (ImportError, AttributeError) as e:
            raise AttributeError(f"module {__name__} has no attribute {name}") from e
    raise AttributeError(f"module {__name__} has no attribute {name}")


def __dir__():
    """Return the list of available attributes for tab completion."""
    return __all__


from gait.__version__ import __version__
