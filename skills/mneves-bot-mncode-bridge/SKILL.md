---
name: mneves-bot-mncode-bridge
description: Bridge mncode threads and OpenBot agent chats by carrying the thread origin id in notices and routing approved OpenBot replies back to the same mncode thread.
license: Apache-2.0
---

# mncode and OpenBot bridge

## Outbound notice: from an mncode thread to OpenBot

- From inside an mncode thread, send the notice with the OpenBot CLI, or with a host wrapper such as `openbot-send` that wraps it. The wrapper reads `T3CODE_THREAD_ID` and appends to the end of the notice the line `mncode origin: thread <id>` and the return instruction, for example `To reply in this thread: mncode thread send <id> "text"`.
- If you send with the raw OpenBot CLI instead of the wrapper, append both lines yourself from `T3CODE_THREAD_ID`.
- If the thread id is not available, state in the notice that there is no return path.
- Never strip or edit an origin line in a notice you receive.

## Return message: from OpenBot to the mncode thread

- When a notice arrives with an `mncode origin: thread <id>` line, keep that id as the reply destination for the conversation.
- Send text back only when the user asks for it in the OpenBot conversation. Forward exactly what they approved; do not add conclusions of your own.
- Send with `mncode thread send <id> "text"` (or `-` to read from standard input), or the equivalent MCP tool with the same thread id.
- Do not invent, shorten or round ids. If a notice has no origin line, tell the user and ask for the thread id.
- Confirm delivery by the exit status and report the thread id and result to the user.

## End-to-end test

1. Ask an mncode thread to send a test notice with the notify command (`openbot-send` where available).
2. Check the notice reached the OpenBot agent with an intact `mncode origin: thread <id>` line.
3. Reply in the OpenBot conversation and confirm the text appeared in the same mncode thread.

## Busy thread

- `mncode thread send` delivers immediately when the thread is idle. If the thread is running a turn, the message queues and runs only after the current turn ends; it can be lost if the thread finishes in that window. Check `mncode thread show <id>` to see whether it entered.
- For a parallel reply without interrupting the running turn, use `/btw <text>` in the mncode app: it opens a side chat with the thread's context while the original thread keeps working. A notice sent from that side chat carries the side chat's id as origin, and the reply returns to that side chat.
