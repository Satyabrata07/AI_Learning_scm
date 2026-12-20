import API_BASE_URL from '../config';
import { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  Document,
  HeadingLevel,
  Packer,
  Paragraph,
  TextRun
} from 'docx';

const API_URL = 'http://127.0.0.1:8000/ai/chat';
const HISTORY_API_URL = 'http://127.0.0.1:8000/ai/conversations';

function formatDate(value) {
  if (!value) return '';

  return new Date(value).toLocaleString([], {
    dateStyle: 'medium',
    timeStyle: 'short'
  });
}

function AIAssistant() {
  const [message, setMessage] = useState('');
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [conversations, setConversations] = useState([]);

  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [openingConversation, setOpeningConversation] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [error, setError] = useState('');
  const [historyError, setHistoryError] = useState('');
  const [chatEnded, setChatEnded] = useState(false);

  // Load conversation history
  async function loadConversations() {
    setHistoryLoading(true);
    setHistoryError('');

    try {
      const response = await fetch(HISTORY_API_URL);

      if (!response.ok) {
        throw new Error('Could not load chat history.');
      }

      const data = await response.json();
      setConversations(data.conversations || []);

    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    loadConversations();
  }, []);

  // Send a message
  async function sendMessage(event) {
    event.preventDefault();

    const userMessage = message.trim();

    if (!userMessage || loading || deleting) return;

    setError('');
    setChatEnded(false);

    const updatedMessages = [
      ...messages,
      { role: 'user', content: userMessage }
    ];

    setMessages(updatedMessages);
    setMessage('');
    setLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: userMessage,
          conversation_id: conversationId,
          provider: 'nvidia'
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Something went wrong.');
      }

      setConversationId(data.conversation_id);

      setMessages([
        ...updatedMessages,
        {
          role: 'assistant',
          content: data.ai_response
        }
      ]);

      loadConversations();

    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Open saved conversation
  async function openConversation(id) {
    if (openingConversation || deleting || loading) return;

    setOpeningConversation(true);
    setError('');

    try {
      const response = await fetch(`${HISTORY_API_URL}/${id}`);

      if (!response.ok) {
        throw new Error('Could not open this conversation.');
      }

      const data = await response.json();

      setConversationId(data.conversation_id);
      setMessages(data.messages || []);
      setMessage('');
      setChatEnded(false);

    } catch (err) {
      setError(err.message);
    } finally {
      setOpeningConversation(false);
    }
  }

  // Start a new chat
  function startNewChat() {
    if (loading || deleting) return;

    setConversationId(null);
    setMessages([]);
    setMessage('');
    setError('');
    setChatEnded(false);
  }

  // End current chat without deleting it
  function endChat() {
    if (loading || deleting) return;

    setConversationId(null);
    setMessages([]);
    setMessage('');
    setError('');
    setChatEnded(true);
  }

  // Rename conversation
  async function renameChat(item) {
    if (deleting || loading) return;

    const newTitle = window.prompt(
      'Enter a new conversation title:',
      item.title || ''
    );

    if (newTitle === null) return;

    const title = newTitle.trim();

    if (!title) {
      window.alert('Conversation title cannot be empty.');
      return;
    }

    if (title.length > 255) {
      window.alert('Conversation title cannot exceed 255 characters.');
      return;
    }

    try {
      const response = await fetch(
        `${HISTORY_API_URL}/${item.conversation_id}`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ title })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Could not rename conversation.');
      }

      setConversations((previous) =>
        previous.map((conversation) =>
          conversation.conversation_id === item.conversation_id
            ? { ...conversation, title: data.title }
            : conversation
        )
      );

    } catch (err) {
      setError(err.message);
    }
  }

  // Export one conversation as a Markdown file
  
  // Export one conversation as PDF, Word, or Markdown
  async function exportConversation(item, format = 'pdf') {
    // Open PDF window immediately to avoid popup blocking.
    const printWindow = format === 'pdf'
      ? window.open('', '_blank')
      : null;

    if (format === 'pdf' && !printWindow) {
      setError('Please allow pop-ups for this site to export a PDF.');
      return;
    }

    try {
      setError('');

      const response = await fetch(
        `${HISTORY_API_URL}/${item.conversation_id}`
      );

      if (!response.ok) {
        throw new Error('Could not export this conversation.');
      }

      const data = await response.json();

      const safeTitle = (data.title || 'supplyiq-conversation')
        .replace(/[<>:"/\\|?*]+/g, '')
        .trim()
        .replace(/\s+/g, '-')
        .slice(0, 70) || 'supplyiq-conversation';

      const chatMessages = data.messages || [];

      // MARKDOWN EXPORT
      if (format === 'md') {
        const exportContent = [
          `# ${data.title || 'SupplyIQ Conversation'}`,
          '',
          `Conversation ID: ${data.conversation_id}`,
          `Provider: ${data.provider || 'NVIDIA'}`,
          `Exported: ${new Date().toLocaleString()}`,
          '',
          '---',
          '',
          ...chatMessages.flatMap((chatMessage) => [
            `## ${chatMessage.role === 'user' ? 'You' : 'SupplyIQ AI'}`,
            '',
            chatMessage.content || '',
            '',
            '---',
            ''
          ])
        ].join('\n');

        const blob = new Blob(
          [exportContent],
          { type: 'text/markdown;charset=utf-8' }
        );

        downloadBlob(blob, `${safeTitle}.md`);
        return;
      }

      // WORD EXPORT
      if (format === 'docx') {
        const children = [
          new Paragraph({
            text: data.title || 'SupplyIQ Conversation',
            heading: HeadingLevel.TITLE
          }),
          new Paragraph({
            text: `Conversation ID: ${data.conversation_id}`
          }),
          new Paragraph({
            text: `Provider: ${data.provider || 'NVIDIA'}`
          }),
          new Paragraph({
            text: `Exported: ${new Date().toLocaleString()}`
          }),
          new Paragraph({ text: '' })
        ];

        chatMessages.forEach((chatMessage) => {
          children.push(
            new Paragraph({
              text: chatMessage.role === 'user'
                ? 'You'
                : 'SupplyIQ AI',
              heading: HeadingLevel.HEADING_2
            })
          );

          const lines = (chatMessage.content || '').split('\n');
          let insideCodeBlock = false;

          lines.forEach((line) => {
            const trimmed = line.trim();

            if (trimmed.startsWith('```')) {
              insideCodeBlock = !insideCodeBlock;
              return;
            }

            if (!trimmed) {
              children.push(new Paragraph({ text: '' }));
              return;
            }

            if (insideCodeBlock) {
              children.push(
                new Paragraph({
                  children: [
                    new TextRun({
                      text: line,
                      font: 'Courier New',
                      size: 18
                    })
                  ]
                })
              );
              return;
            }

            if (/^#{1,3}\s/.test(trimmed)) {
              const level = trimmed.match(/^#+/)[0].length;
              const heading = trimmed.replace(/^#{1,3}\s+/, '');

              children.push(
                new Paragraph({
                  text: heading,
                  heading: level === 1
                    ? HeadingLevel.HEADING_1
                    : level === 2
                      ? HeadingLevel.HEADING_2
                      : HeadingLevel.HEADING_3
                })
              );
              return;
            }

            if (/^[-*]\s+/.test(trimmed)) {
              children.push(
                new Paragraph({
                  text: trimmed.replace(/^[-*]\s+/, ''),
                  bullet: { level: 0 }
                })
              );
              return;
            }

            if (/^\d+[.)]\s+/.test(trimmed)) {
              children.push(
                new Paragraph({
                  text: trimmed.replace(/^\d+[.)]\s+/, ''),
                  bullet: { level: 0 }
                })
              );
              return;
            }

            if (/^\|?[-:\s|]+\|?$/.test(trimmed)) {
              return;
            }

            const plainText = trimmed
              .replace(/^>\s?/, '')
              .replace(/\*\*(.*?)\*\*/g, '$1')
              .replace(/\*(.*?)\*/g, '$1')
              .replace(/`(.*?)`/g, '$1')
              .replace(/\[(.*?)\]\((.*?)\)/g, '$1 ($2)');

            children.push(
              new Paragraph({ text: plainText })
            );
          });

          children.push(new Paragraph({ text: '' }));
        });

        const documentFile = new Document({
          sections: [{ children }]
        });

        const blob = await Packer.toBlob(documentFile);

        downloadBlob(blob, `${safeTitle}.docx`);
        return;
      }

      // PDF EXPORT
      if (format === 'pdf') {
        const escapeHtml = (value) => String(value ?? '')
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#39;');

        const messageHtml = chatMessages.map((chatMessage) => {
          const role = chatMessage.role === 'user'
            ? 'You'
            : 'SupplyIQ AI';

          const contentHtml = renderToStaticMarkup(
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {chatMessage.content || ''}
            </ReactMarkdown>
          );

          return `
            <section class="message">
              <h2>${escapeHtml(role)}</h2>
              <div class="message-content">${contentHtml}</div>
            </section>
          `;
        }).join('');

        printWindow.document.open();

        printWindow.document.write(`
          <!doctype html>
          <html>
            <head>
              <meta charset="utf-8" />
              <title>${escapeHtml(data.title || 'SupplyIQ Conversation')}</title>

              <style>
                @page {
                  size: A4;
                  margin: 18mm;
                }

                body {
                  font-family: Arial, Helvetica, sans-serif;
                  color: #243247;
                  font-size: 11pt;
                  line-height: 1.6;
                }

                h1 {
                  color: #17365d;
                  font-size: 22pt;
                  margin-bottom: 8px;
                }

                h2 {
                  color: #245b9e;
                  font-size: 13pt;
                  border-bottom: 1px solid #dce4ef;
                  padding-bottom: 5px;
                  margin-top: 22px;
                }

                .metadata {
                  color: #64748b;
                  font-size: 9pt;
                }

                .message {
                  page-break-inside: avoid;
                }

                p {
                  margin: 7px 0;
                }

                table {
                  width: 100%;
                  border-collapse: collapse;
                  margin: 12px 0;
                }

                th, td {
                  border: 1px solid #cbd5e1;
                  padding: 7px;
                  text-align: left;
                }

                th {
                  background: #eff5fc;
                }

                pre {
                  white-space: pre-wrap;
                  background: #f1f5f9;
                  padding: 10px;
                }

                code {
                  font-family: Consolas, monospace;
                }

                blockquote {
                  border-left: 3px solid #4388e8;
                  padding-left: 12px;
                  color: #475569;
                }

                a {
                  color: #2563eb;
                }
              </style>
            </head>

            <body>
              <h1>${escapeHtml(data.title || 'SupplyIQ Conversation')}</h1>

              <div class="metadata">
                <p>Conversation ID: ${escapeHtml(data.conversation_id)}</p>
                <p>Provider: ${escapeHtml(data.provider || 'NVIDIA')}</p>
                <p>Exported: ${escapeHtml(new Date().toLocaleString())}</p>
              </div>

              ${messageHtml}
            </body>
          </html>
        `);

        printWindow.document.close();
        printWindow.focus();
        printWindow.print();
      }

    } catch (err) {
      if (printWindow && !printWindow.closed) {
        printWindow.close();
      }

      setError(err.message || 'Could not export this conversation.');
    }
  }

  // Download a generated file
  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');

    link.href = url;
    link.download = filename;

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }


  // Delete one conversation
  async function deleteChat(id) {
    if (deleting || loading) return;

    const confirmed = window.confirm(
      'Permanently delete this conversation and all its messages?'
    );

    if (!confirmed) return;

    setDeleting(true);
    setError('');

    try {
      const response = await fetch(
        `${HISTORY_API_URL}/${id}`,
        { method: 'DELETE' }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Could not delete conversation.');
      }

      setConversations((previous) =>
        previous.filter((item) => item.conversation_id !== id)
      );

      if (conversationId === id) {
        startNewChat();
      }

    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  }

  // Clear all conversations
  async function clearAllHistory() {
    if (deleting || loading || conversations.length === 0) return;

    const confirmed = window.confirm(
      `Permanently delete all ${conversations.length} conversations and their messages? This cannot be undone.`
    );

    if (!confirmed) return;

    setDeleting(true);
    setError('');

    try {
      const response = await fetch(
        HISTORY_API_URL,
        { method: 'DELETE' }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Could not clear chat history.');
      }

      setConversations([]);
      setConversationId(null);
      setMessages([]);
      setMessage('');
      setChatEnded(false);

    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  }

  function useSuggestion(text) {
    setMessage(text);
  }

  return (
    <section className="dashboard-content ai-page">

      <div className="page-heading">
        <div>
          <div className="ai-eyebrow">SUPPLYIQ INTELLIGENCE</div>
          <h1>AI Assistant</h1>
          <p>Ask questions about your supply chain operations.</p>
        </div>
      </div>

      <div className="ai-layout">

        {/* CONVERSATION HISTORY */}

        <aside className="ai-history">

          <div className="ai-history-header">
            <strong>Chat History</strong>

            <div className="ai-history-actions">

              <button
                type="button"
                className="ai-refresh-button"
                onClick={loadConversations}
                disabled={historyLoading || deleting}
                title="Refresh history"
              >
                ↻
              </button>

              <button
                type="button"
                className="ai-clear-button"
                onClick={clearAllHistory}
                disabled={!conversations.length || deleting || loading}
              >
                Clear All
              </button>

            </div>
          </div>

          {historyError && (
            <div className="ai-history-error">
              {historyError}
            </div>
          )}

          <div className="ai-history-list">

            {historyLoading && conversations.length === 0 && (
              <p className="ai-history-empty">
                Loading conversations...
              </p>
            )}

            {!historyLoading && conversations.length === 0 && (
              <p className="ai-history-empty">
                No conversations yet.
              </p>
            )}

            {conversations.map((item) => (
              <div
                key={item.conversation_id}
                className={`ai-history-item ${
                  conversationId === item.conversation_id ? 'active' : ''
                }`}
              >

                <button
                  type="button"
                  className="ai-history-open"
                  onClick={() => openConversation(item.conversation_id)}
                  disabled={openingConversation || deleting || loading}
                >
                  <strong>
                    {item.title || 'New conversation'}
                  </strong>

                  <span>
                    {formatDate(item.updated_at)}
                  </span>
                </button>

                <div className="ai-history-item-actions">

                  <button
  type="button"
  className="ai-small-action"
  title="Export as PDF"
  onClick={() => exportConversation(item, 'pdf')}
  disabled={deleting}
>
  PDF
</button>

<button
  type="button"
  className="ai-small-action"
  title="Export as Word document"
  onClick={() => exportConversation(item, 'docx')}
  disabled={deleting}
>
  Word
</button>

<button
  type="button"
  className="ai-small-action"
  title="Export as Markdown"
  onClick={() => exportConversation(item, 'md')}
  disabled={deleting}
>
  MD
</button>

                  <button
                    type="button"
                    className="ai-small-action"
                    title="Export conversation"
                    onClick={() => exportConversation(item)}
                    disabled={deleting}
                  >
                    Export
                  </button>

                  <button
                    type="button"
                    className="ai-delete-button"
                    title="Delete conversation"
                    onClick={() => deleteChat(item.conversation_id)}
                    disabled={deleting || loading}
                  >
                    Delete
                  </button>

                </div>

              </div>
            ))}

          </div>

        </aside>

        {/* MAIN CHAT */}

        <div className="ai-main">

          <div className="ai-toolbar">

            <button
              type="button"
              className="ai-new-chat-button"
              onClick={startNewChat}
              disabled={loading || deleting}
            >
              + New Chat
            </button>

            <button
              type="button"
              className="ai-end-chat-button"
              onClick={endChat}
              disabled={
                (!conversationId && messages.length === 0) ||
                loading ||
                deleting
              }
            >
              End Chat
            </button>

          </div>

          <div className="ai-workspace">

            <div className="ai-chat-header">

              <div className="ai-chat-avatar">✧</div>

              <div>
                <strong>SupplyIQ AI</strong>
                <span>NVIDIA · Nemotron</span>
              </div>

              <div className="ai-online">
                <span></span>
                Online
              </div>

            </div>

            <div className="ai-messages">

              {chatEnded && messages.length === 0 && (
                <div className="ai-chat-ended">
                  <div className="ai-welcome-icon">✓</div>

                  <h2>Conversation ended</h2>

                  <p>
                    Your conversation has been saved in Chat History.
                    Select it whenever you want to continue, or start
                    a new chat.
                  </p>
                </div>
              )}

              {!chatEnded && messages.length === 0 && (
                <div className="ai-welcome">

                  <div className="ai-welcome-icon">✧</div>

                  <h2>How can I help you today?</h2>

                  <p>
                    Ask me about purchase orders, suppliers, shipments,
                    inventory, costs and supply chain performance.
                  </p>

                  <div className="ai-suggestions">

                    <button
                      type="button"
                      onClick={() => useSuggestion(
                        'Give me an overview of our supply chain performance.'
                      )}
                    >
                      Analyse overall supply chain performance
                    </button>

                    <button
                      type="button"
                      onClick={() => useSuggestion(
                        'Identify our suppliers with the highest delivery risks.'
                      )}
                    >
                      Identify high-risk suppliers
                    </button>

                    <button
                      type="button"
                      onClick={() => useSuggestion(
                        'Analyse our inventory and identify items requiring attention.'
                      )}
                    >
                      Analyse inventory risks
                    </button>

                    <button
                      type="button"
                      onClick={() => useSuggestion(
                        'Give me an overview of our shipment performance.'
                      )}
                    >
                      Review shipment performance
                    </button>

                  </div>
                </div>
              )}

              {messages.map((item, index) => (
                <div
                  key={`${index}-${item.role}`}
                  className={`ai-message-row ${
                    item.role === 'user'
                      ? 'user-message'
                      : 'assistant-message'
                  }`}
                >

                  <div className="ai-message-avatar">
                    {item.role === 'user' ? 'You' : '✧'}
                  </div>

                  <div className="ai-message-content">

                    <strong>
                      {item.role === 'user' ? 'You' : 'SupplyIQ AI'}
                    </strong>

                    {item.role === 'assistant' ? (
                      <div className="ai-markdown">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {item.content || ''}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <p>{item.content}</p>
                    )}

                  </div>

                </div>
              ))}

              {loading && (
                <div className="ai-thinking">
                  <span></span>
                  <span></span>
                  <span></span>
                  SupplyIQ AI is thinking...
                </div>
              )}

              {error && (
                <div className="ai-error">
                  {error}
                </div>
              )}

            </div>

            {!chatEnded && (
              <form
                className="ai-input-area"
                onSubmit={sendMessage}
              >

                <textarea
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  onKeyDown={(event) => {
                    if (
                      event.key === 'Enter' &&
                      !event.shiftKey &&
                      !event.nativeEvent.isComposing
                    ) {
                      event.preventDefault();
                      sendMessage(event);
                    }
                  }}
                  placeholder="Ask SupplyIQ AI anything about your supply chain..."
                  rows={2}
                  disabled={loading || deleting}
                />

                <div className="ai-input-footer">

                  <span>
                    Enter to send · Shift + Enter for a new line
                  </span>

                  <button
                    type="submit"
                    disabled={!message.trim() || loading || deleting}
                  >
                    {loading ? 'Thinking...' : 'Send'}
                  </button>

                </div>

              </form>
            )}

          </div>
        </div>

      </div>
    </section>
  );
}

export default AIAssistant;
