// Provider Markdown → Vue VNodes through an allowlist (SEC-7; risk R3 in
// docs/changes/001-m0-catalog-and-accounts/PLAN.md).
//
// The text is parsed with raw HTML disabled, so markup in it stays literal text. The token
// stream is then turned into VNodes: only the elements below are ever created, attributes are
// never copied from tokens, and link targets are re-checked here. Nothing reaches the DOM as an
// HTML string, so there is no `v-html` and no sanitiser to bypass.
import MarkdownIt from 'markdown-it';
import type Token from 'markdown-it/lib/token.mjs';
import { h, type VNode, type VNodeArrayChildren } from 'vue';

import { allowedUrl } from '@/lib/urls';

import ExternalLink from '../ExternalLink.vue';

const md = new MarkdownIt({ html: false, linkify: false, typographer: false, breaks: false });
// Strikethrough is not on the allowlist; turn the rule off so `~~x~~` stays literal.
md.disable(['strikethrough']);

/** Block and inline tokens that map to an allowlisted element. */
const ELEMENTS: Record<string, string> = {
  paragraph: 'p',
  bullet_list: 'ul',
  ordered_list: 'ol',
  list_item: 'li',
  blockquote: 'blockquote',
  table: 'table',
  thead: 'thead',
  tbody: 'tbody',
  tr: 'tr',
  th: 'th',
  td: 'td',
  em: 'em',
  strong: 'strong',
};

/** Headings render as h2–h4: the page title is the only h1 (SEC-7). */
export function clampHeading(tag: string): string {
  const level = Number(tag.slice(1));
  return `h${Math.min(4, Math.max(2, level))}`;
}

/** Only `https:` and `mailto:` links survive; anything else renders as its text. */
export function safeHref(href: string | null | undefined): string | null {
  return allowedUrl(href, ['https:', 'mailto:']);
}

interface Frame {
  type: string;
  tag: string | null;
  attrs: Record<string, string>;
  children: VNodeArrayChildren;
}

type Rendered = VNode | string | VNodeArrayChildren;

function linkNode(href: string | null, children: VNodeArrayChildren): Rendered {
  if (href === null) return children;
  if (href.startsWith('mailto:')) return h('a', { href }, children);
  return h(ExternalLink, { href }, () => children);
}

function append(frame: Frame, node: Rendered): void {
  if (Array.isArray(node)) frame.children.push(...node);
  else frame.children.push(node);
}

/** Attributes come only from this function, never copied from the token. */
function frameAttrs(base: string, token: Token): Record<string, string> {
  if (base === 'ordered_list') {
    const start = token.attrGet('start');
    return start && /^\d{1,6}$/.test(start) ? { start } : {};
  }
  if (base === 'link') return { href: safeHref(token.attrGet('href')) ?? '' };
  return {};
}

function openFrame(token: Token): Frame {
  const base = token.type.slice(0, -'_open'.length);
  const tag = base === 'heading' ? clampHeading(token.tag) : (ELEMENTS[base] ?? null);
  return { type: base, tag, attrs: frameAttrs(base, token), children: [] };
}

function closeFrame(frame: Frame): Rendered {
  if (frame.type === 'link') return linkNode(frame.attrs.href || null, frame.children);
  if (frame.tag === null) return frame.children; // not allowlisted: keep only the text
  return h(frame.tag, frame.attrs, frame.children);
}

function imageNode(token: Token): Rendered {
  // C-5: no third-party images; an image becomes a link to it, labelled with its alt text.
  const href = safeHref(token.attrGet('src'));
  const label = token.content || token.attrGet('src') || 'image';
  return linkNode(href, [label]);
}

/** A token with no open/close pair. `null` drops it: html_block / html_inline cannot occur
 * with html:false, and hr and anything else unknown is dropped. */
function leafNode(token: Token): Rendered | null {
  switch (token.type) {
    case 'inline':
      return build(token.children ?? []);
    case 'text':
      return token.content;
    case 'softbreak':
      return '\n';
    case 'hardbreak':
      return h('br');
    case 'code_inline':
      return h('code', token.content);
    case 'fence':
    case 'code_block':
      return h('pre', [h('code', token.content)]);
    case 'image':
      return imageNode(token);
    default:
      return null;
  }
}

function build(tokens: Token[]): VNodeArrayChildren {
  const root: Frame = { type: 'root', tag: null, attrs: {}, children: [] };
  const stack: Frame[] = [root];
  const top = (): Frame => stack[stack.length - 1] as Frame;

  for (const token of tokens) {
    if (token.type.endsWith('_open')) {
      stack.push(openFrame(token));
    } else if (token.type.endsWith('_close')) {
      const frame = stack.pop();
      if (!frame || stack.length === 0) throw new Error('unbalanced Markdown tokens');
      append(top(), closeFrame(frame));
    } else {
      const node = leafNode(token);
      if (node !== null) append(top(), node);
    }
  }
  return root.children;
}

export function renderMarkdown(source: string): VNodeArrayChildren {
  return build(md.parse(source, {}));
}
