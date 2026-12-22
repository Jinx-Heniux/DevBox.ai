// SEC-7, risk R3 in docs/changes/001-m0-catalog-and-accounts/PLAN.md:
// the Markdown renderer only ever creates allowlisted elements.
import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';

import MarkdownView from '@/components/markdown/MarkdownView.vue';
import { clampHeading, safeHref } from '@/components/markdown/render';

const ALLOWED = new Set([
  'DIV', // the wrapper
  'P',
  'H2',
  'H3',
  'H4',
  'UL',
  'OL',
  'LI',
  'EM',
  'STRONG',
  'CODE',
  'PRE',
  'BLOCKQUOTE',
  'TABLE',
  'THEAD',
  'TBODY',
  'TR',
  'TH',
  'TD',
  'A',
  'BR',
  'SVG',
  'PATH',
  'SPAN', // ExternalLink's icon and screen-reader text
]);

function render(source: string) {
  return mount(MarkdownView, { props: { source } });
}

function tagsIn(el: Element): string[] {
  return [
    el.tagName.toUpperCase(),
    ...[...el.querySelectorAll('*')].map((e) => e.tagName.toUpperCase()),
  ];
}

// Known XSS payloads (fixture for R3). None may produce an element outside the allowlist, an
// event handler attribute, or a link that is not https: or mailto:.
const PAYLOADS = [
  '<script>alert(1)</script>',
  '<img src=x onerror=alert(1)>',
  '<svg onload=alert(1)>',
  '<iframe src="https://evil.example"></iframe>',
  '<a href="javascript:alert(1)">x</a>',
  '[x](javascript:alert(1))',
  '[x](JaVaScRiPt:alert(1))',
  '[x](  javascript:alert(1))',
  '[x](java&#x09;script:alert(1))',
  '[x](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==)',
  '[x](vbscript:msgbox(1))',
  '[x](//evil.example/path)',
  '[x](/relative)',
  '[x](http://insecure.example)',
  '![x](javascript:alert(1))',
  '![x](https://tracker.example/pixel.gif)',
  '<details open ontoggle=alert(1)>',
  '<style>body{display:none}</style>',
  '<form action="https://evil.example"><input name=a></form>',
  '[x](https://ok.example "title\\" onclick=\\"alert(1)")',
  '<div style="background:url(javascript:alert(1))">x</div>',
  '<math><mtext><table><mglyph><style><img src=x onerror=alert(1)>',
  '[link]: javascript:alert(1)\n\n[x][link]',
  '<<script>script>alert(1)<</script>/script>',
];

describe('Markdown renderer', () => {
  it('renders every allowlisted element', () => {
    const md = [
      '## Two',
      '### Three',
      '#### Four',
      'Some *em* and **strong** and `code`.',
      '- a\n- b',
      '1. one\n2. two',
      '> quote',
      '```\nblock\n```',
      '| A | B |\n| - | - |\n| 1 | 2 |',
      '[site](https://example.org) and [mail](mailto:a@example.org)',
    ].join('\n\n');
    const html = render(md).element;
    for (const tag of [
      'h2',
      'h3',
      'h4',
      'em',
      'strong',
      'code',
      'ul',
      'ol',
      'li',
      'blockquote',
      'pre',
      'table',
      'thead',
      'tbody',
      'tr',
      'th',
      'td',
      'a',
    ]) {
      expect(html.querySelector(tag), tag).not.toBeNull();
    }
    const links = [...html.querySelectorAll('a')];
    expect(links.map((a) => a.getAttribute('href'))).toEqual([
      'https://example.org/',
      'mailto:a@example.org',
    ]);
  });

  it.each(PAYLOADS)('neutralises %s', (payload) => {
    const el = render(payload).element;
    for (const tag of tagsIn(el)) expect(ALLOWED.has(tag), `unexpected <${tag}>`).toBe(true);
    for (const node of [el, ...el.querySelectorAll('*')]) {
      for (const attr of node.attributes) {
        expect(attr.name.startsWith('on'), `event attribute ${attr.name}`).toBe(false);
        expect(attr.name).not.toBe('style');
        expect(attr.name).not.toBe('src');
      }
    }
    for (const a of el.querySelectorAll('a')) {
      expect(a.getAttribute('href')).toMatch(/^(https:|mailto:)/);
    }
  });

  it('keeps raw HTML as visible text', () => {
    const el = render('<script>alert(1)</script>').element;
    expect(el.querySelector('script')).toBeNull();
    expect(el.textContent).toContain('<script>alert(1)</script>');
  });

  it('drops javascript: and data: links but keeps their text', () => {
    const el = render('[click me](javascript:alert(1)) [d](data:text/html,x)').element;
    expect(el.querySelector('a')).toBeNull();
    expect(el.textContent).toContain('click me');
  });

  it('turns images into links, never <img>', () => {
    const el = render('![diagram](https://example.org/d.png)').element;
    expect(el.querySelector('img')).toBeNull();
    const a = el.querySelector('a');
    expect(a?.getAttribute('href')).toBe('https://example.org/d.png');
    expect(a?.textContent).toContain('diagram');
  });

  it('clamps headings to h2–h4', () => {
    const el = render('# One\n\n###### Six').element;
    expect(el.querySelector('h1')).toBeNull();
    expect(el.querySelector('h2')?.textContent).toBe('One');
    expect(el.querySelector('h4')?.textContent).toBe('Six');
    expect(clampHeading('h1')).toBe('h2');
    expect(clampHeading('h3')).toBe('h3');
    expect(clampHeading('h6')).toBe('h4');
  });

  it('opens https links in a new tab without opener or referrer (UX-11)', () => {
    const a = render('[s](https://example.org)').element.querySelector('a');
    expect(a?.getAttribute('target')).toBe('_blank');
    expect(a?.getAttribute('rel')).toBe('noopener noreferrer');
    expect(a?.textContent).toContain('(opens in a new tab)');
  });

  it('drops horizontal rules and strikethrough markup', () => {
    const el = render('a\n\n---\n\n~~gone~~').element;
    expect(el.querySelector('hr')).toBeNull();
    expect(el.querySelector('s, del')).toBeNull();
    expect(el.textContent).toContain('~~gone~~');
  });

  it('accepts only https and mailto URLs', () => {
    expect(safeHref('https://a.example/x')).toBe('https://a.example/x');
    expect(safeHref('mailto:a@example.org')).toBe('mailto:a@example.org');
    for (const bad of [
      'http://a.example',
      'javascript:x',
      'data:x',
      '/rel',
      '//a.example',
      '',
      null,
    ]) {
      expect(safeHref(bad)).toBeNull();
    }
  });
});
