import anthropic
import os
import sys
from datetime import datetime

client = anthropic.Anthropic()

AGENT_ID = os.environ["AGENT_ID"]
ENV_ID = os.environ["ENV_ID"]
VAULT_ID = os.environ["VAULT_ID"]


def main():
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"Starting meeting prep for {today}")

    session = client.beta.sessions.create(
        agent=AGENT_ID,
        environment_id=ENV_ID,
        vault_ids=[VAULT_ID],
        title=f"Meeting Prep - {today}",
    )
    print(f"Session: {session.id}")

    client.beta.sessions.events.send(
        session_id=session.id,
        events=[{
            "type": "user.message",
            "content": [{"type": "text", "text": "Prepare my meeting briefing for today."}],
        }],
    )

    print("Streaming events...")
    for event in client.beta.sessions.events.stream(session_id=session.id):
        if event.type == "agent.message":
            text = ""
            if event.content:
                text = getattr(event.content[0], "text", "")
            print(f"  [msg] {text[:120]}...")

        elif event.type == "agent.mcp_tool_use":
            print(f"  [mcp] {event.mcp_server_name}.{event.name}")

        elif event.type == "agent.tool_use":
            print(f"  [tool] {event.name}")

        elif event.type == "session.error":
            print(f"  [ERROR] {event}", file=sys.stderr)

        elif event.type == "session.status_idle":
            stop = getattr(event, "stop_reason", None)
            stop_type = getattr(stop, "type", "") if stop else ""
            if stop_type == "end_turn":
                print("Done - agent finished.")
                break
            elif stop_type == "requires_action":
                print("WARN: Unexpected requires_action, stopping.", file=sys.stderr)
                break

        elif event.type == "session.status_terminated":
            print("ERROR: Session terminated unexpectedly.", file=sys.stderr)
            break

    final = client.beta.sessions.retrieve(session.id)
    u = final.usage
    print(f"Tokens: in={u.input_tokens} out={u.output_tokens} cache_read={u.cache_read_input_tokens}")

    client.beta.sessions.archive(session.id)
    print(f"Session {session.id} archived.")


if __name__ == "__main__":
    main()
