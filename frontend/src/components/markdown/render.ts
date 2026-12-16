// Provider Markdown → Vue VNodes through an allowlist (SEC-7, PLAN.md R3).
//
// The text is parsed with raw HTML disabled, so markup in it stays literal text. The token
// stream is then turned into VNodes: only the elements below are ever created, attributes are
// never copied from tokens, and link targets are re-checked here. Nothing reaches the DOM as an
// HTML string, so there is no `v-html` and no sanitiser to bypass.
import MarkdownIt from 'markdown-it';
import type Token from 'markdown-it/lib/token.mjs';
import { h, type VNode, type VNodeArrayChildren } from 'vue';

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
  if (!href) return null;
  let url: URL;
  try {
    url = new URL(href);
  } catch {
    return null; // relative URLs have no meaning on a portal page
  }
  if (url.protocol === 'https:' || url.protocol === 'mailto:') return url.href;
  return null;
}

interface Frame {
  type: string;
  tag: string | null;
  attrs: Record<string, string>;
  children: VNodeArrayChildren;
}

function linkNode(href: string | null, children: VNodeArrayChildren): VNode | VNodeArrayChildren {
  if (href === null) return children;
  if (href.startsWith('mailto:')) return h('a', { href }, children);
  return h(ExternalLink, { href }, () => children);
}

function build(tokens: Token[]): VNodeArrayChildren {
  const root: Frame = { type: 'root', tag: null, attrs: {}, children: [] };
  const stack: Frame[] = [root];
  const top = (): Frame => stack[stack.length - 1] as Frame;

  for (const token of tokens) {
    const { type } = token;
    if (type.endsWith('_open')) {
      const base = type.slice(0, -'_open'.length);
      let tag: string | null = ELEMENTS[base] ?? null;
      const attrs: Record<string, string> = {};
      if (base === 'heading') tag = clampHeading(token.tag);
      if (base === 'ordered_list') {
        const start = token.attrGet('start');
        if (start && /^\d{1,6}$/.test(start)) attrs.start = start;
      }
      if (base === 'link') attrs.href = safeHref(token.attrGet('href')) ?? '';
      stack.push({ type: base, tag, attrs, children: [] });
      continue;
    }
    if (type.endsWith('_close')) {
      const frame = stack.pop();
      if (!frame || stack.length === 0) throw new Error('unbalanced Markdown tokens');
      let node: VNode | VNodeArrayChildren;
      if (frame.type === 'link') node = linkNode(frame.attrs.href || null, frame.children);
      else if (frame.tag === null)
        node = frame.children; // not allowlisted: keep only the text
      else node = h(frame.tag, frame.attrs, frame.children);
      if (Array.isArray(node)) top().children.push(...node);
      else top().children.push(node);
      continue;
    }
    switch (type) {
      case 'inline':
        top().children.push(...build(token.children ?? []));
        break;
      case 'text':
        top().children.push(token.content);
        break;
      case 'softbreak':
        top().children.push('\n');
        break;
      case 'hardbreak':
        top().children.push(h('br'));
        break;
      case 'code_inline':
        top().children.push(h('code', token.content));
        break;
      case 'fence':
      case 'code_block':
        top().children.push(h('pre', [h('code', token.content)]));
        break;
      case 'image': {
        // C-5: no third-party images; an image becomes a link to it, labelled with its alt text.
        const href = safeHref(token.attrGet('src'));
        const label = token.content || token.attrGet('src') || 'image';
        const node = linkNode(href, [label]);
        if (Array.isArray(node)) top().children.push(...node);
        else top().children.push(node);
        break;
      }
      // html_block / html_inline cannot occur with html:false; hr and anything else unknown
      // is dropped.
      default:
        break;
    }
  }
  return root.children;
}

export function renderMarkdown(source: string): VNodeArrayChildren {
  return build(md.parse(source, {}));
}
