# CROPGPT React Frontend

Install dependencies:

```powershell
npm install
```

Run the development server:

```powershell
npm run dev
```

The UI sends each message to the configured chat API endpoint. The default endpoint is:

```text
http://localhost:8000/chat
```

Expected request:

```json
{
  "message": "How do I control maize necrosis?",
  "input": "How do I control maize necrosis?",
  "history": [
    {
      "role": "assistant",
      "content": "Hi, I am CROPGPT..."
    }
  ]
}
```

Supported response shapes:

```json
{ "reply": "..." }
```

```json
{ "response": "..." }
```

```json
{ "answer": "..." }
```

```json
{ "output": "..." }
```

Plain text responses are also supported.

Use the settings button in the header to change the endpoint or switch to demo mode.
