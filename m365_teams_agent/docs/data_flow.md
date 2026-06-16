# Data Flow & Schema Spec — M365 Teams Agent

This document defines the schema payloads, data mappings, and state representations used across the Microsoft Teams webhook service.

---

## 1. Webhook Activity Input Payload

When a user messages the bot, Microsoft Teams forwards a JSON body containing conversation identifiers:

```json
{
  "conversation_id": "conv-99201-9a8b",
  "user_upn": "yashwanth.c@company.onmicrosoft.com",
  "text": "Show my calendar events"
}
```

---

## 2. Adaptive Card Response Payload

If calendar events are requested, the API returns a standard Microsoft Bot Framework message envelope with an Adaptive Card attachment:

```json
{
  "type": "message",
  "text": "Here are your upcoming calendar events:",
  "attachments": [
    {
      "contentType": "application/vnd.microsoft.card.adaptive",
      "content": {
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.4",
        "body": [
          {
            "type": "TextBlock",
            "text": "Your Upcoming M365 Calendar Events",
            "weight": "Bolder",
            "size": "Medium",
            "color": "Accent"
          }
        ],
        "actions": [
          {
            "type": "Action.OpenUrl",
            "title": "Open Calendar in Outlook",
            "url": "https://outlook.office.com/calendar"
          }
        ]
      }
    }
  ]
}
```

---

## 3. Cosmos DB Conversation State Schema

Each session partition is persisted with the following document structure:

```json
{
  "id": "conv-99201-9a8b",
  "session_id": "conv-99201-9a8b",
  "turns": [
    {
      "role": "user",
      "text": "Show my calendar events"
    },
    {
      "role": "bot",
      "text": "Here are your upcoming calendar events:"
    }
  ]
}
```
*Note: The `session_id` acts as the document partition key in Azure Cosmos DB.*
