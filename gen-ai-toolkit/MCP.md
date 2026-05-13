# MCP

To run Python code in a secure "safe mode" using Docker, you should use an existing Model Context Protocol (MCP) Python sandbox server, such as the mcp-run-python project or a 
similar pre-built container from the Docker MCP Catalog. These servers are specifically designed for safe, isolated execution of untrusted code.

Why use an MCP Sandbox?

Traditional Docker containers offer isolation, but an MCP sandbox server provides specific security features tailored for executing arbitrary or untrusted Python code, often for AI agents:
Resource Limits: The environment is often configured with limits on memory, CPU usage, and execution time to prevent runaway processes.
Network Isolation: Containers typically run with restricted or no network access to prevent unauthorized external connections or data exfiltration.
Filesystem Restrictions: Access to the host filesystem is heavily restricted or non-existent.
Stateless Execution: Each execution may run in a fresh container or session to prevent state from one run affecting the next, which is crucial for safety.
Pyodide in Deno: Some advanced sandboxes run Python inside a WebAssembly environment (Pyodide in Deno), adding another layer of isolation from the host operating system.
How to Run a Pre-built MCP Python Sandbox
The easiest way to get started is by using the Docker MCP Toolkit within Docker Desktop.
Install the Toolkit: Ensure you have Docker Desktop installed and the MCP Toolkit extension enabled.
Add the Server:
Open Docker Desktop and navigate to the MCP Toolkit extension.
Go to the Catalog tab.
Search for "Python Sandbox" or "mcp-run-python" and click + Add.
Start the Server: The server will appear in your "My servers" list. Click Start Server. It will run in an isolated Docker container.
Connect a Client: You can now connect an MCP client (like an AI agent in VS Code or a custom application) to this local, secure server.

Alternative: Using the CLI
If you prefer the command line, projects like mcp-run-python can be run directly using Docker commands.
For example, to run the Pydantic-sponsored mcp-run-python server locally, you can use instructions provided in its GitHub repository.

Summary of Sandboxed Features (Example: MCP PyExec)
Key features you can expect from a robust MCP Python execution server include:
Docker Isolation: Each execution happens in a dedicated, ephemeral container.
Resource Management: Enforced limits (e.g., memory, CPU, time).
Security: Network restrictions (--network none is common).

By using these specialized MCP servers, you can run Python code safely and securely within a controlled Docker environment.

## References

- https://docs.docker.com/ai/mcp-catalog-and-toolkit/toolkit/
- https://objectgraph.com/blog/building-mcp-pyexec-python-execution-server/
- https://github.com/pydantic/mcp-run-python
- https://github.com/misanthropic-ai/python-docker-mcp
- https://github.com/gavi/mcp-pyexec
- https://github.com/gavi/mcp-pyexec-client
- https://github.com/lima-vm/lima
- https://github.com/langchain-ai/langchain-sandbox