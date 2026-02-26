# Ollama Local AI API

Local LLM API powered by [Ollama](https://ollama.com), running on a Windows PC with RTX 2060 (6GB VRAM).

## Base URL

```
http://192.168.11.159:11434
```

> Device must be on the same Wi-Fi network.

---

## Available Models

| Model | Type | Think Mode | Vision | VRAM |
|-------|------|-----------|--------|------|
| `qwen3-4b-fast` | Text | ✅ | ❌ | 3.6 GB (100% GPU) |
| `qwen3-vl:4b` | Vision + Text | ✅ | ✅ | ~4 GB |

---

## Endpoints

### `GET /` — Health Check

```bash
curl http://192.168.11.159:11434/
# → "Ollama is running"
```

### `GET /api/tags` — List Models

```bash
curl http://192.168.11.159:11434/api/tags
```

```json
{
  "models": [
    { "name": "qwen3-4b-fast:latest", "size": 2500000000 },
    { "name": "qwen3-vl:4b", "size": 3300000000 }
  ]
}
```

### `POST /v1/chat/completions` — Chat (OpenAI-compatible)

**Headers**
```
Content-Type: application/json
```

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `model` | string | ✅ | Model name |
| `messages` | array | ✅ | Conversation history |
| `stream` | boolean | | `true` for streaming (default: `false`) |

---

## Usage Examples

### Text Chat (Non-Streaming)

```bash
curl http://192.168.11.159:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3-4b-fast",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": false
  }'
```

**Response**
```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "Hello! How can I help you?"
    }
  }]
}
```

---

### Text Chat (Streaming)

```bash
curl -N http://192.168.11.159:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3-4b-fast",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

**Stream chunks**
```
data: {"choices":[{"delta":{"content":"Hello"},"finish_reason":null}]}
data: {"choices":[{"delta":{"content":"!"},"finish_reason":null}]}
data: [DONE]
```

---

### Think Mode (Extended Reasoning)

Prefix your prompt with `/think` to enable step-by-step reasoning.

```json
{
  "model": "qwen3-4b-fast",
  "messages": [{"role": "user", "content": "/think Explain quantum entanglement"}],
  "stream": true
}
```

**Think mode streaming — two separate fields in `delta`:**

```json
{"delta": {"content": "",        "reasoning": "Let me think..."}}
{"delta": {"content": "",        "reasoning": "Quantum entanglement means..."}}
{"delta": {"content": "Quantum", "reasoning": ""}}
{"delta": {"content": " entanglement...", "reasoning": ""}}
```

| Field | Description |
|-------|-------------|
| `delta.reasoning` | Real-time thinking process (streamed first) |
| `delta.content` | Final answer (streamed after thinking completes) |

---

### Vision — Image + Text (qwen3-vl:4b only)

```json
{
  "model": "qwen3-vl:4b",
  "messages": [{
    "role": "user",
    "content": [
      {
        "type": "image_url",
        "image_url": { "url": "data:image/jpeg;base64,<BASE64_STRING>" }
      },
      {
        "type": "text",
        "text": "/think Describe this image in detail"
      }
    ]
  }],
  "stream": true
}
```

---

## Response Format

### Non-Streaming

```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion",
  "model": "qwen3-4b-fast",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "The answer is 2."
    },
    "finish_reason": "stop"
  }]
}
```

### Streaming Chunk

```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion.chunk",
  "choices": [{
    "index": 0,
    "delta": {
      "role": "assistant",
      "content": "token",
      "reasoning": ""
    },
    "finish_reason": null
  }]
}
```

---

## iOS / Swift Quick Start

```swift
let url = URL(string: "http://192.168.11.159:11434/v1/chat/completions")!
var request = URLRequest(url: url)
request.httpMethod = "POST"
request.setValue("application/json", forHTTPHeaderField: "Content-Type")

let body: [String: Any] = [
    "model": "qwen3-4b-fast",
    "messages": [["role": "user", "content": "/think Hello!"]],
    "stream": true
]
request.httpBody = try! JSONSerialization.data(withJSONObject: body)

let (stream, _) = try await URLSession.shared.bytes(for: request)
for try await line in stream.lines {
    guard line.hasPrefix("data: "), line != "data: [DONE]",
          let data = line.dropFirst(6).data(using: .utf8),
          let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
          let choices = json["choices"] as? [[String: Any]],
          let delta = choices.first?["delta"] as? [String: Any] else { continue }

    if let reasoning = delta["reasoning"] as? String, !reasoning.isEmpty {
        print("[THINK]", reasoning)
    }
    if let content = delta["content"] as? String, !content.isEmpty {
        print("[REPLY]", content)
    }
}
```

> Add to `Info.plist` to allow HTTP:
> ```xml
> <key>NSAppTransportSecurity</key>
> <dict>
>   <key>NSExceptionDomains</key>
>   <dict>
>     <key>192.168.11.159</key>
>     <dict>
>       <key>NSExceptionAllowsInsecureHTTPLoads</key>
>       <true/>
>     </dict>
>   </dict>
> </dict>
> ```

---

## Python Quick Start

```python
import requests

response = requests.post(
    "http://192.168.11.159:11434/v1/chat/completions",
    json={
        "model": "qwen3-4b-fast",
        "messages": [{"role": "user", "content": "/think What is 1+1?"}],
        "stream": False
    }
)
print(response.json()["choices"][0]["message"]["content"])
```

---

## Notes

- Ollama must be running with `OLLAMA_HOST=0.0.0.0:11434`
- Context length: 4096 tokens (optimized for 6GB VRAM)
- GPU: NVIDIA RTX 2060 6GB, 100% GPU inference
