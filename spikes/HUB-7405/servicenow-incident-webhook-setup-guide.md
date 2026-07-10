# ServiceNow Incident Webhook Setup Guide

## Step 1: Open Your DEV Instance

1. Login to your ServiceNow developer instance:
   - `https://devXXXXX.service-now.com`
2. Make sure you have admin access.

## Step 2: Create Business Rule

Navigate to:

- All -> System Definition -> Business Rules -> New

Use the following configuration:

- Name: `Incident Webhook`
- Table: `Incident [incident]`
- When: `after`
- Insert: checked
- Update: checked
- Delete: checked
- Advanced: checked

## Step 3: Add Script

Use this script in the Business Rule:

```javascript
(function executeRule(current, previous) {

    var body = {
        event: current.operation(),
        sys_id: current.getUniqueValue(),
        number: current.number.toString(),
        short_description: current.short_description.toString(),
        state: current.state.toString(),
        updated_on: current.sys_updated_on.toString()
    };

    var rm = new sn_ws.RESTMessageV2();

    rm.setEndpoint("https://webhook.site/your-id");
    rm.setHttpMethod("POST");
    rm.setRequestHeader("Content-Type", "application/json");
    rm.setRequestBody(JSON.stringify(body));

    try {
        var response = rm.execute();
        gs.info("Webhook sent. Response: " + response.getStatusCode());
    } catch (e) {
        gs.error("Webhook failed: " + e.message);
    }

})(current, previous);
```

## Step 4: Get Webhook URL

1. Go to `https://webhook.site`.
2. Copy your generated webhook URL.
3. Replace this endpoint in the script:
   - `https://webhook.site/your-id`

## Step 5: Activate Business Rule

1. Ensure the Business Rule is Active.
2. Click Submit.

## Step 6: Test Insert, Update, and Delete

1. Create a new Incident and verify a webhook is received.
2. Update the Incident (for example: Short Description or State) and verify another webhook is received.
3. Delete the Incident and verify the delete event is received.

## Expected Output

### 1) Insert

```json
{
  "event": "insert",
  "sys_id": "1c5e8da33ba103942bf9bcc643e45ae0",
  "number": "INC0010015",
  "short_description": "Test webhook",
  "state": "1",
  "updated_on": "2026-06-24 05:27:49"
}
```

### 2) Update

```json
{
  "event": "update",
  "sys_id": "1c5e8da33ba103942bf9bcc643e45ae0",
  "number": "INC0010015",
  "short_description": "Test webhook updated",
  "state": "1",
  "updated_on": "2026-06-24 05:30:43"
}
```

### 3) Delete

```json
{
  "event": "delete",
  "sys_id": "9c647d2f3b0d8f902bf9bcc643e45a4f",
  "number": "INC0010012",
  "short_description": "Application performance issues in newly created agents",
  "state": "1",
  "updated_on": "2026-05-30 11:43:17"
}
```