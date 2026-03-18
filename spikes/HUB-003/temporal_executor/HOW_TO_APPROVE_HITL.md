# How to Provide Human Approval in Temporal UI

This guide explains how to test the human-in-the-loop (HITL) functionality by providing manual approval through the Temporal Web UI.

## Overview

When executing a journey with human approval steps (like `compiled_hitl.json`), the workflow will pause at the approval step and wait for you to send a signal via the Temporal UI or CLI.

## Prerequisites

1. **Temporal Server Running**: 
   ```bash
   temporal server start-dev
   ```
   - Web UI available at: http://localhost:8233

2. **Worker Running**:
   ```bash
   cd temporal_executor
   python run_executor.py worker
   ```

3. **Workflow Executed**:
   ```bash
   python run_executor.py execute ../compiled_outputs/compiled_hitl.json
   ```

## Step-by-Step: Approving via Temporal Web UI

### Step 1: Start the Workflow

Execute the HITL journey:
```bash
python run_executor.py execute ../compiled_outputs/compiled_hitl.json
```

The workflow will start and execute steps until it reaches the human approval step (`await_approval`).

### Step 2: Open Temporal Web UI

1. Open your browser and navigate to: **http://localhost:8233**
2. You should see the Temporal Web UI dashboard

### Step 3: Find Your Workflow

1. Click on **"Workflows"** in the left sidebar
2. Look for a workflow with ID like `journey-hitl-sample-001` (or the ID from your compiled journey)
3. Click on the workflow to open its details

### Step 4: View Workflow Status

1. In the workflow details page, you'll see:
   - **Status**: Should show "Running" (waiting for approval)
   - **History**: Shows the execution history
   - **Pending Signals**: May show that it's waiting for a signal

2. Look at the workflow history - you should see:
   - `prepare_release` step completed
   - `await_approval` step is waiting (human step)

### Step 5: Send Approval Signal via Temporal UI

**Using Temporal Web UI (Recommended):**

1. In the workflow details page, look for a **"Signals"** section, tab, or button
2. Click on **"Send Signal"** or look for a signal input form
3. Enter the signal details:
   - **Signal Name**: `human_approval_signal` (must match exactly)
   - **Input/Parameters** (JSON format - send as a single JSON object):
     ```json
     {
       "decision": "approved",
       "approved_by": "your-name",
       "comment": "Approved for production deployment"
     }
     ```
   - **Note**: 
     - The `approved_by` and `comment` fields are optional
     - Minimum required: `{"decision": "approved"}` or `{"decision": "rejected"}`
     - **Important**: Send the entire JSON object as the input (not individual parameters)
4. Click **"Send Signal"** or **"Submit"**

**Important**: After sending the signal, check the workflow history to verify:
- You should see a `WorkflowExecutionSignaled` event
- The workflow should resume execution
- Check worker logs for: `"Received approval signal: decision=approved, approved_by=..."`

**Alternative: Using the CLI**

If the UI doesn't have a signal form or you prefer CLI:

```bash
temporal workflow signal \
  --workflow-id journey-hitl-sample-001 \
  --name human_approval_signal \
  --input '{"decision": "approved", "approved_by": "your-name", "comment": "Approved"}'
```

### Step 6: Verify Approval

1. After sending the signal, the workflow should continue
2. Check the workflow history - you should see:
   - `await_approval` step completed with decision "approved"
   - `deploy` step executing
   - `notify_success` step executing
3. The workflow should complete successfully

## Signal Parameters

### To Approve:
```json
{
  "decision": "approved",
  "approved_by": "your-name",
  "comment": "Optional comment"
}
```

### To Reject:
```json
{
  "decision": "rejected",
  "approved_by": "your-name",
  "comment": "Reason for rejection"
}
```

## Testing Different Scenarios

### Scenario 1: Approve the Request
- Send signal with `"decision": "approved"`
- Workflow should continue to `deploy` step

### Scenario 2: Reject the Request
- Send signal with `"decision": "rejected"`
- Workflow should transition to `notify_rejected` step (based on edge conditions)

### Scenario 3: Timeout (No Approval)
- Don't send any signal
- Wait for the timeout period (default: 1 hour, configurable in journey manifest)
- Workflow should transition to `notify_timeout` step (fallback edge)

## Troubleshooting

### Workflow Not Waiting
- **Check worker logs**: Make sure the worker is running and processing tasks
- **Check workflow history**: Verify the human step is actually being executed
- **Check logs**: Look for messages like "Waiting for human approval: step=await_approval"

### Signal Not Received via UI
- **Verify signal name**: Must be exactly `human_approval_signal` (case-sensitive)
- **Check JSON format**: Ensure the JSON is valid and properly formatted
  - Required field: `"decision"` (must be "approved" or "rejected")
  - Optional fields: `"approved_by"`, `"comment"`
- **Check workflow ID**: Use the correct workflow ID from the execution output
- **Check workflow status**: Workflow must be in "Running" state (not completed/failed)
- **Check namespace**: Default is "default", ensure it matches
- **Verify signal was sent**: Check workflow history for `WorkflowExecutionSignaled` event
- **Check worker logs**: Look for `"Received approval signal: decision=..."` message

### Signal Format Issues
The signal handler accepts multiple formats:
1. **JSON Object** (recommended for UI):
   ```json
   {"decision": "approved", "approved_by": "user", "comment": "..."}
   ```
2. **Positional arguments** (for CLI or programmatic calls):
   - First arg: decision string ("approved" or "rejected")
   - Second arg (optional): approved_by string
   - Third arg (optional): comment string
3. **Keyword arguments** (for programmatic calls):
   - `decision="approved"`, `approved_by="user"`, `comment="..."`

**Note**: The Temporal UI typically sends signals as JSON objects, which the handler automatically detects and unpacks.

### UI Signal Button Not Visible
- **Refresh the page**: Sometimes the UI needs a refresh to show signal options
- **Check workflow state**: Signals can only be sent to running workflows
- **Use CLI as fallback**: If UI doesn't work, use the Temporal CLI command shown above

### Timeout Issues
- **Check timeout configuration**: Default is 1 hour, can be configured in journey manifest
- **Increase timeout**: Modify the `timeout` field in the human step configuration

## Example: Complete Test Flow

```bash
# Terminal 1: Start Temporal server
temporal server start-dev

# Terminal 2: Start worker
cd temporal_executor
python run_executor.py worker

# Terminal 3: Execute HITL journey
python run_executor.py execute ../compiled_outputs/compiled_hitl.json
# Note the workflow ID from output (e.g., "journey-hitl-sample-001")

# Terminal 4: Send approval signal (after workflow reaches approval step)
temporal workflow signal \
  --workflow-id journey-hitl-sample-001 \
  --name human_approval_signal \
  --input '{"decision": "approved", "approved_by": "test-user"}'

# Or use the Web UI at http://localhost:8233
```

## Monitoring in Web UI

The Temporal Web UI provides excellent visibility:

1. **Workflow List**: See all running and completed workflows
2. **Workflow Details**: 
   - View execution history
   - See pending signals
   - Monitor step execution
3. **Timeline View**: Visual representation of workflow execution
4. **Logs**: View workflow and activity logs

## Next Steps

After testing manual approval:
- Integrate with notification systems (email, Slack, etc.)
- Add approval forms with validation
- Implement role-based approval workflows
- Add approval history and audit logging
