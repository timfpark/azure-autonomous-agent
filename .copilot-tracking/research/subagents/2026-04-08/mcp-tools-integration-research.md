# MCP (Model Context Protocol) Tools and Integration Research

## Research Questions

1. What is MCP (Model Context Protocol)? - Specification, version, maintainers, ecosystem maturity
2. MCP tool architecture - Server/client model, transports, tool discovery, invocation
3. Building MCP tool servers - Custom tools, SDKs (Python, TypeScript, .NET)
4. MCP in agent systems - Framework integration, native MCP support
5. MCP vs. native tool calling - When to use each, pros/cons
6. Deterministic MCP tool invocation - Calling without LLM, patterns
7. Available MCP tool ecosystem - Pre-built servers
8. Security considerations - Auth, authorization, sandboxing

---

## 1. What is MCP (Model Context Protocol)?

### Overview

MCP is an open-source standard for connecting AI applications to external systems. It provides a standardized way for AI applications (like Claude, ChatGPT, VS Code Copilot) to connect to data sources, tools, and workflows. The analogy used officially: "MCP is like USB-C for AI applications."

### Specification and Governance

- **Current spec versions**: `2025-03-26` (stable), `2025-06-18` (referenced in latest architecture docs), `2025-11-25` (latest)
- **Governance**: Model Context Protocol is a Series of LF Projects, LLC (Linux Foundation)
- **Originally created by**: Anthropic
- **Repository**: `github.com/modelcontextprotocol`
- **Specification URL**: `spec.modelcontextprotocol.io` / `modelcontextprotocol.io/specification/latest`

### Ecosystem Maturity

- **111+ MCP clients** listed on the official clients page (as of this research)
- Major adopters: Claude Desktop, ChatGPT, VS Code GitHub Copilot, Cursor, JetBrains AI Assistant, Amazon Q CLI, Gemini CLI, Windsurf, Cline, Roo Code, and many more
- Official SDKs in Python, TypeScript, and C# (.NET)
- Hundreds of pre-built servers (official + community)
- Status: **Production-ready** — used in production by major AI platforms

---

## 2. MCP Tool Architecture

### Participants (Host / Client / Server Model)

MCP follows a client-server architecture:

- **MCP Host**: The AI application (e.g., VS Code, Claude Desktop) that coordinates one or multiple MCP clients
- **MCP Client**: A component within the host that maintains a dedicated connection to a single MCP server
- **MCP Server**: A program that provides context (tools, resources, prompts) to MCP clients

A single host can connect to many servers. Each server connection has its own dedicated client instance.

### Protocol Layers

1. **Data Layer**: JSON-RPC 2.0 based protocol defining:
   - Lifecycle management (initialization, capability negotiation, termination)
   - Server features: Tools, Resources, Prompts
   - Client features: Sampling, Elicitation, Logging
   - Utility features: Notifications, progress tracking

2. **Transport Layer**: Communication channels:
   - **stdio**: Standard input/output for local process communication. No network overhead.
   - **Streamable HTTP**: HTTP POST for client-to-server messages with optional SSE streaming. Recommended for production/remote deployments.
   - **Custom transports**: Protocol is transport-agnostic

### Core Primitives

Servers expose three core primitive types:

| Primitive | Analogy | Purpose |
|-----------|---------|---------|
| **Tools** | POST endpoints | Executable functions invoked by LLM (side effects) |
| **Resources** | GET endpoints | Data sources providing context to LLM |
| **Prompts** | Templates | Reusable interaction patterns for LLMs |

Client primitives (server can request from client):
- **Sampling**: Server requests LLM completions from the client
- **Elicitation**: Server requests user input/confirmation
- **Logging**: Server sends log messages to client

### Tool Discovery and Invocation Flow

1. **Initialize**: Client sends `initialize` request with capabilities; server responds with its capabilities
2. **Tool Discovery**: Client sends `tools/list` request; server returns tool metadata (name, description, inputSchema, outputSchema)
3. **Tool Invocation**: Client sends `tools/call` with `{name, arguments}`; server returns `CallToolResult` with content array
4. **Notifications**: Server can send `notifications/tools/list_changed` when tools change dynamically

### Transport Details

**stdio**:
- Client launches server as subprocess
- JSON-RPC messages via stdin/stdout, newline-delimited
- Best for local integrations (Claude Desktop, CLI tools)

**Streamable HTTP** (replaces deprecated HTTP+SSE from 2024-11-05):
- Server provides single HTTP endpoint (e.g., `https://example.com/mcp`)
- Client POSTs JSON-RPC messages
- Server responds with `application/json` or `text/event-stream` (SSE)
- Supports session management via `Mcp-Session-Id` header
- Supports resumability via SSE event IDs and `Last-Event-ID`
- Stateless mode (recommended for scalability) or stateful mode

---

## 3. Building MCP Tool Servers

### Python SDK

- **Package**: `mcp` (PyPI)
- **Repository**: `github.com/modelcontextprotocol/python-sdk`
- **Two API levels**:
  - **MCPServer (high-level)**: Decorator-based, minimal boilerplate
  - **Server (low-level)**: Full control over handlers

**High-level example (MCPServer)**:

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(name="Tool Example")

@mcp.tool()
def sum(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b

if __name__ == "__main__":
    mcp.run(transport="streamable-http", stateless_http=True, json_response=True)
```

**Legacy FastMCP** (still supported):

```python
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("Demo", json_response=True)

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers"""
    return a + b
```

**Transport options**: `mcp.run()` (default: stdio), `mcp.run(transport="streamable-http")`, Starlette mounting for multiple servers.

**Client usage**:

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async with stdio_client(server_params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        result = await session.call_tool("tool_name", arguments={...})
```

### TypeScript SDK

- **Packages**: `@modelcontextprotocol/server`, `@modelcontextprotocol/client`, `@modelcontextprotocol/core`
- **Repository**: `github.com/modelcontextprotocol/typescript-sdk`

**Server example**:

```typescript
import { McpServer, StdioServerTransport } from '@modelcontextprotocol/server';
import * as z from 'zod/v4';

const server = new McpServer({ name: 'my-server', version: '1.0.0' });

server.registerTool('greet', {
    description: 'A simple greeting tool',
    inputSchema: z.object({ name: z.string() })
}, async ({ name }) => ({
    content: [{ type: 'text', text: `Hello, ${name}!` }]
}));

const transport = new StdioServerTransport();
await server.connect(transport);
```

**HTTP transport**:

```typescript
import { NodeStreamableHTTPServerTransport } from '@modelcontextprotocol/node';
const transport = new NodeStreamableHTTPServerTransport({
    sessionIdGenerator: () => randomUUID() // stateful
    // sessionIdGenerator: undefined  // stateless
});
await server.connect(transport);
```

Also supports: Express middleware (`@modelcontextprotocol/express`), Hono, Bun, web-standard transports, ArkType/Valibot schemas.

### C# / .NET SDK

- **Packages**: `ModelContextProtocol.Core`, `ModelContextProtocol`, `ModelContextProtocol.AspNetCore`
- **Repository**: `github.com/modelcontextprotocol/csharp-sdk`
- **Maintained by**: Anthropic in collaboration with Microsoft
- **Latest version**: v1.2.0
- **Stars**: 4.2k

**stdio server**:

```csharp
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using ModelContextProtocol.Server;
using System.ComponentModel;

var builder = Host.CreateApplicationBuilder(args);
builder.Services
    .AddMcpServer()
    .WithStdioServerTransport()
    .WithToolsFromAssembly();
await builder.Build().RunAsync();

[McpServerToolType]
public static class EchoTool
{
    [McpServerTool, Description("Echoes the message back to the client.")]
    public static string Echo(string message) => $"hello {message}";
}
```

**ASP.NET Core HTTP server**:

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddMcpServer()
    .WithHttpTransport(options => { options.Stateless = true; })
    .WithToolsFromAssembly();
var app = builder.Build();
app.MapMcp();
app.Run("http://localhost:3001");
```

**Client (deterministic tool calling)**:

```csharp
var client = await McpClient.CreateAsync(clientTransport);
var tools = await client.ListToolsAsync();
var result = await client.CallToolAsync(
    "echo",
    new Dictionary<string, object?>() { ["message"] = "Hello MCP!" });
```

**Key .NET feature**: `McpClientTool` inherits from `AIFunction` (Microsoft.Extensions.AI), so tools can be passed directly to `IChatClient` for LLM-driven calling or called deterministically.

---

## 4. MCP in Agent Systems

### Framework Integration Matrix

| Framework/Client | MCP Support | Notes |
|---|---|---|
| **Claude Desktop** | Native | Resources, Prompts, Tools, Roots, DCR, Apps |
| **ChatGPT** | Native | Tools, DCR, Apps |
| **VS Code GitHub Copilot** | Native | Resources, Prompts, Tools, Discovery, Instructions, Sampling, Roots, Elicitation, CIMD, DCR, Apps |
| **Cursor** | Native | Prompts, Tools, Roots, Elicitation, DCR |
| **LangChain** (via mcp-use) | Community | Tools via `mcp-use` library |
| **BeeAI Framework** | Native | MCPTool class for agentic workflows |
| **Genkit (Firebase)** | Plugin | `genkitx-mcp` plugin for tools and prompts |
| **fast-agent** | Native | Full MCP support, Python agents |
| **mcp-agent** | Native | Composable framework, all Building Effective Agents patterns |
| **Swarms** | Native | SSE transport, multi-agent tool discovery |
| **NVIDIA AIQ Toolkit** | Native | Both client and server, framework agnostic |
| **Langflow** | Native | Both MCP client and MCP server |
| **Microsoft Copilot Studio** | Native | Resources, Tools, Discovery |
| **goose (Block)** | Native | Full MCP support, build custom extensions |
| **Amazon Q CLI/IDE** | Native | MCP tools in terminal and IDE |
| **Gemini CLI** | Native | Prompts, Tools, Instructions, DCR |
| **Semantic Kernel** | Via NVIDIA AIQ | Framework-agnostic bridge |

### Integration Patterns

1. **Direct SDK integration**: Build MCP client into your agent using official SDKs
2. **Wrapper libraries**: e.g., `mcp-use` for LangChain, `genkitx-mcp` for Genkit
3. **Configuration-based**: Many clients use `mcp.json` or similar config to declare servers

---

## 5. MCP vs. Native Tool Calling

### When to Use MCP

| Factor | MCP Tools | Native Tool/Function Calling |
|---|---|---|
| **Reusability** | Write once, use everywhere (111+ clients) | Framework-specific |
| **Discovery** | Dynamic discovery via `tools/list` | Static, defined at compile time |
| **Interoperability** | Any MCP client can use any MCP server | Locked to specific framework |
| **Isolation** | Runs in separate process (sandboxed) | In-process, shares memory |
| **Hot reloading** | Server can dynamically add/remove tools | Requires restart |
| **Language independence** | Server in any language | Must match framework language |
| **Overhead** | JSON-RPC serialization + IPC/HTTP | Direct function call |
| **Latency** | Higher (network/IPC hop) | Minimal |
| **Complexity** | Requires server process management | Simpler setup |
| **State management** | Stateless recommended; state via sessions | Framework manages state |

### Recommendation

- **Use MCP** when: building reusable tools, needing cross-client compatibility, integrating with external services, requiring process isolation, building tool marketplaces
- **Use native calling** when: performance-critical inner loops, simple one-off tools tightly coupled to agent logic, no need for external consumption

---

## 6. Deterministic MCP Tool Invocation

### Yes - MCP tools CAN be called deterministically without LLM decision-making

MCP tools are fundamentally JSON-RPC endpoints. Any code can call them programmatically:

**Python (deterministic)**:

```python
async with stdio_client(server_params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        result = await session.call_tool("weather_current",
            arguments={"location": "San Francisco", "units": "imperial"})
```

**TypeScript (deterministic)**:

```typescript
const client = new Client({ name: 'my-client', version: '1.0.0' });
const transport = new StdioClientTransport({ command: 'my-mcp-server' });
await client.connect(transport);
const result = await client.callTool({
    name: 'greet',
    arguments: { name: 'World' }
});
```

**C# (deterministic)**:

```csharp
var client = await McpClient.CreateAsync(clientTransport);
var result = await client.CallToolAsync(
    "echo",
    new Dictionary<string, object?>() { ["message"] = "Hello MCP!" });
```

### Patterns for Deterministic MCP Use

1. **Direct `call_tool`**: Bypass LLM entirely, call tools by name with known arguments
2. **Tool result piping**: Chain tool calls in application code without LLM routing
3. **Workflow orchestration**: Use MCP tools as steps in deterministic workflows
4. **Hybrid**: LLM decides which tool, but invocation is deterministic code
5. **C# AIFunction bridge**: `McpClientTool` extends `AIFunction`, usable both programmatically and via `IChatClient`

### Key Insight

The MCP spec makes no assumption that tools MUST be invoked by an LLM. The `tools/call` method is a standard JSON-RPC endpoint. Any code can call it. The LLM integration is handled at the host level, not the protocol level.

---

## 7. Available MCP Tool Ecosystem

### Official Reference Servers (github.com/modelcontextprotocol/servers)

| Server | Language | Description |
|---|---|---|
| **Filesystem** | TypeScript | Read/write files, directories, search, metadata |
| **Git** | Python | Git operations (status, diff, log, commit) |
| **Fetch** | Python | Web page fetching and content extraction |
| **Everything** | TypeScript | Reference implementation demonstrating all MCP features |

### Notable Third-Party Official Integrations (200+)

- **GitHub** (official) - Repository management, issues, PRs
- **Playwright** (Microsoft) - Browser automation
- **Sentry** - Error tracking and debugging
- **Browserbase** - Cloud browser automation
- **Qdrant** - Vector search / semantic memory
- **Pinecone** - Vector database
- **PostgreSQL/MySQL** via MCP Toolbox for Databases (Google)
- **Prisma** - Database management
- **Heroku** - Platform management
- **Grafana** - Observability
- **Stripe** - Payment processing
- **Slack** - Messaging
- **Notion** - Workspace management
- **Linear** - Project management
- **Figma** - Design tool integration

### Community Servers (1000+)

Categories include: databases (BigQuery, CockroachDB, MongoDB, Redis), cloud platforms (AWS, Azure, GCP), communication (email, Slack, Discord), development tools (Docker, Kubernetes), data science, blockchain, and many more.

---

## 8. Security Considerations

### Authentication and Authorization

- **Authorization is OPTIONAL** for MCP implementations
- **HTTP-based transports**: SHOULD implement OAuth 2.1 based authorization
- **stdio transports**: SHOULD retrieve credentials from environment variables
- **OAuth 2.1 support**: Full spec compliance recommended
  - Authorization Code grant (user-facing)
  - Client Credentials grant (machine-to-machine)
  - PKCE REQUIRED for all clients
- **Dynamic Client Registration** (RFC 7591): Recommended so clients don't need pre-configured IDs
- **Token handling**: Bearer tokens in `Authorization` header on every HTTP request

### Transport Security

- **Streamable HTTP**:
  - Servers MUST validate `Origin` header (prevent DNS rebinding)
  - Local servers SHOULD bind to localhost only (127.0.0.1)
  - All authorization endpoints MUST be served over HTTPS
  - Redirect URIs MUST be localhost or HTTPS
- **Session management**: Cryptographically secure session IDs (UUID, JWT, or hash)

### Tool-Level Security

- **Tool annotations**: Servers can annotate tools with hints like `readOnlyHint`, `destructiveHint` etc.
- **Client-side controls**: Many clients (VS Code, Cursor, Cline) offer per-tool approval, enable/disable toggles
- **Sandboxing**: Process isolation (stdio runs tools in separate process); filesystem servers support directory restrictions (allowed directories, roots)
- **No built-in RBAC**: Authorization is delegated to OAuth / transport layer; no per-tool permission model in the protocol itself

### Security Best Practices

1. Securely store tokens following OAuth 2.0 best practices
2. Enforce token expiration and rotation
3. Validate redirect URIs to prevent open redirect
4. Implement third-party authorization flow when delegating to external auth servers
5. Use `roots` capability for filesystem boundary control
6. Community servers are UNTESTED - use at own risk

### Python SDK Auth Example

```python
from mcp.server.mcpserver import MCPServer
mcp = MCPServer(
    "Weather Service",
    token_verifier=SimpleTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("https://auth.example.com"),
        resource_server_url=AnyHttpUrl("http://localhost:3001"),
        required_scopes=["user"],
    ),
)
```

### C# SDK Auth Example

```csharp
var transport = new HttpClientTransport(new() {
    Endpoint = new Uri(serverUrl),
    OAuth = new() {
        RedirectUri = new Uri("http://localhost:1179/callback"),
        AuthorizationRedirectDelegate = HandleAuthorizationUrlAsync,
        DynamicClientRegistration = new() { ClientName = "MyClient" },
    }
}, httpClient);
```

---

## References

- MCP Official Site: https://modelcontextprotocol.io/
- MCP Specification: https://modelcontextprotocol.io/specification/latest
- Architecture Overview: https://modelcontextprotocol.io/docs/learn/architecture
- Transport Specification: https://modelcontextprotocol.io/specification/2025-03-26/basic/transports
- Authorization Specification: https://modelcontextprotocol.io/specification/2025-03-26/basic/authorization
- Clients List: https://modelcontextprotocol.io/clients
- Python SDK: https://github.com/modelcontextprotocol/python-sdk
- TypeScript SDK: https://github.com/modelcontextprotocol/typescript-sdk
- C# SDK: https://github.com/modelcontextprotocol/csharp-sdk
- C# SDK Docs: https://csharp.sdk.modelcontextprotocol.io/
- Pre-built Servers: https://github.com/modelcontextprotocol/servers
- GitHub Organization: https://github.com/modelcontextprotocol
