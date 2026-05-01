import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import type { Components } from 'react-markdown';

interface Props {
  content: string;
  isUser?: boolean;
}

export default function MessageContent({ content, isUser = false }: Props) {
  const components: Components = {
    // ── Code blocks & inline code ──────────────────────────────────────────
    code({ className, children, ...props }) {
      const match = /language-(\w+)/.exec(className || '');
      const isInline = !match && !className;

      if (isInline) {
        return (
          <code className="inline-code" {...props}>
            {children}
          </code>
        );
      }

      const language = match ? match[1] : 'text';
      const codeString = String(children).replace(/\n$/, '');

      return (
        <div className="code-block-wrapper">
          <div className="code-block-header">
            <span className="code-lang">{language}</span>
            <button
              className="code-copy-btn"
              onClick={() => navigator.clipboard.writeText(codeString)}
              title="Copy code"
            >
              Copy
            </button>
          </div>
          <SyntaxHighlighter
            style={oneDark}
            language={language}
            PreTag="div"
            customStyle={{
              margin: 0,
              borderRadius: '0 0 8px 8px',
              fontSize: '13px',
              background: 'rgba(5, 8, 22, 0.95)',
              border: 'none',
            }}
          >
            {codeString}
          </SyntaxHighlighter>
        </div>
      );
    },

    // ── Paragraphs ──────────────────────────────────────────────────────────
    p({ children }) {
      return <p className="md-p">{children}</p>;
    },

    // ── Headings ────────────────────────────────────────────────────────────
    h1({ children }) { return <h1 className="md-h1">{children}</h1>; },
    h2({ children }) { return <h2 className="md-h2">{children}</h2>; },
    h3({ children }) { return <h3 className="md-h3">{children}</h3>; },

    // ── Lists ───────────────────────────────────────────────────────────────
    ul({ children }) { return <ul className="md-ul">{children}</ul>; },
    ol({ children }) { return <ol className="md-ol">{children}</ol>; },
    li({ children }) { return <li className="md-li">{children}</li>; },

    // ── Bold & Italic ───────────────────────────────────────────────────────
    strong({ children }) {
      return <strong className={`md-strong ${isUser ? 'user' : ''}`}>{children}</strong>;
    },
    em({ children }) {
      return <em className="md-em">{children}</em>;
    },

    // ── Blockquote ──────────────────────────────────────────────────────────
    blockquote({ children }) {
      return <blockquote className="md-blockquote">{children}</blockquote>;
    },

    // ── Horizontal rule ─────────────────────────────────────────────────────
    hr() { return <hr className="md-hr" />; },

    // ── Tables ──────────────────────────────────────────────────────────────
    table({ children }) {
      return (
        <div className="md-table-wrapper">
          <table className="md-table">{children}</table>
        </div>
      );
    },
    th({ children }) { return <th className="md-th">{children}</th>; },
    td({ children }) { return <td className="md-td">{children}</td>; },
  };

  return (
    <div className={`md-content ${isUser ? 'md-user' : 'md-assistant'}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {content}
      </ReactMarkdown>
    </div>
  );
}
