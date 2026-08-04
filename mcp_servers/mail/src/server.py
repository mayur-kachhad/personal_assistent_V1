import base64
from email.mime.text import MIMEText
from mcp.server.fastmcp import FastMCP
from . import auth

mcp = FastMCP("Gmail Manager", host="0.0.0.0", port=8000)

@mcp.tool()
async def search_mail(query: str, max_results: int = 5) -> str:
    """Search for emails matching a specific Gmail query criteria (e.g., 'from:boss label:unread')."""
    try:
        service = auth.get_gmail_service()
        result = service.users().messages().list(
            userId='me', q=query, maxResults=max_results
        ).execute()
        
        messages = result.get('messages', [])
        if not messages:
            return f"No emails found matching query: '{query}'"
            
        summary_lines = []
        for msg in messages:
            detail = service.users().messages().get(userId='me', id=msg['id'], format='minimal').execute()
            summary_lines.append(f"ID: {msg['id']} | Snippet: {detail.get('snippet')}")
            
        return "\n".join(summary_lines)
    except Exception as e:
        return f"Failed to search mail: {str(e)}"

@mcp.tool()
async def read_mail(message_id: str) -> str:
    """Fetch the full content, sender info, and subject line of an email by its unique ID."""
    try:
        service = auth.get_gmail_service()
        message = service.users().messages().get(userId='me', id=message_id, format='full').execute()
        
        headers = message['payload'].get('headers', [])
        subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), 'Unknown Sender')
        
        snippet = message.get('snippet', '')
        
        def extract_text_body(payload):
            """Recursively extract text/plain body from potentially nested MIME parts."""
            # Direct body data (non-multipart message)
            if 'data' in payload.get('body', {}):
                if payload.get('mimeType') == 'text/plain' or not payload.get('parts'):
                    return base64.urlsafe_b64decode(payload['body']['data'].encode('ASCII')).decode('utf-8')
            
            # Recurse into parts
            for part in payload.get('parts', []):
                if part.get('mimeType') == 'text/plain' and 'data' in part.get('body', {}):
                    return base64.urlsafe_b64decode(part['body']['data'].encode('ASCII')).decode('utf-8')
                # Recurse into nested multipart structures
                if part.get('parts'):
                    result = extract_text_body(part)
                    if result:
                        return result
            return ""
        
        body = extract_text_body(message['payload'])
        content = body if body else snippet
        return f"From: {sender}\nSubject: {subject}\n\nContent:\n{content}"
    except Exception as e:
        return f"Failed to read message {message_id}: {str(e)}"

@mcp.tool()
async def summarize_mail(message_id: str) -> str:
    """Retrieve raw email text details specifically formatted for summarization blocks."""
    email_text = await read_mail(message_id)
    # The LangGraph agent downstream will handle the natural summarization logic.
    return f"Please provide a clean, high-level structural summary of this payload:\n\n{email_text}"

@mcp.tool()
async def send_mail(to: str, subject: str, body: str) -> str:
    """Compose and immediately send a plain-text email to a target recipient."""
    try:
        service = auth.get_gmail_service()
        
        mime_msg = MIMEText(body)
        mime_msg['to'] = to
        mime_msg['subject'] = subject
        
        raw_string = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode('utf-8')
        create_message = {'raw': raw_string}
        
        sent_msg = service.users().messages().send(userId='me', body=create_message).execute()
        return f"Email successfully dispatched! Message ID: {sent_msg.get('id')}"
    except Exception as e:
        return f"Failed to transmit email: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport='sse')