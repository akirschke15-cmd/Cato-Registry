import { useState, type MouseEvent } from "react";
import { recordInstall } from "../lib/queries";
import { useToast } from "./Toast";

interface CmdProps {
  cmd: string;
  block?: boolean;
  trackSlug?: string;
  trackMethod?: string;
}

export function Cmd({ cmd, block, trackSlug, trackMethod }: CmdProps) {
  const [copied, setCopied] = useState(false);
  const push = useToast();
  const onCopy = async (e: MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard.writeText(cmd).catch(() => {});
    setCopied(true);
    push("Copied install command");
    if (trackSlug && trackMethod) {
      try { await recordInstall(trackSlug, trackMethod); } catch { /* swallow */ }
    }
    setTimeout(() => setCopied(false), 1500);
  };

  if (block) {
    return (
      <div className="cmd-block">
        <button className={`copy ${copied ? "copied" : ""}`} onClick={onCopy}>
          {copied ? "Copied" : "Copy"}
        </button>
        <code dangerouslySetInnerHTML={{ __html: highlightJson(cmd) }} />
      </div>
    );
  }
  return (
    <div className="cmd">
      <code>{cmd}</code>
      <button className={`copy ${copied ? "copied" : ""}`} onClick={onCopy}>
        {copied ? "✓ Copied" : "Copy"}
      </button>
    </div>
  );
}

export function highlightJson(s: string): string {
  if (!s) return "";
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/("[^"]+")(\s*:)/g, '<span class="json-key">$1</span>$2')
    .replace(/:\s*("(?:[^"\\]|\\.)*")/g, ': <span class="json-str">$1</span>')
    .replace(/:\s*(\d+(?:\.\d+)?)/g, ': <span class="json-num">$1</span>');
}

// Tiny markdown renderer (good enough for sample README content)
export function renderMd(md: string): string {
  if (!md) return "";
  let s = md;
  s = s.replace(/```(\w+)?\n([\s\S]*?)```/g, (_, _lang, code) => {
    return `<pre><code>${code
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")}</code></pre>`;
  });
  s = s.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  s = s.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  s = s.replace(/^# (.+)$/gm, "<h1>$1</h1>");
  s = s.replace(/^> (.+)$/gm, "<blockquote>$1</blockquote>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/(?:^|\n)((?:- .+\n?)+)/g, (_m, block: string) => {
    const items = block
      .trim()
      .split("\n")
      .map((l) => l.replace(/^- /, ""))
      .map((li) => `<li>${li}</li>`)
      .join("");
    return `\n<ul>${items}</ul>\n`;
  });
  s = s.replace(/(?:^|\n)((?:\d+\. .+\n?)+)/g, (_m, block: string) => {
    const items = block
      .trim()
      .split("\n")
      .map((l) => l.replace(/^\d+\. /, ""))
      .map((li) => `<li>${li}</li>`)
      .join("");
    return `\n<ol>${items}</ol>\n`;
  });
  s = s
    .split(/\n{2,}/)
    .map((blk) => {
      if (/^\s*<(h\d|ul|ol|pre|blockquote)/.test(blk)) return blk;
      if (!blk.trim()) return "";
      return `<p>${blk.replace(/\n/g, "<br>")}</p>`;
    })
    .join("\n");
  return s;
}
