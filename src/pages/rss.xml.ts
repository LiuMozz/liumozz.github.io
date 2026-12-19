import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { getHtmlPosts } from '../utils/htmlPages';

function escapeXml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

export const GET: APIRoute = async ({ site }) => {
  const baseUrl = (site?.toString() || 'https://liuzs.liurushwhite.workers.dev').replace(/\/$/, '');

  const mdItems = (await getCollection('posts'))
    .filter((p) => !p.data.draft)
    .map((p) => ({
      title: p.data.title,
      description: p.data.description || '',
      link: `${baseUrl}/posts/${p.id}`,
      pubDate: p.data.date,
    }));

  const htmlItems = getHtmlPosts().map((h) => ({
    title: `[HTML 交互页] ${h.title}`,
    description: h.description,
    link: `${baseUrl}${h.viewerUrl}`,
    pubDate: h.date,
  }));

  const allItems = [...mdItems, ...htmlItems].sort((a, b) => b.pubDate.getTime() - a.pubDate.getTime());

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>猛男妙妙屋 · LiuWhite Studio</title>
    <link>${baseUrl}</link>
    <description>LiuWhite 的个人博客与独立 HTML 交互作品库</description>
    <language>zh-CN</language>
    ${allItems
      .map(
        (item) => `<item>
      <title>${escapeXml(item.title)}</title>
      <link>${escapeXml(item.link)}</link>
      <guid>${escapeXml(item.link)}</guid>
      <pubDate>${item.pubDate.toUTCString()}</pubDate>
      <description>${escapeXml(item.description)}</description>
    </item>`
      )
      .join('\n    ')}
  </channel>
</rss>`;

  return new Response(xml, {
    headers: {
      'Content-Type': 'application/xml; charset=utf-8',
    },
  });
};
