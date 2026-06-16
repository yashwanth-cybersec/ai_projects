# Interview Q&A Preparation — M365 Teams Agent

This guide provides answers to common integration and cloud engineering questions about the M365 Teams Agent, tailored for developer and solutions architect interviews.

---

### Q1: How do Adaptive Cards handle interactive actions in Microsoft Teams? How does the backend receive submissions?
**Answer**:
Adaptive Cards support interactive actions like `Action.Submit` or `Action.Execute` (Adaptive Cards v1.4+).
1. **Interactive Submissions**: When a user clicks a button (e.g. "Acknowledge Incident" in our alert card), the Microsoft Bot Framework intercepts the tap and sends a POST request to our webhook.
2. **Activity Handling**: The JSON activity body received has a `value` field containing the developer-defined JSON data (e.g. `{"action": "acknowledge", "incident_id": "INC-88910"}`). The backend parses this payload, updates state, and returns a replacement card or text confirming acknowledgment.

---

### Q2: What permission scopes are required to read calendars via MS Graph API, and how do you configure authorization?
**Answer**:
1. **Scopes**: Reading calendar events requires `Calendars.Read` or `Calendars.ReadWrite`.
2. **Authorization Type**: 
   - **Delegated Permissions**: Requires a logged-in user context (using OAuth Authorization Code flow). The bot acts *on behalf of* the user.
   - **Application Permissions**: Runs as a background service without a user context (using OAuth Client Credentials flow). Requires Admin Consent in Azure Portal.
Our architecture implements **Application Permissions** authenticated via client credentials, which is ideal for bot daemons and automated notification workflows.

---

### Q3: Why did you transition conversation memory to Cosmos DB instead of using local SQLite files?
**Answer**:
- **SQLite Limitations**: SQLite is a file-based SQL database. When running serverless backends (like Azure Functions or auto-scaling container apps), compute nodes are stateless and transient. SQLite files get destroyed when containers recycle, and multiple concurrent processes can cause file locks.
- **Cosmos DB Advantages**: Cosmos DB is a fully managed, horizontally scalable NoSQL database. It supports high concurrency and distributes data across logical partitions based on a partition key (such as `session_id`). This makes state lookup incredibly fast, highly available, and persistent across stateless function invocations.

---

### Q4: How does Power Automate interact with your Teams Bot, and why is this useful for non-technical users?
**Answer**:
1. **Integration**: We expose a webhook endpoint (`/api/automate/trigger`). In Power Automate, non-technical users build flows (e.g. "When a new file is uploaded to SharePoint") and add an "HTTP POST" action targeting our endpoint with the custom payload.
2. **Usefulness**: It allows users to leverage existing enterprise pipelines (SharePoint, Outlook, Excel) to trigger complex agentic reasoning and notification events inside Teams without needing to touch the Python source code or redeploy backends.
