#!/usr/bin/env node
/**
 * One-command content scaffolding helper:
 *   npm run new:post "文章标题" [slug]
 *   npm run new:html "交互页标题" [slug]
 */
import fs from 'node:fs';
import path from 'node:path';

const [, , mode, rawTitle, rawSlug] = process.argv;

if (!mode || !rawTitle || !['post', 'html'].includes(mode)) {
  console.log('用法:');
  console.log('  npm run new:post "你的文章标题" [可选英文slug]');
  console.log('  npm run new:html "你的HTML页面标题" [可选英文slug]');
  process.exit(1);
}

const now = new Date();
const yyyy = now.getFullYear();
const mm = String(now.getMonth() + 1).padStart(2, '0');
const dd = String(now.getDate()).padStart(2, '0');
const dateStr = `${yyyy}-${mm}-${dd}`;
const isoTime = `${dateStr}T${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:00+08:00`;

const slug =
  (rawSlug || rawTitle)
    .toLowerCase()
    .replace(/[^a-z0-9\u4e00-\u9fa5]+/g, '-')
    .replace(/^-+|-+$/g, '') || `${mode}-${Date.now()}`;

if (mode === 'post') {
  const target = path.resolve(process.cwd(), 'src', 'content', 'posts', `${slug}.md`);
  if (fs.existsSync(target)) {
    console.error(`文件已存在: ${target}`);
    process.exit(1);
  }
  const content = `---
title: "${rawTitle.replace(/"/g, '\\"')}"
date: ${isoTime}
author: "LiuWhite"
tags: ["笔记"]
categories: ["技术"]
description: "一句话概括这篇文章的核心内容。"
draft: false
showToc: true
---

## 引言

在这里开始写作...
`;
  fs.writeFileSync(target, content, 'utf-8');
  console.log(`✓ 已创建 Markdown 文章: ${target}`);
} else {
  const target = path.resolve(process.cwd(), 'public', 'html-posts', `${slug}.html`);
  if (fs.existsSync(target)) {
    console.error(`文件已存在: ${target}`);
    process.exit(1);
  }
  const content = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${rawTitle}</title>
  <meta name="description" content="独立静态 HTML 交互作品：${rawTitle}" />
  <meta name="blog-category" content="交互实验" />
  <meta name="blog-tags" content="HTML,交互" />
  <meta name="blog-date" content="${dateStr}" />
  <style>
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      font-family: -apple-system, BlinkMacSystemFont, "Noto Sans SC", sans-serif;
      background: #FAF6F0;
      color: #1D1B20;
    }
    main { max-width: 720px; padding: 2rem; }
  </style>
</head>
<body>
  <main>
    <h1>${rawTitle}</h1>
    <p>自由编写你的独立 HTML / CSS / JS 内容，保存后博客会自动收录展示。</p>
  </main>
</body>
</html>
`;
  fs.writeFileSync(target, content, 'utf-8');
  console.log(`✓ 已创建独立 HTML 交互页: ${target}`);
  console.log(`  预览路由: /html/${slug}`);
}
