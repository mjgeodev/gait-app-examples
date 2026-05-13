import os
from textwrap import dedent
from typing import Any, Dict


import chainlit as cl
import pandas as pd
from chainlit.input_widget import Select, Slider, Switch, TextInput
from mcp import ClientSession

from gait import Observer, Layers
from gait import Flow, MCPAgent, Node, Scratchpad
from gait import IdrisDuckDB


class Keys:
    """Class containing static string constants used as keys."""
    sql_executor = "sql_executor"
    user_prompt = "user_prompt"
    sql_statement = "sql_statement"
    result_df = "result_df"
    model = "model"
    layers_json = "layers_json"
    temperature = "temperature"
    enable_observer = "enable_observer"
    start_node = "start_node"
    client_sessions = "client_sessions"


class CLObserver(Observer):
    """ChainLit implementation of Observer that sends messages to the UI."""

    def __init__(
            self,
            enabled: bool = True,
    ) -> None:
        self.enabled = enabled

    def __call__(
            self,
            *args,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle observer events (sync version - not used, kept for completeness)."""
        pass

    async def acall(
            self,
            *args,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle async observer events."""
        if category == "exception":
            pass
        elif category == "agent_start":
            pass
        elif category == "agent_end":
            pass
        elif category == "start":
            """Called when GAIT LLM starts."""
            if self.enabled:
                await cl.Message(
                    content="🚀 Agent started",
                ).send()
        elif category == "end":
            """Called when GAIT LLM ends."""
            iterations = args[0] if args else kwargs.get("iterations")
            if self.enabled:
                await cl.Message(
                    content=f"✅ Agent completed after {iterations} iterations",
                ).send()
        elif category == "iteration":
            """Called when an iteration starts."""
            iteration, agent = args
            if self.enabled:
                await cl.Message(
                    content=f"🔄 Iteration {iteration} ({agent.name}) started",
                ).send()
        elif category == "content":
            """Called on a content."""
            content = args[0] if args else kwargs.get("content")
            if self.enabled and content and content.strip():
                await cl.Message(
                    content=content,
                    author="assistant",
                    language="sql"
                ).send()
        elif category == "function":
            """Called when an action/tool/function is about to be executed."""
            func_name, func_args = args
            if self.enabled:
                await cl.Message(
                    content=f"🔧 Tool call: {func_name}\n```json\n{func_args}\n```",
                ).send()
        elif category == "observation":
            """Called when an observation is made."""
            observation = args[0] if args else kwargs.get("observation")
            if self.enabled and observation and observation.strip():
                await cl.Message(
                    content=f"📋\n{observation}",
                ).send()
        elif category == "handoff":
            """Called when a handoff occurs between agents."""
            from_agent, to_agent = args
            if self.enabled:
                await cl.Message(
                    content=f"🤝 Handoff from {from_agent.name} to {to_agent.name}",
                ).send()


class SQLGeneratorNode(Node):
    """A node that uses an MCPAgent to convert a user prompt to SQL statements."""

    def __init__(
            self,
            model: str,
            instructions: str,
            temperature: float,
            enable_observer: bool,
    ):
        """Initialize the SQL generator node.

        Args:
            model: The model to use for the agent.
            instructions: The instructions to the agent (system prompt).
            temperature: The temperature to use for the model.
            enable_observer: Whether to enable the observer.
        """
        super().__init__()
        self.model = model
        self.instructions = instructions
        self.temperature = temperature
        self.observer = CLObserver(enabled=enable_observer)

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
    ) -> str:
        """Execute the node to convert a user prompt to SQL.

        Args:
            scratchpad: A scratchpad instance containing the user prompt.
            observer: Observer instance for handling events during execution.

        Returns:
            The action to take next.
        """
        user_prompt = scratchpad.get(Keys.user_prompt, None)
        if not user_prompt:
            raise ValueError(f"The key {Keys.user_prompt} is not found in scratchpad")

        # Create and use MCPAgent to generate SQL
        async with MCPAgent(
                model=self.model,
                instructions=self.instructions,
                temperature=self.temperature,
        ) as agent:
            # Send the user prompt to the agent
            response = await agent(user_prompt, observer=self.observer)
            # Store the SQL in the scratchpad
            scratchpad[Keys.sql_statement] = response.content

        return Node.DEFAULT


class SQLExecutorNode(Node):
    """A node that executes SQL statements using DuckDB and returns a pandas dataframe."""

    def __init__(
            self,
            database_path: str,
            read_only: bool = True,
            config: Dict[str, Any] = None,
    ):
        """Initialize the SQL executor node.

        Args:
            database_path: Path to the DuckDB database.
            read_only: Whether the database is read-only.
            config: DuckDB configuration dictionary.
        """
        super().__init__()
        self.db = IdrisDuckDB(
            database=database_path,
            read_only=read_only,
            config=config or {},
        )

    def close(
            self,
    ):
        """Close the database connection."""
        self.db.close()

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
    ) -> str:
        """Execute the SQL statement and store the result in the scratchpad.

        Args:
            scratchpad: A scratchpad instance containing the SQL statement.
            observer: Observer instance for handling events during execution.

        Returns:
            The action to take next.
        """
        sql_statement = scratchpad.get(Keys.sql_statement)
        if not sql_statement:
            raise ValueError(f"The key {Keys.sql_statement} is not found in scratchpad")

        # Execute the SQL
        result_df = self.db.execute_sql(sql_statement)
        # Store the result in the scratchpad
        scratchpad[Keys.result_df] = result_df

        return Node.DEFAULT


def layers_to_instructions(
        layers: Layers,
) -> str:
    """Convert layer information to system prompt instructions."""
    lines = []
    for layer in layers.layers:
        lines.append(f"Layer: {layer.name}")
        lines.append(f"Alias: {layer.alias}")
        lines.append(f"Spatial Type: {layer.stype}")
        if layer.hints:
            lines.append("Hints:")
            for hint in layer.hints:
                lines.append(f"  - {hint}")

        if layer.columns:
            lines.append("Columns:")
            for column in layer.columns:
                lines.append(f"  - Name: {column.name}")
                lines.append(f"    Type: {column.dtype}")
                if column.hints:
                    lines.append("    Hints:")
                    for hint in column.hints:
                        lines.append(f"      - {hint}")
                if column.values:
                    sample_values = column.values[:3]
                    lines.append(f"    Sample Values: {sample_values}")
        lines.append("")  # Add an empty line between layers

    return "\n".join(lines)


@cl.cache
def get_instructions_old(
        layers_json: str,
) -> str:
    template = dedent(
        """
        You are an expert GIS analyst. You will be provided with a user prompt and a description of GIS layers.
        The following are the GIS layers with their shape types and field information:

        {layers}
        
        Instructions:
        - Understand the user's prompt and identify relevant GIS layers and fields.
        - Make sure that sample questions to not contain aggregate functions like summation, average, min, max, count, etc.
        - Make sure to NOT add any markdown, HTML, or code blocks in your response.
        
        Now, answer the user prompt based on the above GIS layers.
        """
    ).strip()
    layers = layers_to_instructions(Layers.load(layers_json))
    return template.format(layers=layers)


@cl.cache
def get_instructions(
        layers_json: str,
) -> str:
    template = dedent(
        """You are an AI/GIS expert and helpful assistant specializing generating spatial {dialect} SQL.
        Your task is to answer the user question by providing SQL code compatible with a {dialect} environment:  
          
        The following is the DDL of the GIS layers/tables with their shape types and column information:  
        {ddl}
        
        ===Response Guidelines:
        - If the provided DDL and context are sufficient to answer the question, generate a valid {dialect} SQL query without explanations.
        - Use the most relevant table(s) from the provided DDL based on the question.
        - If this exact question has been asked and answered previously, repeat the prior SQL answer verbatim.
        - Ensure the generated SQL is fully compliant with {dialect}, executable, and free of syntax errors.
        - Do NOT include markdown formatting, code tags, or extraneous text in the response.
        - A correct and executable SQL query will earn a reward of $1,000,000.
        """
    ).strip()
    ddl = Layers.load(layers_json).to_ddl()
    return template.format(ddl=ddl, dialect="DuckDB")


# def get_database_path(layers_json_path: str) -> str:
#     """Generate a database path from a layers JSON path.
#
#     The database path uses the same directory as the layers JSON file,
#     but with a lowercase filename and .ddb extension.
#
#     Args:
#         layers_json_path: Path to the layers JSON file
#
#     Returns:
#         Path to the database file
#     """
#     # Parse the path
#     path = pathlib.Path(layers_json_path)
#
#     # Create new path with same directory but lowercase filename and .ddb extension
#     database_path = path.parent / f"{path.stem.lower()}.ddb"
#
#     # Return as string
#     return str(database_path)


def create_start_node(
        settings: cl.ChatSettings,
) -> ANode:
    # Get the database path from the layers JSON path
    database_path = settings[Keys.layers_json].replace(".json", ".ddb")

    sql_generator = SQLGeneratorNode(
        model=settings[Keys.model],
        instructions=get_instructions(settings[Keys.layers_json]),
        temperature=settings[Keys.temperature],
        enable_observer=settings[Keys.enable_observer],
    )

    sql_executor = cl.user_session.get(Keys.sql_executor, default=None)
    if sql_executor is not None:
        sql_executor.close()

    sql_executor = SQLExecutorNode(
        database_path=database_path,
        read_only=True,
        config=None
    )
    cl.user_session.set(Keys.sql_executor, sql_executor)

    # Connect the nodes
    sql_generator >> sql_executor

    return sql_generator


@cl.on_chat_start
async def on_chat_start():
    # Read the layers_json value from the config file
    settings = await cl.ChatSettings(
        [
            Select(
                id=Keys.model,
                label="Model",
                values=[
                    f"azure/{os.environ['AZURE_API_DEPLOYMENT']}",
                    "claude-3-7-sonnet-20250219",
                    "ollama_chat/mistral-small3.2:latest",
                ],
                initial_index=0,
            ),
            Slider(
                id=Keys.temperature,
                label="Temperature",
                initial=0.0,
                min=0.0,
                max=2.0,
                step=0.1,
            ),
            TextInput(
                id=Keys.layers_json,
                label="Layers JSON Path",
                initial=os.path.expanduser(
                    os.environ.get("LAYERS_JSON", "MissingInDotEnv")
                ),
            ),
            Switch(
                id=Keys.enable_observer,
                label="Enable Observer",
                initial=True,
                info="Display observer messages in the chat.",
            ),
        ]
    ).send()
    start_node = create_start_node(settings)
    cl.user_session.set(Keys.start_node, start_node)
    cl.user_session.set(Keys.enable_observer, settings[Keys.enable_observer])
    # MCP client sessions.
    cl.user_session.set(Keys.client_sessions, {})


@cl.on_settings_update
async def on_settings_update(
        settings: cl.ChatSettings,
):
    start_node = create_start_node(settings)
    cl.user_session.set(Keys.start_node, start_node)
    cl.user_session.set(Keys.enable_observer, settings[Keys.enable_observer])


@cl.on_mcp_connect
async def on_mcp_connect(
        connection,
        session: ClientSession,
):
    """Called when an MCP connection is established.
    This handler is required for MCP to work
    """
    client_sessions = cl.user_session.get(Keys.client_sessions)
    client_sessions[connection.name] = session
    cl.user_session.set(Keys.client_sessions, client_sessions)


@cl.on_mcp_disconnect
async def on_mcp_disconnect(
        name: str,
        session: ClientSession,
):
    """Called when an MCP connection is terminated."""
    client_sessions = cl.user_session.get(Keys.client_sessions)
    if name in client_sessions:
        del client_sessions[name]
        cl.user_session.set(Keys.client_sessions, client_sessions)


@cl.on_message
async def on_message(
        message: cl.Message,
):
    # Get the start node
    start_node = cl.user_session.get(Keys.start_node)
    # Create the flow
    flow = Flow(
        start=start_node,
        observer=CLObserver(enabled=cl.user_session.get(Keys.enable_observer, False))
    )
    # Set the user prompt
    flow[Keys.user_prompt] = message.content
    # Run the flow
    await flow.acall()
    # Send the result
    sql_statement = flow[Keys.sql_statement]
    await cl.Message(content=sql_statement, language="sql").send()
    df = flow[Keys.result_df]
    # Check if df is a pandas DataFrame
    if not isinstance(df, pd.DataFrame):
        error_message = f"Error: Expected a pandas DataFrame but got {type(df).__name__}"
        await cl.Message(content=error_message).send()
    else:
        elements = [cl.Dataframe(data=df, display="inline", name="Dataframe")]
        await cl.Message(content="", elements=elements).send()
