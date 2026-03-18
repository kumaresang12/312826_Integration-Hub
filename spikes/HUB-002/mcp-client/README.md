# Canvas - Real-time Journey Execution Client

Client for executing journeys with live progress updates using the Journey MCP Server.

## Installation

```bash
cd canvas
pip install -r requirements.txt
```

## Usage

### Execute a Journey

```bash
# From Hub-002_Spike_streamable directory
python canvas/canvas.py example_journey_correct.json
```

### Prerequisites

1. Start the Journey MCP Server:
   ```bash
   python journey-mcp-server/server.py
   ```

2. Ensure journey manifest files are in the `inputs/` folder

## Features

- Real-time progress monitoring via MCP progress notifications
- Direct command-line execution
- Automatic server connection verification
- Error handling and status reporting
