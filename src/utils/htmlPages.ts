import fs from 'node:fs';
import path from 'node:path';

export interface HtmlPostMeta {
  slug: string;
  filename: string;
  title: string;
  description: string;
  category: string;
  tags: string[];
  date: Date;
  rawUrl: string;
  viewerUrl: string;
}

const HTML_DIR = path.resolve(process.cwd(), 'public', 'html-posts');

function extractTagContent(html: string, regex: RegExp): string | undefined {
  const match = html.match(regex);
  return match?.[1]?.trim();
}

function extractMeta(html: string, name: string): string | undefined {
  const patterns = [
    new RegExp(`<meta\\s+[^>]*name=["']${name}["'][^>]*content=["']([^"']+)["'][^>]*>`, 'i'),
    new RegExp(`<meta\\s+[^>]*content=["']([^"']+)["'][^>]*name=["']${name}["'][^>]*>`, 'i'),
  ];
  for (const p of patterns) {
    const val = extractTagContent(html, p);
    if (val) return val;
  }
  return undefined;
}

/**
 * Automatically discovers standalone .html files dropped into public/html-posts/.
 * Extracts <title> and optional <meta> tags so new HTML pages appear in the blog automatically.
 */
export function getHtmlPosts(): HtmlPostMeta[] {
  if (!fs.existsSync(HTML_DIR)) return [];

  const entries = fs.readdirSync(HTML_DIR).filter((f) => f.toLowerCase().endsWith('.html'));

  return entries
    .map((filename) => {
      const fullPath = path.join(HTML_DIR, filename);
      const stat = fs.statSync(fullPath);
      const html = fs.readFileSync(fullPath, 'utf-8');
      const slug = filename.replace(/\.html$/i, '');

      const title =
        extractTagContent(html, /<title[^>]*>([^<]+)<\/title>/i) ||
        slug.replace(/[-_]/g, ' ');

      const description =
        extractMeta(html, 'description') ||
        '独立静态 HTML 交互页面，点击进入沉浸式预览或全屏体验。';

      const category = extractMeta(html, 'blog-category') || 'HTML 交互页';
      const rawTags = extractMeta(html, 'blog-tags');
      const tags = rawTags
        ? rawTags
            .split(/[,，]/)
            .map((t) => t.trim())
            .filter(Boolean)
        : ['HTML', '交互'];

      const rawDate = extractMeta(html, 'blog-date');
      const parsedDate = rawDate ? new Date(rawDate) : stat.mtime;
      const date = Number.isNaN(parsedDate.getTime()) ? stat.mtime : parsedDate;

      return {
        slug,
        filename,
        title,
        description,
        category,
        tags,
        date,
        rawUrl: `/html-posts/${filename}`,
        viewerUrl: `/html/${slug}`,
      };
    })
    .sort((a, b) => b.date.getTime() - a.date.getTime());
}
